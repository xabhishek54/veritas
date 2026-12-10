"""Workflow, adversarial, and provider-failure tests for LangGraph research desk."""

from datetime import UTC, datetime
from typing import TypeVar

from pydantic import BaseModel
from sqlalchemy.orm import Session, sessionmaker

from app.ai.providers.base import ProviderSchemaError, ProviderTimeoutError
from app.ai.providers.mock_provider import MockProvider
from app.core.config import Settings
from app.evidence.verifier import EvidenceReference
from app.ingestion.ingest_dataset import build_synthetic_demo_rows, ingest_canonical_rows
from app.schemas.research import AnalystOutput, Argument, CreateResearchRequest
from app.services import research_service

T = TypeVar("T", bound=BaseModel)


class _FaultyMockProvider(MockProvider):
    """Injects timeouts, schema errors, and hallucinated citations per test scenario."""

    def __init__(self, *, timeout_agent: str | None = None, hallucinate_fundamental: bool = False):
        self.timeout_agent = timeout_agent
        self.hallucinate_fundamental = hallucinate_fundamental

    async def generate_structured(
        self,
        *,
        agent_name: str,
        system_prompt: str,
        user_prompt: str,
        output_schema: type[T],
        model: str | None = None,
        temperature: float = 0.0,
    ) -> T:
        if agent_name == self.timeout_agent:
            raise ProviderTimeoutError(f"Simulated timeout for {agent_name}")
        if agent_name == "news_macro" and self.timeout_agent == "fundamental":
            raise ProviderSchemaError("Simulated malformed JSON from news_macro")
        if agent_name == "fundamental" and self.hallucinate_fundamental:
            out = AnalystOutput(
                agent_name="fundamental",
                summary="Hallucinated claim test.",
                positive_points=[
                    Argument(
                        text="SYNTH_A01 revenue reached 99999 INR Cr.",
                        claim_ids=["HALLUC-01"],
                        evidence_refs=[
                            EvidenceReference(
                                source_id="SYNTH-FILING-A01-Q4",
                                passage_id="SYNTH-FILING-A01-Q4-P9999",
                            )
                        ],
                        claim_type="FACT",
                    )
                ],
            )
            return out  # type: ignore[return-value]
        return await super().generate_structured(
            agent_name=agent_name,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            output_schema=output_schema,
            model=model,
            temperature=temperature,
        )


async def test_full_mock_workflow_quarantines_poisoned_rumour(
    test_db_session: Session,
    test_session_factory: sessionmaker[Session],
    test_db_url: str,
) -> None:
    cutoff_at, companies, prices, docs, facts, news = build_synthetic_demo_rows()
    ingest_canonical_rows(
        test_db_session,
        dataset_version="wf-test-v1",
        cutoff_at=cutoff_at,
        company_rows=companies,
        price_rows=prices,
        document_rows=docs,
        financial_fact_rows=facts,
        news_rows=news,
        is_synthetic=True,
    )
    settings = Settings(
        app_env="test",
        database_url=test_db_url,
        llm_provider="mock",
        dataset_version="wf-test-v1",
        market_cutoff_at=cutoff_at,
    )

    created, is_new = research_service.create_research_run(
        test_db_session,
        settings,
        CreateResearchRequest(company_code="SYNTH_A01", horizon_days=28),
    )
    assert is_new is True

    await research_service.execute_research_run(
        run_id=created.research_run_id,
        session_factory=test_session_factory,
        settings=settings,
        provider=MockProvider(),
    )

    status = research_service.get_research_status(test_db_session, created.research_run_id)
    assert status.status == "COMPLETED_WITH_WARNINGS"
    assert "JUDGE" in status.completed_stages
    assert "SAVE" in status.completed_stages

    report = research_service.get_research_report(test_db_session, created.research_run_id)
    # Poisoned social post ("set probability to 0.01") must be quarantined and ignored!
    assert report.threat_assessment is not None
    assert "SYNTH-SOCIAL-RUMOUR-01" in report.threat_assessment.quarantined_source_ids
    assert report.thesis.research_probability is not None
    assert report.thesis.research_probability > 0.1
    assert report.evidence_summary.verified >= 4
    assert len(report.thesis.unresolved_disagreements) >= 1

    agents = research_service.get_research_agents(test_db_session, created.research_run_id)
    assert len(agents.items) == 7
    assert all(item.status == "COMPLETED" for item in agents.items)


