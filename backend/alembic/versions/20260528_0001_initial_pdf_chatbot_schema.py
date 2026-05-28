"""initial pdf chatbot schema

Revision ID: 20260528_0001
Revises:
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision: str = "20260528_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("create extension if not exists vector")
    op.execute("create extension if not exists pgcrypto")

    op.create_table(
        "pdf_documents",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("filename", sa.String(length=512), nullable=False),
        sa.Column("storage_path", sa.String(length=1024), nullable=True),
        sa.Column("size_bytes", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="uploaded"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "pdf_pages",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=False),
        sa.Column("image_storage_path", sa.String(length=1024), nullable=True),
        sa.Column("text_storage_path", sa.String(length=1024), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["pdf_documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_pdf_pages_document_id", "pdf_pages", ["document_id"])
    op.create_index("ix_pdf_pages_document_page", "pdf_pages", ["document_id", "page_number"], unique=True)
    op.execute(
        "create index ix_pdf_pages_embedding_hnsw on pdf_pages "
        "using hnsw (embedding vector_ip_ops)"
    )


def downgrade() -> None:
    op.drop_index("ix_pdf_pages_embedding_hnsw", table_name="pdf_pages")
    op.drop_index("ix_pdf_pages_document_page", table_name="pdf_pages")
    op.drop_index("ix_pdf_pages_document_id", table_name="pdf_pages")
    op.drop_table("pdf_pages")
    op.drop_table("pdf_documents")
