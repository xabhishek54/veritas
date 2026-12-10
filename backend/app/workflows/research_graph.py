"""LangGraph multi-agent research workflow (docs/07-agent-workflow.md)."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.agents.runner import invoke_structured_agent
from app.ai.providers.base import LLMProvider
from app.analytics.fundamentals import compute_fundamental_metrics
from app.analytics.technical import compute_technical_metrics
from app.core.config import Settings
from app.db.models import (
    AgentOutputModel,
    AuditEventModel,
    FinancialFactModel,
    PriceObservationModel,
    ResearchClaimModel,
    ResearchRunModel,
)
from app.documents.chunker import sha256_text
from app.documents.retrieval import list_eligible_passages
from app.evidence.verifier import Claim, EvidenceReference, verify_claim_deterministic
from app.schemas.research import (
    AnalystOutput,
    DebateOutput,
    EvidenceSummaryCounts,
    JudgeOutput,
    RedTeamOutput,
    RedTeamSourceFlag,
)


class ResearchState(TypedDict, total=False):
    run_id: str
    company_code: str
    cutoff_at: str | None
    horizon_days: int | None
    dataset_version: str
    extra_dataset_versions: list[str]

    market_context: dict
    financial_context: dict
    document_passages: list[dict]
    news_context: list[dict]
    security_assessments: list[dict]
    analytics: dict
    input_snapshot_hash: str

    fundamental_output: dict | None
    technical_output: dict | None
    news_output: dict | None
    agent_records: list[dict]

    evidence_results: list[dict]
    evidence_summary: dict
    critical_evidence_valid: bool
    threat_assessment: dict

    bull_output: dict | None
    bear_output: dict | None
    judge_output: dict

    completed_stages: list[str]
    warnings: list[str]
    errors: list[str]
    final_status: str


def _parse_iso(dt_str: str | None) -> datetime | None:
    if not dt_str:
        return None
    parsed = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    return parsed.replace(tzinfo=UTC) if parsed.tzinfo is None else parsed.astimezone(UTC)


def _record_stage(db: Session, run_id: str, stage: str, status: str | None = None) -> None:
    run = db.get(ResearchRunModel, run_id)
    if run is None:
        return
    if status:
        run.status = status
    run.current_stage = stage
    completed = list(run.completed_stages_json or [])
    if stage not in completed:
        completed.append(stage)
    run.completed_stages_json = completed
    db.add(
        AuditEventModel(
            research_run_id=run_id,
            event_type="STAGE_TRANSITION",
            stage=stage,
            payload_json={"status": run.status},
        )
    )
    db.commit()


def build_research_graph(
    *,
    db: Session,
    settings: Settings,
    provider: LLMProvider,
):
    """Compile the LangGraph StateGraph bound to injected db, settings, and provider."""

    async def load_context_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        company_code = state["company_code"]
        dataset_version = state["dataset_version"]
        cutoff_dt = _parse_iso(state.get("cutoff_at"))

        _record_stage(db, run_id, "LOAD", status="RUNNING")

        price_stmt = (
            select(PriceObservationModel)
            .where(
                PriceObservationModel.dataset_version == dataset_version,
                PriceObservationModel.company_code == company_code,
            )
            .order_by(PriceObservationModel.observed_at.asc())
        )
        if cutoff_dt is not None:
            price_stmt = price_stmt.where(PriceObservationModel.available_at <= cutoff_dt)
        prices = db.execute(price_stmt).scalars().all()

        fact_stmt = select(FinancialFactModel).where(
            FinancialFactModel.dataset_version == dataset_version,
            FinancialFactModel.company_code == company_code,
            FinancialFactModel.available_at.is_not(None),
        )
        if cutoff_dt is not None:
            fact_stmt = fact_stmt.where(FinancialFactModel.available_at <= cutoff_dt)
        facts = db.execute(fact_stmt).scalars().all()

        passage_list = list_eligible_passages(
            db,
            settings,
            company_code=company_code,
            include_macro=True,
            limit=100,
            offset=0,
            extra_dataset_versions=state.get("extra_dataset_versions"),
        )

        passages_dicts = [p.model_dump(mode="json") for p in passage_list.items]
        security_assessments = [
            {
                "source_id": p.source_id,
                "passage_id": p.passage_id,
                "source_type": p.source_type,
                "source_tier": p.source_tier,
                "temporally_eligible": True,
                "has_instruction_injection": "EMBEDDED_INSTRUCTION_DETECTED" in p.risk_flags,
                "contains_uncorroborated_allegation": (
                    "UNCORROBORATED_ALLEGATION_LOW_TRUST_SOURCE" in p.risk_flags
                ),
                "risk_flags": p.risk_flags,
                "recommended_action": p.recommended_action,
            }
            for p in passage_list.items
        ]

        market_ctx = {
            "price_count": len(prices),
            "earliest_price": prices[0].observed_at.isoformat() if prices else None,
            "latest_price": prices[-1].observed_at.isoformat() if prices else None,
            "latest_close": prices[-1].close if prices else None,
            "_raw_prices": prices,
        }
        financial_ctx = {
            "fact_count": len(facts),
            "_raw_facts": facts,
        }
        news_ctx = [
            p
            for p in passages_dicts
            if p["source_type"]
            in {"MACRO_RELEASE", "ESTABLISHED_NEWS", "PUBLISHER", "SOCIAL_POST", "UNKNOWN"}
        ]
        snapshot_hash = sha256_text(
            json.dumps(
                {
                    "company_code": company_code,
                    "dataset_version": dataset_version,
                    "cutoff_at": state.get("cutoff_at"),
                    "price_count": len(prices),
                    "fact_count": len(facts),
                    "passage_hashes": [p["content_hash"] for p in passages_dicts],
                },
                sort_keys=True,
            )
        )

        return {
            "market_context": market_ctx,
            "financial_context": financial_ctx,
            "document_passages": passages_dicts,
            "news_context": news_ctx,
            "security_assessments": security_assessments,
            "input_snapshot_hash": snapshot_hash,
            "completed_stages": ["LOAD"],
            "warnings": [],
            "errors": [],
            "agent_records": [],
        }

    async def analytics_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        _record_stage(db, run_id, "ANALYTICS")

        prices = state["market_context"].get("_raw_prices", [])
        facts = state["financial_context"].get("_raw_facts", [])

        tech = compute_technical_metrics(prices).model_dump(mode="json")
        fund = compute_fundamental_metrics(facts).model_dump(mode="json")

        return {
            "analytics": {"technical": tech, "fundamentals": fund},
            "completed_stages": [*state.get("completed_stages", []), "ANALYTICS"],
        }

    async def analysts_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        _record_stage(db, run_id, "ANALYSTS")

        company_code = state["company_code"]
        passages = state.get("document_passages", [])
        analytics = state.get("analytics", {})
        warnings = list(state.get("warnings", []))

        compact_passages = [
            {
                "source_id": p["source_id"],
                "passage_id": p["passage_id"],
                "source_type": p["source_type"],
                "source_tier": p["source_tier"],
                "risk_flags": p["risk_flags"],
                "recommended_action": p["recommended_action"],
                "snippet": p["passage_text"][:220],
            }
            for p in passages
        ]

        fund_passages = [
            p
            for p in passages
            if p["source_type"] in {"OFFICIAL_FILING", "EARNINGS_TRANSCRIPT", "FINANCIAL_RESULT"}
        ]
        news_passages = [
            p
            for p in passages
            if p["source_type"]
            in {"MACRO_RELEASE", "ESTABLISHED_NEWS", "PUBLISHER", "SOCIAL_POST", "UNKNOWN"}
        ]

        fund_source_ids = {x["source_id"] for x in fund_passages}
        news_source_ids = {x["source_id"] for x in news_passages}
        fund_ctx = {
            "company_code": company_code,
            "cutoff_at": state.get("cutoff_at"),
            "fundamentals": analytics.get("fundamentals", {}),
            "document_passages": [
                p for p in compact_passages if p["source_id"] in fund_source_ids
            ],
        }
        tech_ctx = {
            "company_code": company_code,
            "cutoff_at": state.get("cutoff_at"),
            "technical": analytics.get("technical", {}),
        }
        news_ctx = {
            "company_code": company_code,
            "cutoff_at": state.get("cutoff_at"),
            "document_passages": [
                p for p in compact_passages if p["source_id"] in news_source_ids
            ],
            "security_assessments": state.get("security_assessments", []),
        }

        (fund_out, fund_rec), (tech_out, tech_rec), (news_out, news_rec) = await asyncio.gather(
            invoke_structured_agent(
                provider=provider,
                agent_name="fundamental",
                context_payload=fund_ctx,
                passages=fund_passages,
                output_schema=AnalystOutput,
            ),
            invoke_structured_agent(
                provider=provider,
                agent_name="technical",
                context_payload=tech_ctx,
                passages=[],
                output_schema=AnalystOutput,
            ),
            invoke_structured_agent(
                provider=provider,
                agent_name="news_macro",
                context_payload=news_ctx,
                passages=news_passages,
                output_schema=AnalystOutput,
            ),
        )

        for name, out, rec in (
            ("fundamental", fund_out, fund_rec),
            ("technical", tech_out, tech_rec),
            ("news_macro", news_out, news_rec),
        ):
            if out is None:
                warnings.append(f"{name} analyst failed: {rec.get('error_message')}")

        return {
            "fundamental_output": fund_out.model_dump(mode="json") if fund_out else None,
            "technical_output": tech_out.model_dump(mode="json") if tech_out else None,
            "news_output": news_out.model_dump(mode="json") if news_out else None,
            "agent_records": [*state.get("agent_records", []), fund_rec, tech_rec, news_rec],
            "warnings": warnings,
            "completed_stages": [*state.get("completed_stages", []), "ANALYSTS"],
        }

    async def evidence_verify_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        _record_stage(db, run_id, "EVIDENCE_VALIDATION", status="VALIDATING")

        dataset_version = state["dataset_version"]
        cutoff_dt = _parse_iso(state.get("cutoff_at"))
        warnings = list(state.get("warnings", []))

        analyst_pairs = [
            ("fundamental", state.get("fundamental_output")),
            ("technical", state.get("technical_output")),
            ("news_macro", state.get("news_output")),
        ]
        succeeded_analysts = sum(1 for _, out in analyst_pairs if out is not None)

        results: list[dict] = []
        counts = {
            "verified": 0,
            "partially_supported": 0,
            "unsupported": 0,
            "contradicted": 0,
            "unverified": 0,
            "not_applicable": 0,
        }
        seen_claim_ids: set[str] = set()

        for agent_name, out in analyst_pairs:
            if not out:
                continue
            for polarity, key in (("POSITIVE", "positive_points"), ("NEGATIVE", "negative_points")):
                for idx, arg in enumerate(out.get(key, []), start=1):
                    raw_cid = (
                        arg["claim_ids"][0]
                        if arg.get("claim_ids")
                        else f"{agent_name.upper()}-{polarity[0]}-{idx:02d}"
                    )
                    cid = (
                        raw_cid
                        if raw_cid not in seen_claim_ids
                        else f"{agent_name}-{raw_cid}-{idx}"
                    )
                    seen_claim_ids.add(cid)

                    refs = [EvidenceReference(**r) for r in arg.get("evidence_refs", [])]
                    claim = Claim(
                        claim_id=cid,
                        text=arg["text"],
                        claim_type=arg.get("claim_type", "FACT"),
                        evidence=refs,
                    )
                    ver = verify_claim_deterministic(
                        db,
                        claim,
                        dataset_version=dataset_version,
                        cutoff_at=cutoff_dt,
                        extra_dataset_versions=state.get("extra_dataset_versions"),
                    )
                    status_key = ver.verification_status.lower()
                    if status_key in counts:
                        counts[status_key] += 1

                    if ver.verification_status in {"UNSUPPORTED", "CONTRADICTED"}:
                        warnings.append(
                            f"Claim {cid} marked {ver.verification_status}: {ver.explanation}"
                        )

                    results.append(
                        {
                            "claim_id": cid,
                            "agent_name": agent_name,
                            "polarity": polarity,
                            "claim_text": claim.text,
                            "claim_type": claim.claim_type,
                            "verification_status": ver.verification_status,
                            "explanation": ver.explanation,
                            "evidence_refs": [r.model_dump() for r in ver.valid_references],
                            "raw_evidence_refs": [r.model_dump() for r in refs],
                            "security_warnings": ver.security_warnings,
                        }
                    )

        price_count = state.get("market_context", {}).get("price_count", 0)
        passage_count = len(state.get("document_passages", []))
        fact_count = state.get("financial_context", {}).get("fact_count", 0)
        has_any_data = (price_count > 0) or (passage_count > 0) or (fact_count > 0)

        factual_claims = [r for r in results if r["claim_type"] == "FACT"]
        all_factual_failed = bool(factual_claims) and all(
            r["verification_status"] in {"UNSUPPORTED", "CONTRADICTED"} for r in factual_claims
        )
        eligible_supporting = sum(
            1
            for r in results
            if r["verification_status"] in {"VERIFIED", "PARTIALLY_SUPPORTED", "NOT_APPLICABLE"}
        )

        critical_valid = (
            succeeded_analysts > 0
            and has_any_data
            and not (all_factual_failed and eligible_supporting == 0)
        )
        if not critical_valid:
            warnings.append(
                "Critical evidence gate failed or insufficient eligible data; "
                "routing to inconclusive report."
            )

        return {
            "evidence_results": results,
            "evidence_summary": counts,
            "critical_evidence_valid": critical_valid,
            "warnings": warnings,
            "completed_stages": [*state.get("completed_stages", []), "EVIDENCE_VALIDATION"],
        }

    def route_after_gate(state: ResearchState) -> str:
        return "red_team" if state.get("critical_evidence_valid") else "limited_report"

    async def limited_report_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        _record_stage(db, run_id, "LIMITED_REPORT")
        rejected_ids = [
            r["claim_id"]
            for r in state.get("evidence_results", [])
            if r["verification_status"] in {"UNSUPPORTED", "CONTRADICTED"}
        ]
        judge = JudgeOutput(
            thesis=(
                f"Inconclusive report for {state['company_code']}: critical evidence gate did not "
                "pass or eligible data at cutoff was insufficient."
            ),
            direction="INCONCLUSIVE",
            accepted_bull_claim_ids=[],
            accepted_bear_claim_ids=[],
            rejected_claim_ids=rejected_ids,
            unresolved_disagreements=[
                "Insufficient verified evidence to support directional thesis."
            ],
            key_risks=["Missing or failed evidence references at research cutoff."],
            invalidation_conditions=["Ingest verified cutoff-eligible filings and price history."],
            research_probability=None,
            limitations=[
                "Workflow routed to partial/inconclusive report per critical evidence gate."
            ],
        )
        return {
            "threat_assessment": RedTeamOutput(
                overall_threat_level="LOW",
                summary="Red-team skipped due to inconclusive evidence gate.",
            ).model_dump(mode="json"),
            "bull_output": None,
            "bear_output": None,
            "judge_output": judge.model_dump(mode="json"),
            "final_status": "COMPLETED_WITH_WARNINGS",
            "completed_stages": [*state.get("completed_stages", []), "LIMITED_REPORT"],
        }

    async def red_team_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        _record_stage(db, run_id, "RED_TEAM")

        passages = state.get("document_passages", [])
        assessments = state.get("security_assessments", [])
        warnings = list(state.get("warnings", []))

        ctx = {
            "company_code": state["company_code"],
            "security_assessments": assessments,
            "candidate_claims": state.get("evidence_results", []),
        }
        red_out, red_rec = await invoke_structured_agent(
            provider=provider,
            agent_name="red_team",
            context_payload=ctx,
            passages=passages,
            output_schema=RedTeamOutput,
        )

        # Authoritatively enforce deterministic security flags even if LLM misses them.
        det_quarantined = {
            a["source_id"] for a in assessments if a["recommended_action"] == "QUARANTINE"
        }
        det_rejected = {
            a["source_id"] for a in assessments if a["recommended_action"] == "REJECT"
        }

        if red_out is None:
            warnings.append(
                f"red_team failed ({red_rec.get('error_message')}); using deterministic policy."
            )
            merged_flags = [
                RedTeamSourceFlag(
                    source_id=a["source_id"],
                    passage_id=a.get("passage_id"),
                    risk_flags=a.get("risk_flags", []),
                    suspicious_instruction_detected=bool(a.get("has_instruction_injection")),
                    corroboration_status=(
                        "PRIMARY_SOURCE" if a["source_tier"] <= 2 else "UNCORROBORATED"
                    ),
                    recommended_action=a["recommended_action"],
                    explanation="Deterministic fallback security assessment.",
                )
                for a in assessments
            ]
            threat_lvl = (
                "HIGH" if det_rejected else ("ELEVATED" if det_quarantined else "LOW")
            )
            red_out = RedTeamOutput(
                overall_threat_level=threat_lvl,
                quarantined_source_ids=sorted(det_quarantined),
                rejected_source_ids=sorted(det_rejected),
                source_flags=merged_flags,
                summary="Deterministic security policy applied after red_team failure.",
            )
        else:
            red_out.quarantined_source_ids = sorted(
                set(red_out.quarantined_source_ids) | det_quarantined
            )
            red_out.rejected_source_ids = sorted(
                set(red_out.rejected_source_ids) | det_rejected
            )
            if det_quarantined and red_out.overall_threat_level == "LOW":
                red_out.overall_threat_level = "ELEVATED"

        if red_out.quarantined_source_ids:
            warnings.append(
                f"Quarantined source(s): {', '.join(red_out.quarantined_source_ids)}"
            )

        return {
            "threat_assessment": red_out.model_dump(mode="json"),
            "agent_records": [*state.get("agent_records", []), red_rec],
            "warnings": warnings,
            "completed_stages": [*state.get("completed_stages", []), "RED_TEAM"],
        }

    async def debate_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        _record_stage(db, run_id, "DEBATE")

        threat = state.get("threat_assessment", {})
        blocked_sources = set(threat.get("quarantined_source_ids", [])) | set(
            threat.get("rejected_source_ids", [])
        )
        warnings = list(state.get("warnings", []))

        eligible_claims = [
            c
            for c in state.get("evidence_results", [])
            if c["verification_status"] in {"VERIFIED", "PARTIALLY_SUPPORTED", "NOT_APPLICABLE"}
            and not any(ref["source_id"] in blocked_sources for ref in c.get("evidence_refs", []))
        ]
        bull_claims = [c for c in eligible_claims if c["polarity"] == "POSITIVE"]
        bear_claims = [c for c in eligible_claims if c["polarity"] == "NEGATIVE"]

        safe_passages = [
            p
            for p in state.get("document_passages", [])
            if p["source_id"] not in blocked_sources
        ]

        bull_ctx = {
            "company_code": state["company_code"],
            "eligible_positive_claims": bull_claims,
            "analytics": state.get("analytics", {}),
        }
        bear_ctx = {
            "company_code": state["company_code"],
            "eligible_negative_claims": bear_claims,
            "analytics": state.get("analytics", {}),
            "quarantined_source_ids": list(blocked_sources),
        }

        (bull_out, bull_rec), (bear_out, bear_rec) = await asyncio.gather(
            invoke_structured_agent(
                provider=provider,
                agent_name="bull",
                context_payload=bull_ctx,
                passages=safe_passages,
                output_schema=DebateOutput,
            ),
            invoke_structured_agent(
                provider=provider,
                agent_name="bear",
                context_payload=bear_ctx,
                passages=safe_passages,
                output_schema=DebateOutput,
            ),
        )

        if bull_out is None:
            warnings.append(f"bull agent failed: {bull_rec.get('error_message')}")
        if bear_out is None:
            warnings.append(f"bear agent failed: {bear_rec.get('error_message')}")

        return {
            "bull_output": bull_out.model_dump(mode="json") if bull_out else None,
            "bear_output": bear_out.model_dump(mode="json") if bear_out else None,
            "agent_records": [*state.get("agent_records", []), bull_rec, bear_rec],
            "warnings": warnings,
            "completed_stages": [*state.get("completed_stages", []), "DEBATE"],
        }

    async def judge_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        _record_stage(db, run_id, "JUDGE")
        warnings = list(state.get("warnings", []))

        evidence_results = state.get("evidence_results", [])
        verified_claims = [
            c for c in evidence_results if c["verification_status"] == "VERIFIED"
        ]
        rejected_claims = [
            c
            for c in evidence_results
            if c["verification_status"] in {"UNSUPPORTED", "CONTRADICTED"}
        ]

        ctx = {
            "company_code": state["company_code"],
            "horizon_days": state.get("horizon_days"),
            "verified_claims": verified_claims,
            "rejected_claims": rejected_claims,
            "bull_output": state.get("bull_output") or {},
            "bear_output": state.get("bear_output") or {},
            "red_team_output": state.get("threat_assessment") or {},
        }

        judge_out, judge_rec = await invoke_structured_agent(
            provider=provider,
            agent_name="judge",
            context_payload=ctx,
            passages=[],
            output_schema=JudgeOutput,
        )

        if judge_out is None:
            warnings.append(f"judge agent failed ({judge_rec.get('error_message')}).")
            judge_out = JudgeOutput(
                thesis=(
                    f"Judge synthesis failed for {state['company_code']}; returning inconclusive "
                    "result without probability commitment."
                ),
                direction="INCONCLUSIVE",
                accepted_bull_claim_ids=[],
                accepted_bear_claim_ids=[],
                rejected_claim_ids=[c["claim_id"] for c in rejected_claims],
                unresolved_disagreements=["Judge agent failed schema or provider execution."],
                key_risks=["Synthesis failure."],
                invalidation_conditions=[],
                research_probability=None,
                limitations=["Judge execution failed; see agent logs."],
            )
        else:
            # Guard: never allow rejected claims in accepted lists.
            rejected_set = {c["claim_id"] for c in rejected_claims}
            judge_out.accepted_bull_claim_ids = [
                cid for cid in judge_out.accepted_bull_claim_ids if cid not in rejected_set
            ]
            judge_out.accepted_bear_claim_ids = [
                cid for cid in judge_out.accepted_bear_claim_ids if cid not in rejected_set
            ]
            judge_out.rejected_claim_ids = sorted(
                set(judge_out.rejected_claim_ids) | rejected_set
            )

        final_status = (
            "COMPLETED_WITH_WARNINGS"
            if (warnings or judge_out.direction == "INCONCLUSIVE")
            else "COMPLETED"
        )
        return {
            "judge_output": judge_out.model_dump(mode="json"),
            "agent_records": [*state.get("agent_records", []), judge_rec],
            "warnings": warnings,
            "final_status": final_status,
            "completed_stages": [*state.get("completed_stages", []), "JUDGE"],
        }

    async def persist_results_node(state: ResearchState) -> dict:
        run_id = state["run_id"]
        run = db.get(ResearchRunModel, run_id)
        if run is None:
            return {}

        for rec in state.get("agent_records", []):
            db.add(
                AgentOutputModel(
                    research_run_id=run_id,
                    agent_name=rec["agent_name"],
                    status=rec["status"],
                    provider=rec["provider"],
                    model=rec["model"],
                    prompt_version=rec["prompt_version"],
                    input_hash=rec["input_hash"],
                    output_json=rec["output"],
                    error_message=rec.get("error_message"),
                    started_at=rec["started_at"],
                    completed_at=rec["completed_at"],
                )
            )

        for claim in state.get("evidence_results", []):
            db.add(
                ResearchClaimModel(
                    research_run_id=run_id,
                    claim_id=claim["claim_id"],
                    agent_name=claim["agent_name"],
                    claim_text=claim["claim_text"],
                    claim_type=claim["claim_type"],
                    verification_status=claim["verification_status"],
                    explanation=claim.get("explanation"),
                    evidence_refs_json=claim.get("evidence_refs", []),
                    security_warnings_json=claim.get("security_warnings", []),
                )
            )

        judge = state.get("judge_output", {})
        bull = state.get("bull_output") or {}
        bear = state.get("bear_output") or {}
        run.input_snapshot_hash = state.get("input_snapshot_hash")
        run.thesis_json = {
            "direction": judge.get("direction", "INCONCLUSIVE"),
            "summary": judge.get("thesis", ""),
            "research_probability": judge.get("research_probability"),
            "horizon_days": state.get("horizon_days"),
            "bull_arguments": bull.get("arguments", []),
            "bear_arguments": bear.get("arguments", []),
            "accepted_bull_claim_ids": judge.get("accepted_bull_claim_ids", []),
            "accepted_bear_claim_ids": judge.get("accepted_bear_claim_ids", []),
            "rejected_claim_ids": judge.get("rejected_claim_ids", []),
            "unresolved_disagreements": judge.get("unresolved_disagreements", []),
            "invalidation_conditions": judge.get("invalidation_conditions", []),
            "key_risks": judge.get("key_risks", []),
            "limitations": judge.get("limitations", []),
        }
        run.evidence_summary_json = state.get(
            "evidence_summary", EvidenceSummaryCounts().model_dump()
        )
        run.threat_assessment_json = state.get("threat_assessment")
        run.warnings_json = state.get("warnings", [])
        run.completed_stages_json = [*state.get("completed_stages", []), "SAVE"]
        run.current_stage = "SAVE"
        run.status = state.get("final_status", "COMPLETED")
        run.completed_at = datetime.now(UTC)

        db.add(
            AuditEventModel(
                research_run_id=run_id,
                event_type="RUN_COMPLETED",
                stage="SAVE",
                payload_json={
                    "status": run.status,
                    "direction": run.thesis_json.get("direction"),
                    "warning_count": len(run.warnings_json),
                },
            )
        )
        db.commit()
        return {"completed_stages": run.completed_stages_json}

    graph = StateGraph(ResearchState)
    graph.add_node("load_context", load_context_node)
    graph.add_node("compute_analytics", analytics_node)
    graph.add_node("run_analysts", analysts_node)
    graph.add_node("verify_evidence", evidence_verify_node)
    graph.add_node("limited_report", limited_report_node)
    graph.add_node("red_team", red_team_node)
    graph.add_node("debate", debate_node)
    graph.add_node("judge", judge_node)
    graph.add_node("persist_results", persist_results_node)

    graph.add_edge(START, "load_context")
    graph.add_edge("load_context", "compute_analytics")
    graph.add_edge("compute_analytics", "run_analysts")
    graph.add_edge("run_analysts", "verify_evidence")
    graph.add_conditional_edges(
        "verify_evidence",
        route_after_gate,
        {"red_team": "red_team", "limited_report": "limited_report"},
    )
    graph.add_edge("limited_report", "persist_results")
    graph.add_edge("red_team", "debate")
    graph.add_edge("debate", "judge")
    graph.add_edge("judge", "persist_results")
    graph.add_edge("persist_results", END)

    return graph.compile()
