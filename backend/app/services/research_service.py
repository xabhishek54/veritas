"""Application service for asynchronous research runs, reports, evidence, and agents."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.ai.prompts.loader import PROMPT_BUNDLE_VERSION
from app.ai.providers.base import LLMProvider
from app.ai.providers.factory import create_llm_provider
from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import (
    AgentOutputModel,
    AuditEventModel,
    CompanyModel,
    ForecastModel,
    ResearchClaimModel,
    ResearchRunModel,
    SourceDocumentModel,
    SourcePassageModel,
)
from app.schemas.research import (
    AgentOutputItem,
    ClaimSourceDetail,
    CreateResearchRequest,
    CreateResearchResponse,
    EvidenceSummaryCounts,
    RedTeamOutput,
    ReportForecastSummary,
    ReportThesisSection,
    ResearchAgentsResponse,
    ResearchClaimItem,
    ResearchEvidenceResponse,
    ResearchReportResponse,
    ResearchRunListResponse,
    ResearchRunStatusResponse,
)
from app.services import forecast_service, portfolio_service
from app.services.context_policy import get_active_manifest, resolve_effective_cutoff
from app.workflows.research_graph import build_research_graph

_IN_PROGRESS_STATUSES = {"QUEUED", "RUNNING", "VALIDATING"}
_REPORT_READY_STATUSES = {"COMPLETED", "COMPLETED_WITH_WARNINGS"}


def mark_stale_runs_interrupted(db: Session) -> int:
    """Mark any runs left in-progress across an unexpected process restart as FAILED."""
    stale = (
        db.execute(
            select(ResearchRunModel).where(ResearchRunModel.status.in_(_IN_PROGRESS_STATUSES))
        )
        .scalars()
        .all()
    )
    for run in stale:
        run.status = "FAILED"
        run.error_message = "Run interrupted by process restart before completion."
        run.completed_at = datetime.now(UTC)
        db.add(
            AuditEventModel(
                research_run_id=run.id,
                event_type="RUN_INTERRUPTED",
                stage=run.current_stage,
                payload_json={"reason": run.error_message},
            )
        )
    if stale:
        db.commit()
    return len(stale)


def create_research_run(
    db: Session,
    settings: Settings,
    req: CreateResearchRequest,
) -> tuple[CreateResearchResponse, bool]:
    """Validate request, persist QUEUED run idempotently, and return (response, is_new)."""
    if req.idempotency_key:
        existing = (
            db.execute(
                select(ResearchRunModel).where(
                    ResearchRunModel.idempotency_key == req.idempotency_key
                )
            )
            .scalars()
            .first()
        )
        if existing is not None:
            return (
                CreateResearchResponse(research_run_id=existing.id, status=existing.status),
                False,
            )

    manifest = get_active_manifest(db, settings)
    if manifest is None:
        raise AppError(
            code="COMPANY_NOT_FOUND",
            message="No dataset has been ingested yet.",
            status_code=404,
        )

    company = (
        db.execute(
            select(CompanyModel).where(
                CompanyModel.dataset_version == manifest.dataset_version,
                CompanyModel.company_code == req.company_code,
            )
        )
        .scalars()
        .first()
    )
    if company is None:
        raise AppError(
            code="COMPANY_NOT_FOUND",
            message=f"Company '{req.company_code}' was not found in the active dataset.",
            status_code=404,
        )

    cutoff_at = resolve_effective_cutoff(manifest, settings, requested_cutoff=req.cutoff_at)
    provider = create_llm_provider(settings)

    run_id = str(uuid.uuid4())
    run = ResearchRunModel(
        id=run_id,
        company_code=company.company_code,
        dataset_version=manifest.dataset_version,
        cutoff_at=cutoff_at,
        horizon_days=req.horizon_days,
        status="QUEUED",
        current_stage="QUEUED",
        completed_stages_json=[],
        llm_provider=provider.provider_name,
        llm_model=settings.llm_model or provider.default_model,
        prompt_bundle_version=PROMPT_BUNDLE_VERSION,
        is_mock_mode=provider.is_mock,
        warnings_json=(
            ["LLM_PROVIDER=mock (deterministic mock mode active)."] if provider.is_mock else []
        ),
        idempotency_key=req.idempotency_key,
    )
    db.add(run)
    db.flush()
    db.add(
        AuditEventModel(
            research_run_id=run_id,
            event_type="RUN_QUEUED",
            stage="QUEUED",
            payload_json={
                "company_code": company.company_code,
                "dataset_version": manifest.dataset_version,
                "cutoff_at": cutoff_at.isoformat() if cutoff_at else None,
            },
        )
    )
    db.commit()
    return CreateResearchResponse(research_run_id=run_id, status="QUEUED"), True


async def execute_research_run(
    *,
    run_id: str,
    session_factory: sessionmaker[Session],
    settings: Settings,
    provider: LLMProvider | None = None,
) -> None:
    """Execute the LangGraph research workflow for a queued run using its own session."""
    with session_factory() as db:
        run = db.get(ResearchRunModel, run_id)
        if run is None:
            return
        if run.status not in {"QUEUED", "FAILED"}:
            return

        active_provider = provider or create_llm_provider(settings)
        run.status = "RUNNING"
        run.started_at = datetime.now(UTC)
        db.commit()

        try:
            graph = build_research_graph(db=db, settings=settings, provider=active_provider)
            initial_state = {
                "run_id": run.id,
                "company_code": run.company_code,
                "cutoff_at": run.cutoff_at.isoformat() if run.cutoff_at else None,
                "horizon_days": run.horizon_days,
                "dataset_version": run.dataset_version,
                "warnings": list(run.warnings_json or []),
            }
            await graph.ainvoke(initial_state)

            refreshed = db.get(ResearchRunModel, run_id)
            if refreshed is not None and refreshed.status in _REPORT_READY_STATUSES:
                forecast_service.commit_forecast_for_run(db, settings, refreshed.id)
                try:
                    portfolio_service.construct_paper_portfolio(
                        db, settings, research_run_id=refreshed.id
                    )
                except AppError as port_exc:
                    refreshed.warnings_json = [
                        *list(refreshed.warnings_json or []),
                        f"Paper portfolio skipped: {port_exc.message}",
                    ]
                    db.commit()
        except Exception as exc:
            db.rollback()
            failed_run = db.get(ResearchRunModel, run_id)
            if failed_run is not None:
                failed_run.status = "FAILED"
                failed_run.error_message = str(exc)
                failed_run.completed_at = datetime.now(UTC)
                db.add(
                    AuditEventModel(
                        research_run_id=run_id,
                        event_type="RUN_FAILED",
                        stage=failed_run.current_stage,
                        payload_json={"error": str(exc)},
                    )
                )
                db.commit()


def _get_run_or_404(db: Session, run_id: str) -> ResearchRunModel:
    run = db.get(ResearchRunModel, run_id)
    if run is None:
        raise AppError(
            code="RESEARCH_NOT_FOUND",
            message=f"Research run '{run_id}' was not found.",
            status_code=404,
        )
    return run


def _to_status_response(run: ResearchRunModel) -> ResearchRunStatusResponse:
    return ResearchRunStatusResponse(
        id=run.id,
        company_code=run.company_code,
        dataset_version=run.dataset_version,
        cutoff_at=run.cutoff_at,
        horizon_days=run.horizon_days,
        status=run.status,
        current_stage=run.current_stage,
        completed_stages=list(run.completed_stages_json or []),
        is_mock_mode=run.is_mock_mode,
        llm_provider=run.llm_provider,
        warnings=list(run.warnings_json or []),
        error=run.error_message,
        started_at=run.started_at,
        completed_at=run.completed_at,
        created_at=run.created_at,
    )


def list_research_runs(
    db: Session,
    *,
    company_code: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> ResearchRunListResponse:
    """List persisted research runs in reverse chronological order."""
    filters = []
    if company_code:
        filters.append(ResearchRunModel.company_code == company_code)

    total = (
        db.execute(select(func.count(ResearchRunModel.id)).where(*filters)).scalar_one() or 0
    )
    rows = (
        db.execute(
            select(ResearchRunModel)
            .where(*filters)
            .order_by(ResearchRunModel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )
    return ResearchRunListResponse(
        items=[_to_status_response(r) for r in rows],
        total=int(total),
        limit=limit,
        offset=offset,
    )


def get_research_status(db: Session, run_id: str) -> ResearchRunStatusResponse:
    """Return status, stage progression, warnings, and timestamps for a run."""
    return _to_status_response(_get_run_or_404(db, run_id))


def get_research_report(db: Session, run_id: str) -> ResearchReportResponse:
    """Return full research report once run reaches COMPLETED or COMPLETED_WITH_WARNINGS."""
    run = _get_run_or_404(db, run_id)
    if run.status not in _REPORT_READY_STATUSES or run.thesis_json is None:
        raise AppError(
            code="RESEARCH_NOT_READY",
            message=f"Research run '{run_id}' has status '{run.status}'; report is not ready.",
            status_code=409,
        )

    thesis_data = run.thesis_json
    threat_data = (
        RedTeamOutput.model_validate(run.threat_assessment_json)
        if run.threat_assessment_json
        else None
    )
    evidence_summary = EvidenceSummaryCounts.model_validate(run.evidence_summary_json or {})

    latest_forecast = (
        db.execute(
            select(ForecastModel)
            .where(ForecastModel.research_run_id == run.id)
            .order_by(ForecastModel.forecast_version.desc())
        )
        .scalars()
        .first()
    )
    forecast_summary = (
        ReportForecastSummary(
            forecast_id=latest_forecast.id,
            event_type=latest_forecast.forecast_type,
            probability=latest_forecast.probability,
            statistical_probability=latest_forecast.statistical_probability,
            horizon_days=latest_forecast.horizon_days,
            benchmark_definition=latest_forecast.benchmark_definition,
            calibration_status=latest_forecast.calibration_status,
        )
        if latest_forecast is not None
        else None
    )

    return ResearchReportResponse(
        run_id=run.id,
        company_code=run.company_code,
        dataset_version=run.dataset_version,
        cutoff_at=run.cutoff_at,
        status=run.status,
        is_mock_mode=run.is_mock_mode,
        llm_provider=run.llm_provider,
        llm_model=run.llm_model,
        prompt_bundle_version=run.prompt_bundle_version,
        thesis=ReportThesisSection(
            direction=thesis_data.get("direction", "INCONCLUSIVE"),
            summary=thesis_data.get("summary", ""),
            research_probability=thesis_data.get("research_probability"),
            horizon_days=thesis_data.get("horizon_days"),
            bull_arguments=thesis_data.get("bull_arguments", []),
            bear_arguments=thesis_data.get("bear_arguments", []),
            accepted_bull_claim_ids=thesis_data.get("accepted_bull_claim_ids", []),
            accepted_bear_claim_ids=thesis_data.get("accepted_bear_claim_ids", []),
            rejected_claim_ids=thesis_data.get("rejected_claim_ids", []),
            unresolved_disagreements=thesis_data.get("unresolved_disagreements", []),
            invalidation_conditions=thesis_data.get("invalidation_conditions", []),
        ),
        forecast=forecast_summary,
        evidence_summary=evidence_summary,
        threat_assessment=threat_data,
        risks=thesis_data.get("key_risks", []),
        limitations=thesis_data.get("limitations", []),
        warnings=list(run.warnings_json or []),
    )


def get_research_evidence(
    db: Session,
    run_id: str,
    *,
    status_filter: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> ResearchEvidenceResponse:
    """Return claim-level verification records hydrated with stored passage texts."""
    _get_run_or_404(db, run_id)
    filters = [ResearchClaimModel.research_run_id == run_id]
    if status_filter:
        filters.append(ResearchClaimModel.verification_status == status_filter)

    total = (
        db.execute(select(func.count(ResearchClaimModel.id)).where(*filters)).scalar_one() or 0
    )
    claims = (
        db.execute(
            select(ResearchClaimModel)
            .where(*filters)
            .order_by(ResearchClaimModel.id.asc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )

    passage_ids = {
        ref["passage_id"]
        for c in claims
        for ref in (c.evidence_refs_json or [])
        if ref.get("passage_id")
    }
    passage_map: dict[str, tuple[SourcePassageModel, SourceDocumentModel]] = {}
    if passage_ids:
        rows = db.execute(
            select(SourcePassageModel, SourceDocumentModel)
            .join(
                SourceDocumentModel,
                SourcePassageModel.source_id == SourceDocumentModel.source_id,
            )
            .where(SourcePassageModel.passage_id.in_(passage_ids))
        ).all()
        passage_map = {p.passage_id: (p, d) for p, d in rows}

    items: list[ResearchClaimItem] = []
    for c in claims:
        sources: list[ClaimSourceDetail] = []
        for ref in c.evidence_refs_json or []:
            pid = ref.get("passage_id", "")
            sid = ref.get("source_id", "")
            matched = passage_map.get(pid)
            if matched is not None:
                p, d = matched
                sources.append(
                    ClaimSourceDetail(
                        source_id=d.source_id,
                        passage_id=p.passage_id,
                        page_number=p.page_number,
                        row_reference=p.row_reference,
                        source_type=d.source_type,
                        available_at=d.available_at,
                        passage_text=p.text,
                    )
                )
            else:
                sources.append(ClaimSourceDetail(source_id=sid, passage_id=pid))

        items.append(
            ResearchClaimItem(
                claim_id=c.claim_id,
                agent_name=c.agent_name,
                claim_text=c.claim_text,
                claim_type=c.claim_type,
                verification_status=c.verification_status,
                explanation=c.explanation,
                security_warnings=list(c.security_warnings_json or []),
                sources=sources,
            )
        )

    return ResearchEvidenceResponse(items=items, total=int(total), limit=limit, offset=offset)


def get_research_agents(db: Session, run_id: str) -> ResearchAgentsResponse:
    """Return structured per-agent outputs and provenance for a run."""
    _get_run_or_404(db, run_id)
    rows = (
        db.execute(
            select(AgentOutputModel)
            .where(AgentOutputModel.research_run_id == run_id)
            .order_by(AgentOutputModel.id.asc())
        )
        .scalars()
        .all()
    )
    items = [
        AgentOutputItem(
            agent_name=r.agent_name,
            status=r.status,
            provider=r.provider,
            model=r.model,
            prompt_version=r.prompt_version,
            input_hash=r.input_hash,
            output=r.output_json,
            error_message=r.error_message,
            started_at=r.started_at,
            completed_at=r.completed_at,
        )
        for r in rows
    ]
    return ResearchAgentsResponse(run_id=run_id, items=items)
