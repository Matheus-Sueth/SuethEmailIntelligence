"""Add normalized email records.

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "email_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("message_id", sa.String(998), nullable=True),
        sa.Column("subject", sa.Text(), nullable=False),
        sa.Column("sender", sa.String(320), nullable=False),
        sa.Column("recipients_json", sa.JSON(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("body_text", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("imported_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("content_hash", name="uq_email_records_content_hash"),
    )
    op.create_index("ix_email_records_sender", "email_records", ["sender"])
    op.create_index("ix_email_records_sent_at", "email_records", ["sent_at"])


def downgrade() -> None:
    op.drop_index("ix_email_records_sent_at", table_name="email_records")
    op.drop_index("ix_email_records_sender", table_name="email_records")
    op.drop_table("email_records")
