import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Play, ShieldAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  fetchCompanies,
  fetchCompanyAnalytics,
  fetchCompanyDetail,
  fetchCompanyPrices,
} from "../services/companiesApi";
import {
  fetchResearchAgents,
  fetchResearchEvidence,
  fetchResearchReport,
  fetchResearchRuns,
  fetchResearchStatus,
  startResearchRun,
} from "../services/researchApi";

const ACTIVE_RUN_STATUSES = new Set(["QUEUED", "RUNNING", "VALIDATING"]);
const READY_RUN_STATUSES = new Set(["COMPLETED", "COMPLETED_WITH_WARNINGS"]);

function VerificationBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    VERIFIED: "border-emerald-300 bg-emerald-50 text-emerald-900",
    PARTIALLY_SUPPORTED: "border-amber-300 bg-amber-50 text-amber-900",
    UNSUPPORTED: "border-rose-300 bg-rose-50 text-rose-900",
    CONTRADICTED: "border-rose-400 bg-rose-100 text-rose-950",
    UNVERIFIED: "border-slate-300 bg-slate-100 text-slate-800",
    NOT_APPLICABLE: "border-sky-200 bg-sky-50 text-sky-900",
  };
  return (
    <span
      className={`rounded border px-1.5 py-0.5 text-[11px] font-semibold ${styles[status] ?? styles.UNVERIFIED}`}
    >
      {status}
    </span>
  );
}

