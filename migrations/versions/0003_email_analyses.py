"""Add email analysis results and processing state.

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "email_records",
        sa.Column("analysis_status", sa.String(length=32), nullable=False, server_default="PENDING"),
    )
    op.create_index("ix_email_records_analysis_status", "email_records", ["analysis_status"])
    op.create_table(
        "email_analyses",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("email_id", sa.String(length=36), sa.ForeignKey("email_records.id"), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("client_name", sa.String(length=255), nullable=True),
        sa.Column("needs_response", sa.Boolean(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "email_id", "model_name", "prompt_version",
            name="uq_email_analysis_email_model_prompt",
        ),
    )
    op.create_index("ix_email_analyses_email_id", "email_analyses", ["email_id"])
    op.create_index("ix_email_analyses_category", "email_analyses", ["category"])


def downgrade() -> None:
    op.drop_index("ix_email_analyses_category", table_name="email_analyses")
    op.drop_index("ix_email_analyses_email_id", table_name="email_analyses")
    op.drop_table("email_analyses")
    op.drop_index("ix_email_records_analysis_status", table_name="email_records")
    op.drop_column("email_records", "analysis_status")
