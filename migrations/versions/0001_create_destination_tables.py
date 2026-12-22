"""Create destinations, saved destinations, and search history tables.

Revision ID: 0001_create_destination_tables
Revises:
Create Date: 2026-12-22
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_create_destination_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "destinations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider_location_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("admin1", sa.String(length=200), nullable=True),
        sa.Column("country_code", sa.String(length=2), nullable=True),
        sa.Column("country_name", sa.String(length=120), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("timezone", sa.String(length=80), nullable=True),
        sa.Column("elevation_m", sa.Float(), nullable=True),
        sa.Column("population", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("provider_location_id", name="uq_destinations_provider_location_id"),
    )
    op.create_index(
        "ix_destinations_provider_location_id",
        "destinations",
        ["provider_location_id"],
    )

    op.create_table(
        "saved_destinations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("destination_id", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["destination_id"],
            ["destinations.id"],
            name="fk_saved_destinations_destination_id",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint("destination_id", name="uq_saved_destinations_destination_id"),
    )

    op.create_table(
        "search_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("query_text", sa.String(length=200), nullable=False),
        sa.Column("normalized_query", sa.String(length=200), nullable=False),
        sa.Column("matched_count", sa.Integer(), nullable=False),
        sa.Column("selected_destination_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["selected_destination_id"],
            ["destinations.id"],
            name="fk_search_history_selected_destination_id",
            ondelete="SET NULL",
        ),
    )
    op.create_index("ix_search_history_normalized_query", "search_history", ["normalized_query"])
    op.create_index("ix_search_history_created_at", "search_history", ["created_at"])


def downgrade():
    op.drop_index("ix_search_history_created_at", table_name="search_history")
    op.drop_index("ix_search_history_normalized_query", table_name="search_history")
    op.drop_table("search_history")
    op.drop_table("saved_destinations")
    op.drop_index("ix_destinations_provider_location_id", table_name="destinations")
    op.drop_table("destinations")
