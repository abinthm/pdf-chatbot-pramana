"""document intelligence blocks

Revision ID: 20260528_0006
Revises: 20260528_0005
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20260528_0006"
down_revision: Union[str, None] = "20260528_0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pdf_blocks",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("block_type", sa.String(length=32), nullable=False),
        sa.Column("section_path", sa.String(length=1024), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("bbox", postgresql.JSONB(), nullable=True),
        sa.Column("extra_metadata", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["pdf_documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", "sort_order", name="uq_pdf_blocks_document_sort_order"),
    )
    op.create_index("ix_pdf_blocks_document_id", "pdf_blocks", ["document_id"])
    op.create_index("ix_pdf_blocks_document_page", "pdf_blocks", ["document_id", "page_number"])
    op.add_column("pdf_chunks", sa.Column("section_path", sa.String(length=1024), nullable=True))
    op.add_column("pdf_chunks", sa.Column("block_types", postgresql.JSONB(), nullable=True))


def downgrade() -> None:
    op.drop_column("pdf_chunks", "block_types")
    op.drop_column("pdf_chunks", "section_path")
    op.drop_index("ix_pdf_blocks_document_page", table_name="pdf_blocks")
    op.drop_index("ix_pdf_blocks_document_id", table_name="pdf_blocks")
    op.drop_table("pdf_blocks")
