from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import JSON, Boolean, Text, UniqueConstraint
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(UTC)


class ProcessingJob(SQLModel, table=True):
    __tablename__ = "processing_jobs"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, max_length=36)
    job_type: str = Field(max_length=64)
    status: str = Field(default="PENDING", max_length=32, index=True)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class EmailConversation(SQLModel, table=True):
    __tablename__ = "email_conversations"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, max_length=36)
    source_conversation_id: str = Field(max_length=512, unique=True, index=True)
    summary: str | None = Field(default=None, sa_type=Text)
    summary_model: str | None = Field(default=None, max_length=128)
    summary_prompt_version: str | None = Field(default=None, max_length=32)
    last_analyzed_message_id: str | None = Field(default=None, max_length=36)
    last_analyzed_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class CategoryDimension(SQLModel, table=True):
    __tablename__ = "category_dimensions"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, max_length=36)
    key: str = Field(max_length=64, unique=True, index=True)
    label: str = Field(max_length=120)
    enabled: bool = Field(default=True, sa_type=Boolean)
    position: int = Field(default=0)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class ConversationCategoryValue(SQLModel, table=True):
    __tablename__ = "conversation_category_values"
    __table_args__ = (
        UniqueConstraint(
            "conversation_id", "dimension_key",
            name="uq_conversation_category_dimension",
        ),
    )

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, max_length=36)
    conversation_id: str = Field(
        foreign_key="email_conversations.id", index=True, max_length=36
    )
    dimension_key: str = Field(max_length=64, index=True)
    suggested_value: str | None = Field(default=None, max_length=255)
    manual_value: str | None = Field(default=None, max_length=255)
    updated_at: datetime = Field(default_factory=utc_now)


class EmailRecord(SQLModel, table=True):
    __tablename__ = "email_records"

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, max_length=36)
    message_id: str | None = Field(default=None, max_length=998)
    conversation_id: str | None = Field(
        default=None, foreign_key="email_conversations.id", index=True, max_length=36
    )
    subject: str = Field(default="", sa_type=Text)
    sender: str = Field(default="", max_length=320, index=True)
    recipients_json: list[str] = Field(default_factory=list, sa_type=JSON)
    sent_at: datetime | None = Field(default=None, index=True)
    body_text: str = Field(default="", sa_type=Text)
    content_hash: str = Field(index=True, unique=True, max_length=64)
    imported_at: datetime = Field(default_factory=utc_now)
    analysis_status: str = Field(default="PENDING", max_length=32, index=True)


class EmailAnalysis(SQLModel, table=True):
    __tablename__ = "email_analyses"
    __table_args__ = (
        UniqueConstraint(
            "email_id",
            "model_name",
            "prompt_version",
            name="uq_email_analysis_email_model_prompt",
        ),
    )

    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True, max_length=36)
    email_id: str = Field(foreign_key="email_records.id", index=True, max_length=36)
    category: str = Field(max_length=32, index=True)
    client_name: str | None = Field(default=None, max_length=255)
    needs_response: bool
    summary: str = Field(sa_type=Text)
    model_name: str = Field(max_length=128)
    prompt_version: str = Field(max_length=32)
    created_at: datetime = Field(default_factory=utc_now)
