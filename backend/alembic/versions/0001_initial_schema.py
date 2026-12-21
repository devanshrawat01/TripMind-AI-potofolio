"""Initial schema: users, trips, trip_versions.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_users_id", "users", ["id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "trips",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("destination", sa.String(length=100), nullable=False),
        sa.Column("start_date", sa.String(length=20), nullable=False),
        sa.Column("end_date", sa.String(length=20), nullable=False),
        sa.Column("travelers", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("budget_inr", sa.Float(), nullable=False),
        sa.Column("request_json", sa.JSON(), nullable=False),
        sa.Column("itinerary_json", sa.JSON(), nullable=False),
        sa.Column("reality_report_json", sa.JSON(), nullable=False),
        sa.Column("budget_report_json", sa.JSON(), nullable=False),
        sa.Column("provider_used", sa.String(length=40), nullable=False, server_default="mock"),
        sa.Column("fallback_message", sa.Text(), nullable=True),
        sa.Column("share_token", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_trips_id", "trips", ["id"])
    op.create_index("ix_trips_user_id", "trips", ["user_id"])
    op.create_index("ix_trips_destination", "trips", ["destination"])
    op.create_index("ix_trips_share_token", "trips", ["share_token"], unique=True)

    op.create_table(
        "trip_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("trip_id", sa.Integer(), sa.ForeignKey("trips.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("change_note", sa.String(length=255), nullable=False),
        sa.Column("itinerary_json", sa.JSON(), nullable=False),
        sa.Column("reality_report_json", sa.JSON(), nullable=False),
        sa.Column("budget_report_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_trip_versions_id", "trip_versions", ["id"])
    op.create_index("ix_trip_versions_trip_id", "trip_versions", ["trip_id"])


def downgrade() -> None:
    op.drop_table("trip_versions")
    op.drop_table("trips")
    op.drop_table("users")
