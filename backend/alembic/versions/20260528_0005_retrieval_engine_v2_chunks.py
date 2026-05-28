"""retrieval engine v2 chunks

Revision ID: 20260528_0005
Revises: 20260528_0004
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

revision: str = "20260528_0005"
down_revision: Union[str, None] = "20260528_0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "pdf_chunks",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("document_id", sa.UUID(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("page_start", sa.Integer(), nullable=False),
        sa.Column("page_end", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.Column("search_vector", postgresql.TSVECTOR(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["pdf_documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_id", "chunk_index", name="uq_pdf_chunks_document_chunk_index"),
    )
    op.create_index("ix_pdf_chunks_document_id", "pdf_chunks", ["document_id"])
    op.execute("create index ix_pdf_chunks_embedding_hnsw on pdf_chunks using hnsw (embedding vector_ip_ops)")
    op.execute("create index ix_pdf_chunks_search_vector on pdf_chunks using gin (search_vector)")
    op.execute(
        """
        create function pdf_chunks_search_vector_update() returns trigger as $$
        begin
            new.search_vector := to_tsvector('english', coalesce(new.text, ''));
            return new;
        end
        $$ language plpgsql
        """
    )
    op.execute(
        """
        create trigger trg_pdf_chunks_search_vector_update
        before insert or update of text on pdf_chunks
        for each row execute function pdf_chunks_search_vector_update()
        """
    )


def downgrade() -> None:
    op.execute("drop trigger if exists trg_pdf_chunks_search_vector_update on pdf_chunks")
    op.execute("drop function if exists pdf_chunks_search_vector_update")
    op.drop_index("ix_pdf_chunks_search_vector", table_name="pdf_chunks")
    op.drop_index("ix_pdf_chunks_embedding_hnsw", table_name="pdf_chunks")
    op.drop_index("ix_pdf_chunks_document_id", table_name="pdf_chunks")
    op.drop_table("pdf_chunks")
