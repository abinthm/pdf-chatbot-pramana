"""add auth and tenant scope

Revision ID: 20260528_0003
Revises: 20260528_0002
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20260528_0003"
down_revision: Union[str, None] = "20260528_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

LOCAL_DEV_ORG_ID = "00000000-0000-0000-0000-000000000001"


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_organizations_slug", "organizations", ["slug"])

    op.create_table(
        "api_keys",
        sa.Column("id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key_hash"),
    )
    op.create_index("ix_api_keys_key_hash", "api_keys", ["key_hash"])
    op.create_index("ix_api_keys_organization_id", "api_keys", ["organization_id"])

    op.execute(
        f"""
        insert into organizations (id, name, slug)
        values ('{LOCAL_DEV_ORG_ID}', 'Local Development', 'local-dev')
        on conflict (slug) do nothing
        """
    )

    op.add_column("pdf_documents", sa.Column("organization_id", sa.UUID(), nullable=True))
    op.execute(f"update pdf_documents set organization_id = '{LOCAL_DEV_ORG_ID}' where organization_id is null")
    op.alter_column("pdf_documents", "organization_id", nullable=False)
    op.create_index("ix_pdf_documents_organization_id", "pdf_documents", ["organization_id"])
    op.create_foreign_key(
        "fk_pdf_documents_organization_id",
        "pdf_documents",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_unique_constraint("uq_pdf_documents_org_id_id", "pdf_documents", ["organization_id", "id"])


def downgrade() -> None:
    op.drop_constraint("uq_pdf_documents_org_id_id", "pdf_documents", type_="unique")
    op.drop_constraint("fk_pdf_documents_organization_id", "pdf_documents", type_="foreignkey")
    op.drop_index("ix_pdf_documents_organization_id", table_name="pdf_documents")
    op.drop_column("pdf_documents", "organization_id")
    op.drop_index("ix_api_keys_organization_id", table_name="api_keys")
    op.drop_index("ix_api_keys_key_hash", table_name="api_keys")
    op.drop_table("api_keys")
    op.drop_index("ix_organizations_slug", table_name="organizations")
    op.drop_table("organizations")
