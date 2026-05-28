"""add processing job tracking

Revision ID: 20260528_0002
Revises: 20260528_0001
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260528_0002"
down_revision: Union[str, None] = "20260528_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("pdf_documents", sa.Column("job_id", sa.String(length=128), nullable=True))
    op.add_column("pdf_documents", sa.Column("total_pages", sa.Integer(), nullable=True))
    op.add_column(
        "pdf_documents",
        sa.Column("processed_pages", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column("pdf_documents", sa.Column("error_message", sa.Text(), nullable=True))
    op.create_index("ix_pdf_documents_job_id", "pdf_documents", ["job_id"])


def downgrade() -> None:
    op.drop_index("ix_pdf_documents_job_id", table_name="pdf_documents")
    op.drop_column("pdf_documents", "error_message")
    op.drop_column("pdf_documents", "processed_pages")
    op.drop_column("pdf_documents", "total_pages")
    op.drop_column("pdf_documents", "job_id")
