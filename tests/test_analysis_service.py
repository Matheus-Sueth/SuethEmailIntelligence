from types import SimpleNamespace

import pytest
from sqlmodel import Session, SQLModel, create_engine, select

from app.modules.analysis.service import PROMPT_VERSION, analyze_email
from app.modules.processing.models import EmailAnalysis, EmailRecord


class FakeOllamaClient:
    def __init__(self, content: str) -> None:
        self.content = content
        self.calls = 0

    def chat(self, **kwargs: object) -> SimpleNamespace:
        self.calls += 1
        return SimpleNamespace(message=SimpleNamespace(content=self.content))


def build_database() -> tuple[object, str]:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        email = EmailRecord(
            sender="sender@example.com",
            subject="Solicitação de acesso",
            recipients_json=["user@example.com"],
            body_text="Olá, poderia liberar o acesso ao ambiente de homologação?",
            content_hash="a" * 64,
        )
        session.add(email)
        session.commit()
        session.refresh(email)
        email_id = email.id
    return engine, email_id


def test_analyze_email_persists_structured_result() -> None:
    engine, email_id = build_database()
    client = FakeOllamaClient(
        '{"category":"request","client_name":null,"needs_response":true,'
        '"summary":"Solicitação de acesso ao ambiente de homologação."}'
    )
    with Session(engine) as session:
        result = analyze_email(session, email_id, client=client)
        saved = session.exec(
            select(EmailAnalysis).where(EmailAnalysis.email_id == email_id)
        ).first()
        email = session.get(EmailRecord, email_id)

    assert result["category"] == "request"
    assert result["needs_response"] is True
    assert saved is not None
    assert saved.prompt_version == PROMPT_VERSION
    assert email is not None and email.analysis_status == "COMPLETED"
    assert client.calls == 1


def test_analyze_email_does_not_call_model_twice_for_same_version() -> None:
    engine, email_id = build_database()
    client = FakeOllamaClient(
        '{"category":"informative","client_name":null,"needs_response":false,'
        '"summary":"Mensagem informativa."}'
    )
    with Session(engine) as session:
        analyze_email(session, email_id, client=client)
        analyze_email(session, email_id, client=client)

    assert client.calls == 1


def test_invalid_model_output_marks_analysis_failed() -> None:
    engine, email_id = build_database()
    client = FakeOllamaClient('{"category":"unknown","needs_response":"maybe"}')
    with Session(engine) as session:
        with pytest.raises(ValueError):
            analyze_email(session, email_id, client=client)
        email = session.get(EmailRecord, email_id)

    assert email is not None and email.analysis_status == "FAILED"
