"""add webhook url to pdf documents

Revision ID: 20260528_0007
Revises: 20260528_0006
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "20260528_0007"
down_revision: Union[str, None] = "20260528_0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("pdf_documents", sa.Column("webhook_url", sa.String(length=2048), nullable=True))


def downgrade() -> None:
    op.drop_column("pdf_documents", "webhook_url")
