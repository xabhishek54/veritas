"""Initial Day 1 schema: dataset manifests, companies, price observations, quarantine.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "dataset_manifests",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.Column("cutoff_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("mappings_version", sa.String(length=32), nullable=False, server_default="1"),
        sa.Column("files_json", sa.JSON(), nullable=False),
        sa.Column("ingestion_report_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dataset_version"),
    )

    op.create_table(
        "companies",
        sa.Column("company_code", sa.String(length=64), nullable=False),
        sa.Column("sector", sa.String(length=128), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("company_code"),
    )
    op.create_index("ix_companies_dataset_version", "companies", ["dataset_version"])

    op.create_table(
        "price_observations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_code", sa.String(length=64), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Float(), nullable=True),
        sa.Column("high", sa.Float(), nullable=True),
        sa.Column("low", sa.Float(), nullable=True),
        sa.Column("close", sa.Float(), nullable=False),
        sa.Column("volume", sa.Float(), nullable=True),
        sa.Column("source_record_id", sa.String(length=128), nullable=True),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.ForeignKeyConstraint(["company_code"], ["companies.company_code"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "company_code",
            "observed_at",
            "dataset_version",
            name="uq_price_company_observed_version",
        ),
    )
    op.create_index("ix_price_observations_company_code", "price_observations", ["company_code"])
    op.create_index("ix_price_observations_observed_at", "price_observations", ["observed_at"])
    op.create_index("ix_price_observations_available_at", "price_observations", ["available_at"])
    op.create_index(
        "ix_price_observations_dataset_version", "price_observations", ["dataset_version"]
    )

    op.create_table(
        "ingestion_quarantine",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.Column("source_file", sa.String(length=512), nullable=False),
        sa.Column("row_reference", sa.String(length=128), nullable=False),
        sa.Column("record_type", sa.String(length=64), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("raw_payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_ingestion_quarantine_dataset_version", "ingestion_quarantine", ["dataset_version"]
    )


def downgrade() -> None:
    op.drop_index("ix_ingestion_quarantine_dataset_version", table_name="ingestion_quarantine")
    op.drop_table("ingestion_quarantine")
    op.drop_index("ix_price_observations_dataset_version", table_name="price_observations")
    op.drop_index("ix_price_observations_available_at", table_name="price_observations")
    op.drop_index("ix_price_observations_observed_at", table_name="price_observations")
    op.drop_index("ix_price_observations_company_code", table_name="price_observations")
    op.drop_table("price_observations")
    op.drop_index("ix_companies_dataset_version", table_name="companies")
    op.drop_table("companies")
    op.drop_table("dataset_manifests")
