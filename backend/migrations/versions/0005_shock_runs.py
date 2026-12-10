"""Add shock_runs table for controlled Market Shock Lab scenarios.

Revision ID: 0005_shock_runs
Revises: 0004_forecast_portfolio
Create Date: 2026-12-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_shock_runs"
down_revision: str | Sequence[str] | None = "0004_forecast_portfolio"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "shock_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("base_research_run_id", sa.String(length=36), nullable=False),
        sa.Column("revised_research_run_id", sa.String(length=36), nullable=True),
        sa.Column("scenario_id", sa.String(length=64), nullable=False),
        sa.Column("scenario_title", sa.String(length=256), nullable=False),
        sa.Column("scenario_category", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("classification", sa.String(length=64), nullable=True),
        sa.Column("before_direction", sa.String(length=32), nullable=True),
        sa.Column("after_direction", sa.String(length=32), nullable=True),
        sa.Column("before_probability", sa.Float(), nullable=True),
        sa.Column("after_probability", sa.Float(), nullable=True),
        sa.Column("probability_delta", sa.Float(), nullable=True),
        sa.Column("changed_claims_json", sa.JSON(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("injected_source_id", sa.String(length=128), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["base_research_run_id"], ["research_runs.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["revised_research_run_id"], ["research_runs.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_shock_runs_base_research_run_id", "shock_runs", ["base_research_run_id"])
    op.create_index(
        "ix_shock_runs_revised_research_run_id", "shock_runs", ["revised_research_run_id"]
    )
    op.create_index("ix_shock_runs_scenario_id", "shock_runs", ["scenario_id"])
    op.create_index("ix_shock_runs_status", "shock_runs", ["status"])


def downgrade() -> None:
    op.drop_table("shock_runs")