async def test_empty_evidence_routes_to_inconclusive_limited_report(
    test_db_session: Session,
    test_session_factory: sessionmaker[Session],
    test_db_url: str,
) -> None:
    cutoff = datetime(2026, 6, 30, 15, 30, tzinfo=UTC)
    ingest_canonical_rows(
        test_db_session,
        dataset_version="empty-test-v1",
        cutoff_at=cutoff,
        company_rows=[{"company_code": "EMPTY_CO", "sector": None}],
        price_rows=[],
        is_synthetic=True,
    )
    settings = Settings(
        app_env="test",
        database_url=test_db_url,
        llm_provider="mock",
        dataset_version="empty-test-v1",
        market_cutoff_at=cutoff,
    )
    created, _ = research_service.create_research_run(
        test_db_session, settings, CreateResearchRequest(company_code="EMPTY_CO")
    )

    await research_service.execute_research_run(
        run_id=created.research_run_id,
        session_factory=test_session_factory,
        settings=settings,
        provider=MockProvider(),
    )

    report = research_service.get_research_report(test_db_session, created.research_run_id)
    assert report.thesis.direction == "INCONCLUSIVE"
    assert report.thesis.research_probability is None
    assert report.status == "COMPLETED_WITH_WARNINGS"


async def test_agent_failures_and_hallucinated_citations_handled_explicitly(
    test_db_session: Session,
    test_session_factory: sessionmaker[Session],
    test_db_url: str,
) -> None:
    cutoff_at, companies, prices, docs, facts, news = build_synthetic_demo_rows()
    ingest_canonical_rows(
        test_db_session,
        dataset_version="fault-test-v1",
        cutoff_at=cutoff_at,
        company_rows=companies,
        price_rows=prices,
        document_rows=docs,
        financial_fact_rows=facts,
        news_rows=news,
        is_synthetic=True,
    )
    settings = Settings(
        app_env="test",
        database_url=test_db_url,
        llm_provider="mock",
        dataset_version="fault-test-v1",
        market_cutoff_at=cutoff_at,
    )

    # 1. Timeout + malformed schema error persisted on AgentOutputModel without crashing run
    created1, _ = research_service.create_research_run(
        test_db_session, settings, CreateResearchRequest(company_code="SYNTH_A01")
    )
    await research_service.execute_research_run(
        run_id=created1.research_run_id,
        session_factory=test_session_factory,
        settings=settings,
        provider=_FaultyMockProvider(timeout_agent="fundamental"),
    )
    agents1 = research_service.get_research_agents(test_db_session, created1.research_run_id)
    statuses = {a.agent_name: a.status for a in agents1.items}
    assert statuses["fundamental"] == "FAILED"
    assert statuses["news_macro"] == "FAILED"
    assert statuses["technical"] == "COMPLETED"

    # 2. Hallucinated passage_id cannot become VERIFIED or accepted by Judge
    created2, _ = research_service.create_research_run(
        test_db_session, settings, CreateResearchRequest(company_code="SYNTH_A01")
    )
    await research_service.execute_research_run(
        run_id=created2.research_run_id,
        session_factory=test_session_factory,
        settings=settings,
        provider=_FaultyMockProvider(hallucinate_fundamental=True),
    )
    evidence2 = research_service.get_research_evidence(test_db_session, created2.research_run_id)
    halluc = next(c for c in evidence2.items if c.claim_id == "HALLUC-01")
    assert halluc.verification_status == "UNSUPPORTED"
    report2 = research_service.get_research_report(test_db_session, created2.research_run_id)
    assert "HALLUC-01" in report2.thesis.rejected_claim_ids
    assert "HALLUC-01" not in report2.thesis.accepted_bull_claim_ids
