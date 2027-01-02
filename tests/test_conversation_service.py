from types import SimpleNamespace

from sqlmodel import Session, SQLModel, create_engine, select

from app.modules.analysis.conversation_service import (
    CONVERSATION_PROMPT_VERSION,
    analyze_conversation,
)
from app.modules.processing.models import (
    CategoryDimension,
    ConversationCategoryValue,
    EmailConversation,
    EmailRecord,
)


class FakeOllamaClient:
    def __init__(self, responses: list[str]) -> None:
        self.responses = responses
        self.calls = 0

    def chat(self, **kwargs: object) -> SimpleNamespace:
        content = self.responses[self.calls]
        self.calls += 1
        return SimpleNamespace(message=SimpleNamespace(content=content))


def build_database(monkeypatch) -> tuple[object, str, str]:
    monkeypatch.setattr(
        "app.modules.analysis.conversation_service.get_settings",
        lambda: SimpleNamespace(ollama_model="qwen2.5-coder:3b", ollama_url="http://ollama"),
    )
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        conversation = EmailConversation(source_conversation_id="source-thread-001")
        session.add(conversation)
        session.commit()
        session.refresh(conversation)
        conversation_id = conversation.id
        first = EmailRecord(
            conversation_id=conversation.id,
            sender="alice@example.test",
            subject="Acesso ao sistema",
            body_text="Precisamos liberar o acesso ao sistema do cliente Acme.",
            content_hash="a" * 64,
        )
        session.add(first)
        session.commit()
        session.refresh(first)
        first_id = first.id
    return engine, conversation_id, first_id


def test_conversation_analysis_persists_summary_and_selected_dimensions(monkeypatch) -> None:
    engine, conversation_id, _ = build_database(monkeypatch)
    with Session(engine) as session:
        session.add(
            CategoryDimension(key="client", label="Cliente", enabled=True, position=10)
        )
        session.commit()
    client = FakeOllamaClient(
        ['{"summary":"A conversa trata de acesso ao sistema Acme.","classifications":{"client":"Acme"}}']
    )
    with Session(engine) as session:
        result = analyze_conversation(session, conversation_id, client=client)
        conversation = session.get(EmailConversation, conversation_id)
        value = session.exec(
            select(ConversationCategoryValue).where(
                ConversationCategoryValue.conversation_id == conversation_id,
                ConversationCategoryValue.dimension_key == "client",
            )
        ).first()

    assert result["summary"] == "A conversa trata de acesso ao sistema Acme."
    assert conversation is not None
    assert conversation.summary_prompt_version == CONVERSATION_PROMPT_VERSION
    assert value is not None and value.suggested_value == "Acme"
    assert value.manual_value is None
    assert client.calls == 1


def test_new_message_refreshes_suggestion_without_overwriting_manual_value(monkeypatch) -> None:
    engine, conversation_id, _ = build_database(monkeypatch)
    with Session(engine) as session:
        session.add(
            CategoryDimension(key="client", label="Cliente", enabled=True, position=10)
        )
        session.commit()
    first_client = FakeOllamaClient(
        ['{"summary":"Resumo inicial.", "classifications":{"client":"Acme"}}']
    )
    with Session(engine) as session:
        analyze_conversation(session, conversation_id, client=first_client)
        value = session.exec(
            select(ConversationCategoryValue).where(
                ConversationCategoryValue.conversation_id == conversation_id
            )
        ).first()
        assert value is not None
        value.manual_value = "Cliente corrigido"
        session.add(value)
        session.add(
            EmailRecord(
                conversation_id=conversation_id,
                sender="bob@example.test",
                subject="Re: Acesso ao sistema",
                body_text="Confirmamos que o cliente agora é Acme Brasil.",
                content_hash="b" * 64,
            )
        )
        session.commit()

    second_client = FakeOllamaClient(
        ['{"summary":"Resumo atualizado.", "classifications":{"client":"Acme Brasil"}}']
    )
    with Session(engine) as session:
        analyze_conversation(session, conversation_id, client=second_client)
        value = session.exec(
            select(ConversationCategoryValue).where(
                ConversationCategoryValue.conversation_id == conversation_id
            )
        ).first()

    assert value is not None
    assert value.suggested_value == "Acme Brasil"
    assert value.manual_value == "Cliente corrigido"
    assert second_client.calls == 1


def test_conversation_analysis_is_idempotent_for_same_latest_message(monkeypatch) -> None:
    engine, conversation_id, _ = build_database(monkeypatch)
    client = FakeOllamaClient(
        ['{"summary":"Resumo da conversa.", "classifications":{}}']
    )
    with Session(engine) as session:
        analyze_conversation(session, conversation_id, client=client)
        analyze_conversation(session, conversation_id, client=client)

    assert client.calls == 1


def test_conversation_analysis_rejects_unknown_dimension(monkeypatch) -> None:
    engine, conversation_id, _ = build_database(monkeypatch)
    client = FakeOllamaClient(
        ['{"summary":"Resumo.", "classifications":{"unconfigured":"value"}}']
    )
    with Session(engine) as session:
        try:
            analyze_conversation(session, conversation_id, client=client)
        except ValueError as exc:
            assert "unconfigured" in str(exc)
        else:
            raise AssertionError("Unknown classification dimensions must be rejected")
