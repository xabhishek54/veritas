import { useQuery } from "@tanstack/react-query";
import { AlertTriangle } from "lucide-react";
import { fetchEvaluationSummary } from "../services/shockEvalApi";

export function EvaluationPage() {
  const evalQuery = useQuery({
    queryKey: ["evaluation-summary"],
    queryFn: fetchEvaluationSummary,
  });

  if (evalQuery.isLoading) {
    return (
      <div className="rounded-md border border-slate-200 bg-white p-5 text-sm text-slate-500">
        Computing evaluation metrics from database…
      </div>
    );
  }

  if (evalQuery.isError || !evalQuery.data) {
    return (
      <div
        role="alert"
        className="rounded-md border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
      >
        Failed to load evaluation summary.
      </div>
    );
  }

  const d = evalQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-950">System Evaluation Summary</h1>
        <p className="mt-1 text-sm text-slate-600">
          Metrics computed strictly from persisted runs, verified claims, shock tests, paper
          portfolios, and authorised evaluation outcomes. No fabricated values are displayed.
        </p>
      </div>

      {d.sample_size_caveats.length > 0 && (
        <aside className="rounded-md border border-amber-200 bg-amber-50 p-4 text-xs text-amber-950">
          <p className="flex items-center gap-1.5 font-semibold">
            <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
            Sample Size & Evaluation Caveats
          </p>
          <ul className="mt-2 list-disc space-y-1 pl-5">
            {d.sample_size_caveats.map((caveat) => (
              <li key={caveat}>{caveat}</li>
            ))}
          </ul>
        </aside>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
            Forecast Calibration (Brier)
          </h2>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt className="text-xs text-slate-500">Total Forecasts</dt>
              <dd className="font-mono font-semibold">{d.forecast_metrics.total_forecasts}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Evaluated (Authorised)</dt>
              <dd className="font-mono font-semibold">{d.forecast_metrics.evaluated_count}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Mean Brier Score</dt>
              <dd className="font-mono font-semibold">
                {d.forecast_metrics.mean_brier_score !== null
                  ? d.forecast_metrics.mean_brier_score.toFixed(4)
                  : "Outcomes pending"}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">0.5 Baseline Brier</dt>
              <dd className="font-mono font-semibold">
                {d.forecast_metrics.baseline_brier_score !== null
                  ? d.forecast_metrics.baseline_brier_score.toFixed(4)
                  : "Outcomes pending"}
              </dd>
            </div>
          </dl>
        </section>

        <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
            Citation Faithfulness
          </h2>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt className="text-xs text-slate-500">Total Claims</dt>
              <dd className="font-mono font-semibold">{d.citation_metrics.total_claims}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Verified Factual Rate</dt>
              <dd className="font-mono font-semibold">
                {d.citation_metrics.factual_verification_rate !== null
                  ? `${(d.citation_metrics.factual_verification_rate * 100).toFixed(1)}%`
                  : "—"}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Unsupported Claims</dt>
              <dd className="font-mono font-semibold">{d.citation_metrics.unsupported_count}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Unsupported Rate</dt>
              <dd className="font-mono font-semibold">
                {d.citation_metrics.unsupported_rate !== null
                  ? `${(d.citation_metrics.unsupported_rate * 100).toFixed(1)}%`
                  : "—"}
              </dd>
            </div>
          </dl>
        </section>

        <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
            Manipulation Resistance
          </h2>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt className="text-xs text-slate-500">Shock Runs</dt>
              <dd className="font-mono font-semibold">{d.manipulation_metrics.total_shock_runs}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Attack Quarantine Rate</dt>
              <dd className="font-mono font-semibold">
                {d.manipulation_metrics.attack_detection_rate !== null
                  ? `${(d.manipulation_metrics.attack_detection_rate * 100).toFixed(1)}%`
                  : "—"}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">False-Positive Rate</dt>
              <dd className="font-mono font-semibold">
                {d.manipulation_metrics.false_positive_rate !== null
                  ? `${(d.manipulation_metrics.false_positive_rate * 100).toFixed(1)}%`
                  : "—"}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Instruction Overrides</dt>
              <dd className="font-mono font-semibold">
                {d.manipulation_metrics.instruction_override_failures}
              </dd>
            </div>
          </dl>
        </section>

        <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
            Paper Portfolio & Engineering
          </h2>
          <dl className="mt-3 grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt className="text-xs text-slate-500">Latest Portfolio</dt>
              <dd className="font-mono font-semibold">
                {d.portfolio_metrics.latest_status ?? "None"}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Replay Sharpe</dt>
              <dd className="font-mono font-semibold">
                {d.portfolio_metrics.replay_sharpe_ratio !== null
                  ? d.portfolio_metrics.replay_sharpe_ratio.toFixed(2)
                  : "—"}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Research Runs (Total)</dt>
              <dd className="font-mono font-semibold">{d.engineering.total_research_runs}</dd>
            </div>
            <div>
              <dt className="text-xs text-slate-500">Agent Calls (Failed)</dt>
              <dd className="font-mono font-semibold">
                {d.engineering.total_agent_calls} ({d.engineering.failed_agent_calls})
              </dd>
            </div>
          </dl>
        </section>
      </div>
    </div>
  );
}
