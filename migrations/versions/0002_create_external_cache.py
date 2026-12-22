"""Create the external_cache table.

Revision ID: 0002_create_external_cache
Revises: 0001_create_destination_tables
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_create_external_cache"
down_revision = "0001_create_destination_tables"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "external_cache",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("cache_key", sa.String(length=255), nullable=False),
        sa.Column("provider", sa.String(length=80), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("cache_key", name="uq_external_cache_cache_key"),
    )
    op.create_index("ix_external_cache_expires_at", "external_cache", ["expires_at"])


def downgrade():
    op.drop_index("ix_external_cache_expires_at", table_name="external_cache")
    op.drop_table("external_cache")
