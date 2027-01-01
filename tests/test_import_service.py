from types import SimpleNamespace

from sqlmodel import Session, SQLModel, create_engine

from app.modules.imports.service import import_content
from app.modules.processing.models import EmailRecord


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
