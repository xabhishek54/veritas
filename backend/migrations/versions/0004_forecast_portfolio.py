"""Add forecasts, sealed_outcomes, portfolios, and portfolio_positions tables.

Revision ID: 0004_forecast_portfolio
Revises: 0003_research_workflow
Create Date: 2026-12-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_forecast_portfolio"
down_revision: str | Sequence[str] | None = "0003_research_workflow"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "forecasts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("research_run_id", sa.String(length=36), nullable=False),
        sa.Column("company_code", sa.String(length=64), nullable=False),
        sa.Column("forecast_type", sa.String(length=64), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("forecast_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("previous_forecast_id", sa.String(length=36), nullable=True),
        sa.Column("idempotency_key", sa.String(length=160), nullable=False),
        sa.Column("probability", sa.Float(), nullable=True),
        sa.Column("statistical_probability", sa.Float(), nullable=True),
        sa.Column("research_probability", sa.Float(), nullable=True),
        sa.Column("event_definition", sa.String(length=256), nullable=False),
        sa.Column("benchmark_definition", sa.String(length=128), nullable=False),
        sa.Column("return_convention", sa.String(length=64), nullable=False),
        sa.Column("origin_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.Column("cutoff_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("model_version", sa.String(length=64), nullable=False),
        sa.Column("prompt_version", sa.String(length=32), nullable=False),
        sa.Column("evidence_snapshot_hash", sa.String(length=64), nullable=False),
        sa.Column("calibration_status", sa.String(length=64), nullable=False),
        sa.Column("limitations_json", sa.JSON(), nullable=False),
        sa.Column("committed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["company_code"], ["companies.company_code"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["previous_forecast_id"], ["forecasts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["research_run_id"], ["research_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
    )
    op.create_index("ix_forecasts_research_run_id", "forecasts", ["research_run_id"])
    op.create_index("ix_forecasts_company_code", "forecasts", ["company_code"])
    op.create_index("ix_forecasts_dataset_version", "forecasts", ["dataset_version"])

    op.create_table(
        "sealed_outcomes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_code", sa.String(length=64), nullable=False),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.Column("origin_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("horizon_days", sa.Integer(), nullable=False),
        sa.Column("company_return", sa.Float(), nullable=False),
        sa.Column("benchmark_return", sa.Float(), nullable=False),
        sa.Column("outcome", sa.Integer(), nullable=False),
        sa.Column("is_authorized", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("source_label", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sealed_outcomes_company_code", "sealed_outcomes", ["company_code"])
    op.create_index("ix_sealed_outcomes_dataset_version", "sealed_outcomes", ["dataset_version"])

    op.create_table(
        "portfolios",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("research_run_id", sa.String(length=36), nullable=True),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.Column("cutoff_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("capital_assumption", sa.Float(), nullable=False),
        sa.Column("benchmark_definition", sa.String(length=128), nullable=False),
        sa.Column("allocation_policy_version", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("cash_weight", sa.Float(), nullable=False),
        sa.Column("constraints_json", sa.JSON(), nullable=False),
        sa.Column("risk_metrics_json", sa.JSON(), nullable=False),
        sa.Column("warnings_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["research_run_id"], ["research_runs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_portfolios_research_run_id", "portfolios", ["research_run_id"])
    op.create_index("ix_portfolios_dataset_version", "portfolios", ["dataset_version"])
    op.create_index("ix_portfolios_status", "portfolios", ["status"])

    op.create_table(
        "portfolio_positions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("portfolio_id", sa.String(length=36), nullable=False),
        sa.Column("company_code", sa.String(length=64), nullable=False),
        sa.Column("sector", sa.String(length=128), nullable=True),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column("allocation_amount", sa.Float(), nullable=False),
        sa.Column("annualised_volatility", sa.Float(), nullable=True),
        sa.Column("risk_contribution", sa.Float(), nullable=True),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("source_forecast_id", sa.String(length=36), nullable=True),
        sa.ForeignKeyConstraint(["company_code"], ["companies.company_code"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["portfolio_id"], ["portfolios.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_forecast_id"], ["forecasts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("portfolio_id", "company_code", name="uq_portfolio_company"),
    )
    op.create_index("ix_portfolio_positions_portfolio_id", "portfolio_positions", ["portfolio_id"])


def downgrade() -> None:
    op.drop_table("portfolio_positions")
    op.drop_table("portfolios")
    op.drop_table("sealed_outcomes")
    op.drop_table("forecasts")
