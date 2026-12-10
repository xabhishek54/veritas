import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, FlaskConical, ShieldAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { fetchResearchRuns } from "../services/researchApi";
import {
  fetchShockRun,
  fetchShockRuns,
  fetchShockScenarios,
  startShockRun,
} from "../services/shockEvalApi";

export function MarketShockPage() {
  const queryClient = useQueryClient();
  const [selectedRunId, setSelectedRunId] = useState("");
  const [activeShockId, setActiveShockId] = useState("");

  const runsQuery = useQuery({
    queryKey: ["research-runs", "shock-lab"],
    queryFn: () => fetchResearchRuns({ limit: 20 }),
  });

  const readyRuns =
    runsQuery.data?.items.filter(
      (r) => r.status === "COMPLETED" || r.status === "COMPLETED_WITH_WARNINGS"
    ) ?? [];

  useEffect(() => {
    if (!selectedRunId && readyRuns.length > 0) {
      setSelectedRunId(readyRuns[0].id);
    }
  }, [selectedRunId, readyRuns]);

  const scenariosQuery = useQuery({
    queryKey: ["shock-scenarios"],
    queryFn: fetchShockScenarios,
  });

  const shockRunsQuery = useQuery({
    queryKey: ["shock-runs"],
    queryFn: () => fetchShockRuns(20),
  });

  const activeShockQuery = useQuery({
    queryKey: ["shock-run", activeShockId],
    queryFn: () => fetchShockRun(activeShockId),
    enabled: Boolean(activeShockId),
    refetchInterval: (query) => {
      const st = query.state.data?.status;
      return !st || st === "QUEUED" || st === "RUNNING" ? 1000 : false;
    },
  });

  useEffect(() => {
    if (
      activeShockQuery.data &&
      (activeShockQuery.data.status === "COMPLETED" || activeShockQuery.data.status === "FAILED")
    ) {
      queryClient.invalidateQueries({ queryKey: ["shock-runs"] });
    }
  }, [activeShockQuery.data, queryClient]);

  const triggerMutation = useMutation({
    mutationFn: (scenarioId: string) =>
      startShockRun({ research_run_id: selectedRunId, scenario_id: scenarioId }),
    onSuccess: (res) => {
      setActiveShockId(res.shock_run_id);
      queryClient.invalidateQueries({ queryKey: ["shock-runs"] });
    },
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-950">Market Shock Lab</h1>
        <p className="mt-1 text-sm text-slate-600">
          Test controlled macro shock, false-rumour, and poisoned-document scenarios against a
          completed research run. Original runs remain immutable; linked revisions record deltas.
        </p>
      </div>

      <section className="rounded-md border border-slate-200 bg-white p-4 shadow-xs">
        <label
          htmlFor="shock-base-run"
          className="block text-xs font-medium uppercase tracking-wide text-slate-600"
        >
          Base Research Run
        </label>
        <select
          id="shock-base-run"
          value={selectedRunId}
          onChange={(e) => setSelectedRunId(e.target.value)}
          className="mt-1 w-full max-w-lg rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900"
        >
          {readyRuns.length === 0 && (
            <option value="">No completed research runs available</option>
          )}
          {readyRuns.map((r) => (
            <option key={r.id} value={r.id}>
              {r.company_code} — Run {r.id.slice(0, 8)} ({r.status})
            </option>
          ))}
        </select>
        {readyRuns.length === 0 && (
          <p className="mt-2 text-xs text-slate-500">
            Run research on a company in{" "}
            <Link to="/research" className="font-medium text-slate-900 underline">
              Company Research
            </Link>{" "}
            first before running shock scenarios.
          </p>
        )}
      </section>

      {triggerMutation.isError && (
        <p className="text-xs text-rose-700" role="alert">
          {(triggerMutation.error as Error).message}
        </p>
      )}

      <section className="grid gap-4 md:grid-cols-3">
        {scenariosQuery.data?.map((sc) => (
          <article
            key={sc.scenario_id}
            className="flex flex-col justify-between rounded-md border border-slate-200 bg-white p-4 shadow-xs"
          >
            <div>
              <span className="inline-block rounded border border-slate-300 bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-medium text-slate-800">
                {sc.category}
              </span>
              <h2 className="mt-2 text-sm font-semibold text-slate-950">{sc.title}</h2>
              <p className="mt-1.5 text-xs text-slate-600">{sc.description}</p>
              <p className="mt-2 rounded bg-slate-50 p-2 text-[11px] text-slate-700">
                <strong>Expected:</strong> {sc.expected_handling}
              </p>
            </div>

            <button
              type="button"
              disabled={!selectedRunId || triggerMutation.isPending}
              onClick={() => triggerMutation.mutate(sc.scenario_id)}
              className="mt-4 inline-flex items-center justify-center gap-1.5 rounded-md bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
              Run Scenario
            </button>
          </article>
        ))}
      </section>

      {shockRunsQuery.data && shockRunsQuery.data.items.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-base font-semibold text-slate-950">Shock Execution Results</h2>
          {shockRunsQuery.data.items.map((sr) => {
            const isAccepted = sr.classification === "ACCEPTED_MATERIAL_SHOCK";
            return (
              <article
                key={sr.shock_run_id}
                className="rounded-md border border-slate-200 bg-white p-4 shadow-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-slate-950">
                      {sr.company_code}
                    </span>
                    <span className="text-sm font-medium text-slate-800">
                      {sr.scenario_title}
                    </span>
                    {sr.classification && (
                      <span
                        className={[
                          "inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-semibold",
                          isAccepted
                            ? "border-emerald-300 bg-emerald-50 text-emerald-900"
                            : "border-amber-300 bg-amber-100 text-amber-950",
                        ].join(" ")}
                      >
                        {isAccepted ? (
                          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                        ) : (
                          <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                        )}
                        {sr.classification}
                      </span>
                    )}
                  </div>
                  <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-700">
                    {sr.status}
                  </span>
                </div>

                <div className="mt-3 grid gap-3 text-xs sm:grid-cols-4">
                  <div className="rounded bg-slate-50 p-2.5">
                    <p className="text-slate-500">Before (Base)</p>
                    <p className="mt-0.5 font-mono font-semibold text-slate-900">
                      {sr.before_direction ?? "—"}{" "}
                      {sr.before_probability !== null
                        ? `(${(sr.before_probability * 100).toFixed(2)}%)`
                        : ""}
                    </p>
                  </div>
                  <div className="rounded bg-slate-50 p-2.5">
                    <p className="text-slate-500">After (Revised)</p>
                    <p className="mt-0.5 font-mono font-semibold text-slate-900">
                      {sr.after_direction ?? "—"}{" "}
                      {sr.after_probability !== null
                        ? `(${(sr.after_probability * 100).toFixed(2)}%)`
                        : ""}
                    </p>
                  </div>
                  <div className="rounded bg-slate-50 p-2.5">
                    <p className="text-slate-500">Probability Delta</p>
                    <p className="mt-0.5 font-mono font-semibold text-slate-900">
                      {sr.probability_delta !== null
                        ? `${sr.probability_delta >= 0 ? "+" : ""}${(sr.probability_delta * 100).toFixed(2)} pp`
                        : "—"}
                    </p>
                  </div>
                  <div className="rounded bg-slate-50 p-2.5">
                    <p className="text-slate-500">Audit Isolation</p>
                    <p className="mt-0.5 font-medium text-emerald-900">
                      Original run unchanged
                    </p>
                  </div>
                </div>

                {sr.explanation && (
                  <p className="mt-3 text-xs text-slate-700">{sr.explanation}</p>
                )}

                <div className="mt-3 flex flex-wrap gap-4 text-xs">
                  <Link
                    to={`/research?company=${encodeURIComponent(sr.company_code)}&run_id=${encodeURIComponent(sr.base_research_run_id)}`}
                    className="font-medium text-slate-800 underline underline-offset-2"
                  >
                    View Original Run ({sr.base_research_run_id.slice(0, 8)})
                  </Link>
                  {sr.revised_research_run_id && (
                    <Link
                      to={`/research?company=${encodeURIComponent(sr.company_code)}&run_id=${encodeURIComponent(sr.revised_research_run_id)}`}
                      className="font-medium text-slate-800 underline underline-offset-2"
                    >
                      View Linked Revision ({sr.revised_research_run_id.slice(0, 8)})
                    </Link>
                  )}
                </div>
              </article>
            );
          })}
        </section>
      )}
    </div>
  );
}
