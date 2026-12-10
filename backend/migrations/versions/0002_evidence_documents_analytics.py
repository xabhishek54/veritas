"""Add source_documents, source_passages, financial_facts, and news_items tables.

Revision ID: 0002_evidence_documents_analytics
Revises: 0001_initial_schema
Create Date: 2026-12-10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_evidence_documents_analytics"
down_revision: str | Sequence[str] | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "source_documents",
        sa.Column("source_id", sa.String(length=128), nullable=False),
        sa.Column("company_code", sa.String(length=64), nullable=True),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_tier", sa.Integer(), nullable=False, server_default="6"),
        sa.Column("title", sa.String(length=512), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["company_code"], ["companies.company_code"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("source_id"),
    )
    op.create_index("ix_source_documents_company_code", "source_documents", ["company_code"])
    op.create_index("ix_source_documents_source_type", "source_documents", ["source_type"])
    op.create_index("ix_source_documents_published_at", "source_documents", ["published_at"])
    op.create_index("ix_source_documents_available_at", "source_documents", ["available_at"])
    op.create_index("ix_source_documents_content_hash", "source_documents", ["content_hash"])
    op.create_index("ix_source_documents_dataset_version", "source_documents", ["dataset_version"])

    op.create_table(
        "source_passages",
        sa.Column("passage_id", sa.String(length=160), nullable=False),
        sa.Column("source_id", sa.String(length=128), nullable=False),
        sa.Column("passage_index", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("row_reference", sa.String(length=128), nullable=True),
        sa.Column("heading", sa.String(length=256), nullable=True),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.ForeignKeyConstraint(["source_id"], ["source_documents.source_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("passage_id"),
    )
    op.create_index("ix_source_passages_source_id", "source_passages", ["source_id"])
    op.create_index("ix_source_passages_dataset_version", "source_passages", ["dataset_version"])

    op.create_table(
        "financial_facts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("company_code", sa.String(length=64), nullable=False),
        sa.Column("metric_name", sa.String(length=128), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=64), nullable=True),
        sa.Column("period_start", sa.Date(), nullable=True),
        sa.Column("period_end", sa.Date(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("document_id", sa.String(length=128), nullable=False),
        sa.Column("passage_id", sa.String(length=160), nullable=True),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.ForeignKeyConstraint(["company_code"], ["companies.company_code"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["document_id"], ["source_documents.source_id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["passage_id"], ["source_passages.passage_id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_financial_facts_company_code", "financial_facts", ["company_code"])
    op.create_index("ix_financial_facts_metric_name", "financial_facts", ["metric_name"])
    op.create_index("ix_financial_facts_published_at", "financial_facts", ["published_at"])
    op.create_index("ix_financial_facts_available_at", "financial_facts", ["available_at"])
    op.create_index("ix_financial_facts_document_id", "financial_facts", ["document_id"])
    op.create_index("ix_financial_facts_dataset_version", "financial_facts", ["dataset_version"])

    op.create_table(
        "news_items",
        sa.Column("item_id", sa.String(length=128), nullable=False),
        sa.Column("company_code", sa.String(length=64), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("headline", sa.String(length=512), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("source_id", sa.String(length=128), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("dataset_version", sa.String(length=128), nullable=False),
        sa.ForeignKeyConstraint(["company_code"], ["companies.company_code"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_id"], ["source_documents.source_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("item_id"),
    )
    op.create_index("ix_news_items_company_code", "news_items", ["company_code"])
    op.create_index("ix_news_items_published_at", "news_items", ["published_at"])
    op.create_index("ix_news_items_available_at", "news_items", ["available_at"])
    op.create_index("ix_news_items_content_hash", "news_items", ["content_hash"])
    op.create_index("ix_news_items_source_type", "news_items", ["source_type"])
    op.create_index("ix_news_items_source_id", "news_items", ["source_id"])
    op.create_index("ix_news_items_dataset_version", "news_items", ["dataset_version"])


def downgrade() -> None:
    op.drop_table("news_items")
    op.drop_table("financial_facts")
    op.drop_table("source_passages")
    op.drop_table("source_documents")
