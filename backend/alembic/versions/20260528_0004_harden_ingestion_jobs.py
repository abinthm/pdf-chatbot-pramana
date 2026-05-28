"""harden ingestion jobs

Revision ID: 20260528_0004
Revises: 20260528_0003
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260528_0004"
down_revision: Union[str, None] = "20260528_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("pdf_documents", sa.Column("content_sha256", sa.String(length=64), nullable=True))
    op.add_column("pdf_documents", sa.Column("idempotency_key", sa.String(length=255), nullable=True))
    op.add_column(
        "pdf_documents",
        sa.Column("processing_attempts", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "pdf_documents",
        sa.Column("max_processing_attempts", sa.Integer(), nullable=False, server_default="3"),
    )
    op.add_column("pdf_documents", sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("pdf_documents", sa.Column("processing_completed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_pdf_documents_content_sha256", "pdf_documents", ["content_sha256"])
    op.create_unique_constraint(
        "uq_pdf_documents_org_idempotency_key",
        "pdf_documents",
        ["organization_id", "idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_pdf_documents_org_idempotency_key", "pdf_documents", type_="unique")
    op.drop_index("ix_pdf_documents_content_sha256", table_name="pdf_documents")
    op.drop_column("pdf_documents", "processing_completed_at")
    op.drop_column("pdf_documents", "processing_started_at")
    op.drop_column("pdf_documents", "max_processing_attempts")
    op.drop_column("pdf_documents", "processing_attempts")
    op.drop_column("pdf_documents", "idempotency_key")
    op.drop_column("pdf_documents", "content_sha256")
