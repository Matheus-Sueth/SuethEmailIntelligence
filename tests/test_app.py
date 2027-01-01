from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.main import app
from app.modules.processing.models import EmailAnalysis, EmailRecord


def build_test_database(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    monkeypatch.setattr("app.main.engine", engine)
    monkeypatch.setattr("app.core.database.engine", engine)
    return engine


def test_liveness() -> None:
    with TestClient(app) as client:
        response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}


def test_home_pt_br() -> None:
    with TestClient(app) as client:
        response = client.get("/?lang=pt-BR")
    assert response.status_code == 200
    assert "Análises de e-mail" in response.text


def test_home_en_us() -> None:
    with TestClient(app) as client:
        response = client.get("/?lang=en-US")
    assert response.status_code == 200
    assert "Email analyses" in response.text


def test_import_rejects_oversized_body(monkeypatch) -> None:
    monkeypatch.setattr("app.main.MAX_IMPORT_BYTES", 3)
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/imports?filename=mail.json",
            content=b"1234",
        )
    assert response.status_code == 413


def test_list_emails_returns_analysis_without_raw_body(monkeypatch) -> None:
    engine = build_test_database(monkeypatch)
    with Session(engine) as session:
        email = EmailRecord(
            subject="Aprovação necessária",
            sender="sender@example.test",
            body_text="Conteúdo privado que não deve ser exposto na listagem.",
            content_hash="b" * 64,
            analysis_status="COMPLETED",
        )
        session.add(email)
        session.commit()
        session.refresh(email)
        session.add(
            EmailAnalysis(
                email_id=email.id,
                category="request",
                client_name="Cliente Exemplo",
                needs_response=True,
                summary="Solicitação de aprovação.",
                model_name="qwen2.5-coder:3b",
                prompt_version="1",
            )
        )
        session.commit()

    with TestClient(app) as client:
        response = client.get("/api/v1/emails")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["category"] == "request"
    assert payload["items"][0]["needs_response"] is True
    assert "body_text" not in payload["items"][0]
    assert "Conteúdo privado" not in response.text


def test_retry_failed_analysis(monkeypatch) -> None:
    engine = build_test_database(monkeypatch)
    with Session(engine) as session:
        email = EmailRecord(
            subject="Falha para reprocessar",
            sender="sender@example.test",
            body_text="Mensagem de teste.",
            content_hash="c" * 64,
            analysis_status="FAILED",
        )
        session.add(email)
        session.commit()
        email_id = email.id

    queued: list[tuple[str, bool]] = []
    monkeypatch.setattr(
        "app.main.enqueue_email_analysis",
        lambda value, retry_failed=False: queued.append((value, retry_failed)),
    )
    with TestClient(app) as client:
        response = client.post(f"/api/v1/emails/{email_id}/analysis/retry")

    assert response.status_code == 202
    assert response.json()["status"] == "PENDING"
    assert queued == [(email_id, True)]
    with Session(engine) as session:
        saved = session.get(EmailRecord, email_id)
    assert saved is not None and saved.analysis_status == "PENDING"


def test_retry_rejects_non_failed_analysis(monkeypatch) -> None:
    engine = build_test_database(monkeypatch)
    with Session(engine) as session:
        email = EmailRecord(
            subject="Já concluído",
            sender="sender@example.test",
            body_text="Mensagem.",
            content_hash="d" * 64,
            analysis_status="COMPLETED",
        )
        session.add(email)
        session.commit()
        email_id = email.id

    with TestClient(app) as client:
        response = client.post(f"/api/v1/emails/{email_id}/analysis/retry")

    assert response.status_code == 409


def test_retry_returns_not_found(monkeypatch) -> None:
    build_test_database(monkeypatch)
    with TestClient(app) as client:
        response = client.post("/api/v1/emails/missing/analysis/retry")
    assert response.status_code == 404


def test_category_dimension_can_be_configured(monkeypatch) -> None:
    build_test_database(monkeypatch)
    with TestClient(app) as client:
        response = client.put(
            "/api/v1/category-dimensions/client",
            json={"label": "Cliente", "enabled": True, "position": 10},
        )
        listed = client.get("/api/v1/category-dimensions")

    assert response.status_code == 200
    assert response.json()["enabled"] is True
    assert listed.status_code == 200
    assert listed.json()["items"][0]["key"] == "client"


def test_manual_category_override_is_returned_as_effective_value(monkeypatch) -> None:
    engine = build_test_database(monkeypatch)
    from app.modules.processing.models import (
        CategoryDimension,
        ConversationCategoryValue,
        EmailConversation,
    )

    with Session(engine) as session:
        conversation = EmailConversation(source_conversation_id="manual-thread")
        session.add(conversation)
        session.add(
            CategoryDimension(key="client", label="Cliente", enabled=True, position=10)
        )
        session.commit()
        session.refresh(conversation)
        session.add(
            ConversationCategoryValue(
                conversation_id=conversation.id,
                dimension_key="client",
                suggested_value="Acme",
            )
        )
        session.commit()
        conversation_id = conversation.id

    with TestClient(app) as client:
        response = client.put(
            f"/api/v1/conversations/{conversation_id}/categories/client",
            json={"value": "Cliente revisado"},
        )

    assert response.status_code == 200
    assert response.json()["suggested_value"] == "Acme"
    assert response.json()["manual_value"] == "Cliente revisado"
    assert response.json()["effective_value"] == "Cliente revisado"


def test_list_conversations_never_exposes_message_body(monkeypatch) -> None:
    engine = build_test_database(monkeypatch)
    from app.modules.processing.models import EmailConversation

    with Session(engine) as session:
        conversation = EmailConversation(
            source_conversation_id="private-thread",
            summary="Resumo sem conteúdo integral.",
        )
        session.add(conversation)
        session.commit()
        session.refresh(conversation)
        session.add(
            EmailRecord(
                conversation_id=conversation.id,
                subject="Assunto privado",
                sender="sender@example.test",
                body_text="CORPO PRIVADO NÃO DEVE SER EXPOSTO",
                content_hash="e" * 64,
            )
        )
        session.commit()

    with TestClient(app) as client:
        response = client.get("/api/v1/conversations")

    assert response.status_code == 200
    assert response.json()["items"][0]["message_count"] == 1
    assert "CORPO PRIVADO" not in response.text
