"""Add conversations and configurable classification dimensions.

Revision ID: 0004
Revises: 0003
"""
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "email_conversations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("source_conversation_id", sa.String(length=512), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("summary_model", sa.String(length=128), nullable=True),
        sa.Column("summary_prompt_version", sa.String(length=32), nullable=True),
        sa.Column("last_analyzed_message_id", sa.String(length=36), nullable=True),
        sa.Column("last_analyzed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("source_conversation_id", name="uq_email_conversations_source_id"),
    )
    op.create_index(
        "ix_email_conversations_source_conversation_id",
        "email_conversations",
        ["source_conversation_id"],
    )
    op.create_table(
        "category_dimensions",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("key", name="uq_category_dimensions_key"),
    )
    op.create_index("ix_category_dimensions_key", "category_dimensions", ["key"])
    op.create_table(
        "conversation_category_values",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("conversation_id", sa.String(length=36), sa.ForeignKey("email_conversations.id"), nullable=False),
        sa.Column("dimension_key", sa.String(length=64), nullable=False),
        sa.Column("suggested_value", sa.String(length=255), nullable=True),
        sa.Column("manual_value", sa.String(length=255), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "conversation_id", "dimension_key",
            name="uq_conversation_category_dimension",
        ),
    )
    op.create_index(
        "ix_conversation_category_values_conversation_id",
        "conversation_category_values",
        ["conversation_id"],
    )
    op.create_index(
        "ix_conversation_category_values_dimension_key",
        "conversation_category_values",
        ["dimension_key"],
    )
    dimensions = sa.table(
        "category_dimensions",
        sa.column("id", sa.String),
        sa.column("key", sa.String),
        sa.column("label", sa.String),
        sa.column("enabled", sa.Boolean),
        sa.column("position", sa.Integer),
        sa.column("created_at", sa.DateTime),
        sa.column("updated_at", sa.DateTime),
    )
    now = datetime.now(UTC).replace(tzinfo=None)
    op.bulk_insert(
        dimensions,
        [
            {"id": "default-client", "key": "client", "label": "Cliente", "enabled": False, "position": 10, "created_at": now, "updated_at": now},
            {"id": "default-project", "key": "project", "label": "Projeto", "enabled": False, "position": 20, "created_at": now, "updated_at": now},
            {"id": "default-system", "key": "system", "label": "Sistema", "enabled": False, "position": 30, "created_at": now, "updated_at": now},
            {"id": "default-priority", "key": "priority", "label": "Prioridade", "enabled": False, "position": 40, "created_at": now, "updated_at": now},
            {"id": "default-relevance", "key": "relevance", "label": "Relevância", "enabled": False, "position": 50, "created_at": now, "updated_at": now},
            {"id": "default-owner", "key": "owner", "label": "Responsável", "enabled": False, "position": 60, "created_at": now, "updated_at": now},
        ],
    )
    op.add_column(
        "email_records",
        sa.Column("conversation_id", sa.String(length=36), nullable=True),
    )
    op.create_index("ix_email_records_conversation_id", "email_records", ["conversation_id"])
    op.create_foreign_key(
        "fk_email_records_conversation_id",
        "email_records",
        "email_conversations",
        ["conversation_id"],
        ["id"],
    )


def downgrade() -> None:
    op.drop_constraint("fk_email_records_conversation_id", "email_records", type_="foreignkey")
    op.drop_index("ix_email_records_conversation_id", table_name="email_records")
    op.drop_column("email_records", "conversation_id")
    op.drop_index("ix_conversation_category_values_dimension_key", table_name="conversation_category_values")
    op.drop_index("ix_conversation_category_values_conversation_id", table_name="conversation_category_values")
    op.drop_table("conversation_category_values")
    op.drop_index("ix_category_dimensions_key", table_name="category_dimensions")
    op.drop_table("category_dimensions")
    op.drop_index("ix_email_conversations_source_conversation_id", table_name="email_conversations")
    op.drop_table("email_conversations")