export function CompanyResearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [searchInput, setSearchInput] = useState("");
  const [selectedAgentTab, setSelectedAgentTab] = useState("fundamental");
  const queryClient = useQueryClient();

  const selectedCode = searchParams.get("company") ?? "";
  const selectedRunId = searchParams.get("run_id") ?? "";

  const companiesQuery = useQuery({
    queryKey: ["companies", searchInput],
    queryFn: () => fetchCompanies({ search: searchInput || undefined, limit: 100 }),
  });

  useEffect(() => {
    if (!selectedCode && companiesQuery.data?.items.length) {
      setSearchParams({ company: companiesQuery.data.items[0].company_code }, { replace: true });
    }
  }, [selectedCode, companiesQuery.data, setSearchParams]);

  const detailQuery = useQuery({
    queryKey: ["company-detail", selectedCode],
    queryFn: () => fetchCompanyDetail(selectedCode),
    enabled: Boolean(selectedCode),
  });

  const pricesQuery = useQuery({
    queryKey: ["company-prices", selectedCode],
    queryFn: () => fetchCompanyPrices(selectedCode),
    enabled: Boolean(selectedCode),
  });

  const analyticsQuery = useQuery({
    queryKey: ["company-analytics", selectedCode],
    queryFn: () => fetchCompanyAnalytics(selectedCode),
    enabled: Boolean(selectedCode),
  });

  const companyRunsQuery = useQuery({
    queryKey: ["research-runs", selectedCode],
    queryFn: () => fetchResearchRuns({ company_code: selectedCode, limit: 10 }),
    enabled: Boolean(selectedCode),
  });

  useEffect(() => {
    if (!selectedRunId && companyRunsQuery.data?.items.length && selectedCode) {
      setSearchParams(
        { company: selectedCode, run_id: companyRunsQuery.data.items[0].id },
        { replace: true }
      );
    }
  }, [selectedRunId, companyRunsQuery.data, selectedCode, setSearchParams]);

  const startRunMutation = useMutation({
    mutationFn: () => startResearchRun({ company_code: selectedCode }),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["research-runs", selectedCode] });
      setSearchParams({ company: selectedCode, run_id: res.research_run_id });
    },
  });

  const statusQuery = useQuery({
    queryKey: ["research-status", selectedRunId],
    queryFn: () => fetchResearchStatus(selectedRunId),
    enabled: Boolean(selectedRunId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (!status || ACTIVE_RUN_STATUSES.has(status)) {
        return 1500;
      }
      return false;
    },
  });

  const runIsReady = Boolean(statusQuery.data && READY_RUN_STATUSES.has(statusQuery.data.status));

  const reportQuery = useQuery({
    queryKey: ["research-report", selectedRunId],
    queryFn: () => fetchResearchReport(selectedRunId),
    enabled: Boolean(selectedRunId) && runIsReady,
  });

  const evidenceQuery = useQuery({
    queryKey: ["research-evidence", selectedRunId],
    queryFn: () => fetchResearchEvidence(selectedRunId, { limit: 100 }),
    enabled: Boolean(selectedRunId) && runIsReady,
  });

  const agentsQuery = useQuery({
    queryKey: ["research-agents", selectedRunId],
    queryFn: () => fetchResearchAgents(selectedRunId),
    enabled: Boolean(selectedRunId) && runIsReady,
  });

  const chartData =
    pricesQuery.data?.points.map((pt) => ({
      date: pt.observed_at.slice(0, 10),
      close: pt.close,
      volume: pt.volume,
    })) ?? [];

  const activeAgent = agentsQuery.data?.items.find((a) => a.agent_name === selectedAgentTab) ??
    agentsQuery.data?.items[0];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-950">Company Research</h1>
        <p className="mt-1 text-sm text-slate-600">
          Select an anonymised company to inspect cutoff-eligible data, launch a multi-agent
          research run, and audit every claim to its stored passage.
        </p>
      </div>

      <section className="rounded-md border border-slate-200 bg-white p-4 shadow-xs">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label
              htmlFor="company-search"
              className="block text-xs font-medium uppercase tracking-wide text-slate-600"
            >
              Filter company code
            </label>
            <input
              id="company-search"
              type="search"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="e.g. SYNTH_A01"
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus:border-slate-900 focus:outline-none"
            />
          </div>

          <div>
            <label
              htmlFor="company-select"
              className="block text-xs font-medium uppercase tracking-wide text-slate-600"
            >
              Active company
            </label>
            <select
              id="company-select"
              value={selectedCode}
              onChange={(e) => setSearchParams({ company: e.target.value })}
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-slate-900 focus:outline-none"
            >
              {!companiesQuery.data?.items.length && <option value="">No companies available</option>}
              {companiesQuery.data?.items.map((c) => (
                <option key={c.company_code} value={c.company_code}>
                  {c.company_code} {c.sector ? `(${c.sector})` : ""}
                </option>
              ))}
            </select>
          </div>
        </div>
      </section>

      {detailQuery.isLoading && selectedCode && (
        <div className="rounded-md border border-slate-200 bg-white p-5 text-sm text-slate-500">
          Loading company coverage…
        </div>
      )}

      {detailQuery.data && (
        <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="font-mono text-lg font-semibold text-slate-950">
                  {detailQuery.data.company_code}
                </h2>
                {detailQuery.data.is_synthetic && (
                  <span className="rounded border border-amber-300 bg-amber-100 px-1.5 py-0.5 text-xs font-semibold text-amber-900">
                    SYNTHETIC FIXTURE
                  </span>
                )}
              </div>
              <p className="mt-0.5 text-sm text-slate-600">
                Sector: {detailQuery.data.sector ?? "Unavailable"} • Dataset:{" "}
                <code className="text-xs">{detailQuery.data.dataset_version}</code>
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {companyRunsQuery.data && companyRunsQuery.data.items.length > 0 && (
                <select
                  aria-label="Select existing research run"
                  value={selectedRunId}
                  onChange={(e) =>
                    setSearchParams({ company: selectedCode, run_id: e.target.value })
                  }
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-800"
                >
                  {companyRunsQuery.data.items.map((r) => (
                    <option key={r.id} value={r.id}>
                      Run {r.id.slice(0, 8)} — {r.status}
                    </option>
                  ))}
                </select>
              )}

              <button
                type="button"
                disabled={!selectedCode || startRunMutation.isPending}
                onClick={() => startRunMutation.mutate()}
                className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5" aria-hidden="true" />
                {startRunMutation.isPending ? "Queuing…" : "Start Research Run"}
              </button>
            </div>
          </div>

          {startRunMutation.isError && (
            <p className="mt-3 text-xs text-rose-700" role="alert">
              {(startRunMutation.error as Error).message}
            </p>
          )}

          <dl className="mt-4 grid gap-3 border-t border-slate-100 pt-4 text-sm sm:grid-cols-4">
            <div className="rounded bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Eligible Price Rows</dt>
              <dd className="mt-0.5 font-semibold tabular-nums text-slate-950">
                {detailQuery.data.coverage.price_observations}
              </dd>
            </div>
            <div className="rounded bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Excluded Post-Cutoff</dt>
              <dd className="mt-0.5 font-semibold tabular-nums text-slate-950">
                {detailQuery.data.coverage.excluded_post_cutoff_prices}
              </dd>
            </div>
            <div className="rounded bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Earliest Observation (UTC)</dt>
              <dd className="mt-0.5 font-mono text-xs text-slate-900">
                {detailQuery.data.coverage.earliest_price_at?.slice(0, 10) ?? "—"}
              </dd>
            </div>
            <div className="rounded bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Latest Observation (UTC)</dt>
              <dd className="mt-0.5 font-mono text-xs text-slate-900">
                {detailQuery.data.coverage.latest_price_at?.slice(0, 10) ?? "—"}
              </dd>
            </div>
          </dl>

          <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
            <div className="rounded bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Eligible Documents</dt>
              <dd className="mt-0.5 font-semibold tabular-nums text-slate-950">
                {detailQuery.data.coverage.documents_count}
              </dd>
            </div>
            <div className="rounded bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Eligible Financial Facts</dt>
              <dd className="mt-0.5 font-semibold tabular-nums text-slate-950">
                {detailQuery.data.coverage.financial_facts_count}
              </dd>
            </div>
            <div className="rounded bg-slate-50 p-3">
              <dt className="text-xs text-slate-500">Eligible News / Social</dt>
              <dd className="mt-0.5 font-semibold tabular-nums text-slate-950">
                {detailQuery.data.coverage.news_items_count}
              </dd>
            </div>
          </dl>
        </section>
      )}

      {statusQuery.data && (
        <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-base font-semibold text-slate-950">Research Run Status</h2>
              <span className="rounded border border-slate-300 bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold text-slate-900">
                {statusQuery.data.status}
              </span>
              {statusQuery.data.is_mock_mode && (
                <span className="rounded border border-amber-300 bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-900">
                  MOCK PROVIDER
                </span>
              )}
            </div>
            <code className="text-xs text-slate-500">{statusQuery.data.id}</code>
          </div>

          <div className="mt-3 flex flex-wrap gap-1.5 text-xs">
            {statusQuery.data.completed_stages.map((stage) => (
              <span
                key={stage}
                className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2 py-0.5 text-slate-700"
              >
                <CheckCircle2 className="h-3 w-3 text-emerald-700" aria-hidden="true" />
                {stage}
              </span>
            ))}
          </div>

          {statusQuery.data.warnings.length > 0 && (
            <ul className="mt-3 space-y-1 text-xs text-amber-900">
              {statusQuery.data.warnings.map((w) => (
                <li key={w} className="flex items-center gap-1.5">
                  <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
                  <span>{w}</span>
                </li>
              ))}
            </ul>
          )}

          {statusQuery.data.error && (
            <p className="mt-3 text-xs text-rose-700" role="alert">
              Run failed: {statusQuery.data.error}
            </p>
          )}
        </section>
      )}

      {reportQuery.data && (
        <>
          <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="max-w-3xl space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-base font-semibold text-slate-950">
                    Judge Synthesis & Thesis
                  </h2>
                  <span className="rounded border border-slate-300 bg-slate-100 px-2 py-0.5 text-xs font-semibold text-slate-900">
                    {reportQuery.data.thesis.direction}
                  </span>
                </div>
                <p className="text-sm text-slate-800">{reportQuery.data.thesis.summary}</p>
              </div>

              <div className="rounded-md border border-slate-200 bg-slate-50 p-3 text-right">
                <p className="text-[11px] font-medium uppercase tracking-wide text-slate-500">
                  Research Probability
                </p>
                <p className="mt-0.5 font-mono text-2xl font-bold text-slate-950">
                  {reportQuery.data.thesis.research_probability !== null
                    ? `${(reportQuery.data.thesis.research_probability * 100).toFixed(1)}%`
                    : "Inconclusive"}
                </p>
                <p className="text-[11px] text-slate-500">
                  Not a guaranteed return
                  {reportQuery.data.thesis.horizon_days
                    ? ` • ${reportQuery.data.thesis.horizon_days}d horizon`
                    : ""}
                </p>
                {reportQuery.data.forecast && (
                  <p className="mt-1 font-mono text-[10px] text-slate-600">
                    Committed: {reportQuery.data.forecast.forecast_id.slice(0, 8)} •{" "}
                    {reportQuery.data.forecast.calibration_status}
                  </p>
                )}
              </div>
            </div>

            {reportQuery.data.threat_assessment &&
              reportQuery.data.threat_assessment.quarantined_source_ids.length > 0 && (
                <div className="mt-4 flex items-start gap-2 rounded border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                  <div>
                    <p className="font-semibold">
                      Red-Team Threat Level: {reportQuery.data.threat_assessment.overall_threat_level}
                    </p>
                    <p>
                      Quarantined sources excluded from thesis:{" "}
                      <code className="font-mono">
                        {reportQuery.data.threat_assessment.quarantined_source_ids.join(", ")}
                      </code>
                    </p>
                  </div>
                </div>
              )}

            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <div className="rounded border border-slate-200 p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-emerald-900">
                  Bull Perspective ({reportQuery.data.thesis.bull_arguments.length})
                </h3>
                <ul className="mt-2 space-y-2 text-sm text-slate-800">
                  {reportQuery.data.thesis.bull_arguments.length === 0 ? (
                    <li className="text-xs text-slate-500">No verified bullish arguments.</li>
                  ) : (
                    reportQuery.data.thesis.bull_arguments.map((arg, idx) => (
                      <li key={idx} className="rounded bg-slate-50 p-2 text-xs">
                        {arg.text}
                      </li>
                    ))
                  )}
                </ul>
              </div>

              <div className="rounded border border-slate-200 p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-rose-900">
                  Bear Perspective ({reportQuery.data.thesis.bear_arguments.length})
                </h3>
                <ul className="mt-2 space-y-2 text-sm text-slate-800">
                  {reportQuery.data.thesis.bear_arguments.length === 0 ? (
                    <li className="text-xs text-slate-500">No verified bearish arguments.</li>
                  ) : (
                    reportQuery.data.thesis.bear_arguments.map((arg, idx) => (
                      <li key={idx} className="rounded bg-slate-50 p-2 text-xs">
                        {arg.text}
                      </li>
                    ))
                  )}
                </ul>
              </div>
            </div>

            <div className="mt-4 grid gap-4 text-xs md:grid-cols-3">
              <div className="rounded bg-slate-50 p-3">
                <p className="font-semibold text-slate-800">Unresolved Disagreements</p>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-600">
                  {reportQuery.data.thesis.unresolved_disagreements.map((d) => (
                    <li key={d}>{d}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded bg-slate-50 p-3">
                <p className="font-semibold text-slate-800">Invalidation Conditions</p>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-600">
                  {reportQuery.data.thesis.invalidation_conditions.map((c) => (
                    <li key={c}>{c}</li>
                  ))}
                </ul>
              </div>
              <div className="rounded bg-slate-50 p-3">
                <p className="font-semibold text-slate-800">Limitations & Risks</p>
                <ul className="mt-1 list-disc space-y-1 pl-4 text-slate-600">
                  {[...reportQuery.data.risks, ...reportQuery.data.limitations].map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </section>

          {evidenceQuery.data && (
            <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-slate-950">
                  Claim-Level Evidence Verification
                </h2>
                <div className="flex flex-wrap gap-2 text-xs text-slate-700">
                  <span>Verified: {reportQuery.data.evidence_summary.verified}</span>
                  <span>Partial: {reportQuery.data.evidence_summary.partially_supported}</span>
                  <span>Unsupported: {reportQuery.data.evidence_summary.unsupported}</span>
                  <span>Inference/N/A: {reportQuery.data.evidence_summary.not_applicable}</span>
                </div>
              </div>

              <div className="mt-4 space-y-2">
                {evidenceQuery.data.items.map((claim) => (
                  <div
                    key={claim.claim_id}
                    className="rounded border border-slate-200 bg-slate-50 p-3 text-sm"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2 text-xs">
                        <code className="font-semibold text-slate-900">{claim.claim_id}</code>
                        <span className="rounded bg-white px-1.5 py-0.5 text-slate-600">
                          {claim.agent_name} • {claim.claim_type}
                        </span>
                      </div>
                      <VerificationBadge status={claim.verification_status} />
                    </div>
                    <p className="mt-1.5 text-sm text-slate-900">{claim.claim_text}</p>
                    {claim.explanation && (
                      <p className="mt-1 text-xs text-slate-600">{claim.explanation}</p>
                    )}
                    {claim.sources.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-2 text-xs">
                        {claim.sources.map((src) => (
                          <Link
                            key={`${claim.claim_id}-${src.passage_id}`}
                            to={`/evidence?source_id=${encodeURIComponent(src.source_id)}&passage_id=${encodeURIComponent(src.passage_id)}`}
                            className="font-mono text-slate-800 underline underline-offset-2 hover:text-slate-600"
                          >
                            {src.passage_id}
                          </Link>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}

          {agentsQuery.data && agentsQuery.data.items.length > 0 && (
            <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="text-base font-semibold text-slate-950">Agent Perspectives & Audit</h2>
              <div className="mt-3 flex flex-wrap gap-1.5 border-b border-slate-200 pb-3">
                {agentsQuery.data.items.map((agent) => (
                  <button
                    key={agent.agent_name}
                    type="button"
                    onClick={() => setSelectedAgentTab(agent.agent_name)}
                    className={[
                      "rounded px-3 py-1.5 text-xs font-medium",
                      activeAgent?.agent_name === agent.agent_name
                        ? "bg-slate-900 text-white"
                        : "bg-slate-100 text-slate-700 hover:bg-slate-200",
                    ].join(" ")}
                  >
                    {agent.agent_name} ({agent.status})
                  </button>
                ))}
              </div>
              {activeAgent && (
                <div className="mt-3 space-y-2 text-xs">
                  <p className="text-slate-600">
                    Provider: <code>{activeAgent.provider}</code> • Model:{" "}
                    <code>{activeAgent.model}</code> • Prompt:{" "}
                    <code>{activeAgent.prompt_version}</code>
                  </p>
                  {activeAgent.error_message && (
                    <p className="text-rose-700">Error: {activeAgent.error_message}</p>
                  )}
                  <pre className="max-h-72 overflow-auto rounded bg-slate-50 p-3 font-mono text-[11px] text-slate-800">
                    {JSON.stringify(activeAgent.output, null, 2)}
                  </pre>
                </div>
              )}
            </section>
          )}
        </>
      )}

      {analyticsQuery.data && (
        <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-base font-semibold text-slate-950">
              Deterministic Analytics (No LLM)
            </h2>
            <p className="text-xs text-slate-500">
              Versions: {analyticsQuery.data.technical.analytics_version} /{" "}
              {analyticsQuery.data.fundamentals.analytics_version}
            </p>
          </div>

          <div className="mt-4 grid gap-4 md:grid-cols-2">
            <div className="rounded border border-slate-200 p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                Technical Indicators ({analyticsQuery.data.technical.observation_count} obs)
              </h3>
              <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
                <div>
                  <dt className="text-xs text-slate-500">Latest Close</dt>
                  <dd className="font-mono font-medium">
                    {analyticsQuery.data.technical.latest_close ?? "Unavailable"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500">20d Return</dt>
                  <dd className="font-mono font-medium">
                    {analyticsQuery.data.technical.return_20d !== null
                      ? `${(analyticsQuery.data.technical.return_20d * 100).toFixed(2)}%`
                      : "Unavailable"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500">SMA-20</dt>
                  <dd className="font-mono font-medium">
                    {analyticsQuery.data.technical.sma_20 ?? "Unavailable"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500">RSI-14</dt>
                  <dd className="font-mono font-medium">
                    {analyticsQuery.data.technical.rsi_14 ?? "Unavailable"}
                  </dd>
                </div>
                <div>
                  <dt className="text-xs text-slate-500">20d Ann. Volatility</dt>
                  <dd className="font-mono font-medium">
                    {analyticsQuery.data.technical.annualised_volatility_20d !== null
                      ? `${(analyticsQuery.data.technical.annualised_volatility_20d * 100).toFixed(2)}%`
                      : "Unavailable"}
                  </dd>
                </div>
              </dl>
            </div>

            <div className="rounded border border-slate-200 p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                Fundamental Facts & Derived Ratios
              </h3>
              {analyticsQuery.data.fundamentals.metrics.length === 0 ? (
                <p className="mt-3 text-xs text-slate-500">
                  No cutoff-eligible financial facts available.
                </p>
              ) : (
                <ul className="mt-3 space-y-2 text-sm">
                  {analyticsQuery.data.fundamentals.metrics.map((m) => (
                    <li key={m.metric_name} className="flex items-center justify-between gap-2">
                      <span className="font-medium text-slate-800">{m.metric_name}</span>
                      <span className="font-mono text-xs text-slate-900">
                        {m.latest_value} {m.unit ?? ""}{" "}
                        {m.passage_id && (
                          <Link
                            to={`/evidence?source_id=${encodeURIComponent(m.document_id)}&passage_id=${encodeURIComponent(m.passage_id)}`}
                            className="ml-1 text-slate-700 underline underline-offset-2"
                          >
                            [source]
                          </Link>
                        )}
                      </span>
                    </li>
                  ))}
                  {analyticsQuery.data.fundamentals.ratios.map((r) => (
                    <li
                      key={r.ratio_name}
                      className="flex items-center justify-between gap-2 border-t border-slate-100 pt-1.5 text-xs text-slate-700"
                    >
                      <span>{r.ratio_name}</span>
                      <span className="font-mono">{(r.value * 100).toFixed(2)}%</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </section>
      )}

      {pricesQuery.data && (
        <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-3 flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-base font-semibold text-slate-950">
              Historical Close Price Series (Cutoff-Enforced)
            </h2>
            <p className="text-xs text-slate-500">
              Source: {pricesQuery.data.dataset_version} • Units: Anonymised price units •
              Interval: {pricesQuery.data.interval}
            </p>
          </div>

          {chartData.length === 0 ? (
            <p className="text-sm text-slate-500">No eligible price points before cutoff.</p>
          ) : (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} minTickGap={24} />
                  <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11 }} width={52} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="close"
                    stroke="#0f172a"
                    strokeWidth={2}
                    dot={false}
                    name="Close"
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
