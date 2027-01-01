from types import SimpleNamespace

from sqlmodel import Session, SQLModel, create_engine

from app.modules.imports.service import import_content
from app.modules.processing.models import EmailConversation, EmailRecord


def test_import_json_persists_and_deduplicates(monkeypatch) -> None:
    queued: list[str] = []
    monkeypatch.setattr(
        "app.modules.imports.service.get_settings",
        lambda: SimpleNamespace(email_analysis_auto_enqueue=True),
    )
    monkeypatch.setattr(
        "app.modules.imports.service.enqueue_email_analysis",
        queued.append,
    )
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    raw = b'{"from":"Alice <alice@example.com>","subject":"Hello","body":"Text"}'
    with Session(engine) as session:
        first = import_content(session, "sample.json", raw)
        second = import_content(session, "sample.json", raw)
        saved = session.query(EmailRecord).all()
    assert first == {"imported": 1, "duplicates": 0, "rejected": 0}
    assert second == {"imported": 0, "duplicates": 1, "rejected": 0}
    assert len(saved) == 1
    assert saved[0].sender == "alice@example.com"
    assert saved[0].conversation_id is None
    assert queued == [saved[0].id]


def test_import_rejects_unsupported_extension() -> None:
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        try:
            import_content(session, "sample.csv", b"a,b")
        except ValueError as exc:
            assert "Unsupported" in str(exc)
        else:
            raise AssertionError("Unsupported extension must be rejected")


def test_import_links_messages_to_one_conversation_and_queues_summary(monkeypatch) -> None:
    from sqlmodel import select

    queued_emails: list[str] = []
    queued_conversations: list[tuple[str, str]] = []
    monkeypatch.setattr(
        "app.modules.imports.service.get_settings",
        lambda: SimpleNamespace(email_analysis_auto_enqueue=True),
    )
    monkeypatch.setattr(
        "app.modules.imports.service.enqueue_email_analysis",
        queued_emails.append,
    )
    monkeypatch.setattr(
        "app.modules.imports.service.enqueue_conversation_analysis",
        lambda conversation_id, email_id: queued_conversations.append(
            (conversation_id, email_id)
        ),
    )
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)
    raw = (
        b'[{"from":"alice@example.com","subject":"First","body":"First message",'
        b'"conversation_id":"thread-001"},'
        b'{"from":"bob@example.com","subject":"Second","body":"Second message",'
        b'"conversation_id":"thread-001"}]'
    )
    with Session(engine) as session:
        result = import_content(session, "thread.json", raw)
        emails = session.exec(select(EmailRecord).order_by(EmailRecord.subject)).all()
        conversations = session.exec(select(EmailConversation)).all()

    assert result["imported"] == 2
    assert len(conversations) == 1
    assert len(emails) == 2
    assert emails[0].conversation_id == conversations[0].id
    assert emails[1].conversation_id == conversations[0].id
    assert len(queued_emails) == 2
    assert queued_conversations == [(conversations[0].id, emails[1].id)]
