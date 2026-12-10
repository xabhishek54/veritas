import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, RefreshCw } from "lucide-react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { constructPortfolio, fetchLatestPortfolio } from "../services/forecastPortfolioApi";
import { ApiClientError } from "../services/apiClient";

export function PortfolioPage() {
  const queryClient = useQueryClient();

  const portfolioQuery = useQuery({
    queryKey: ["latest-portfolio"],
    queryFn: fetchLatestPortfolio,
    retry: false,
  });

  const buildMutation = useMutation({
    mutationFn: constructPortfolio,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["latest-portfolio"] });
    },
  });

  const isNotFound =
    portfolioQuery.isError &&
    portfolioQuery.error instanceof ApiClientError &&
    portfolioQuery.error.status === 404;

  const p = portfolioQuery.data;
  const chartData = p
    ? [
        ...p.positions.map((pos) => ({
          name: pos.company_code,
          weightPct: Number((pos.weight * 100).toFixed(2)),
        })),
        {
          name: "PAPER_CASH",
          weightPct: Number((p.cash_weight * 100).toFixed(2)),
        },
      ]
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-950">Paper Portfolio & Risk Engine</h1>
          <p className="mt-1 text-sm text-slate-600">
            Paper portfolio only — no trades are executed. Weights use inverse-volatility sizing
            under independent position and sector constraints.
          </p>
        </div>

        <button
          type="button"
          onClick={() => buildMutation.mutate()}
          disabled={buildMutation.isPending}
          className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          {buildMutation.isPending ? "Building…" : "Rebuild Paper Portfolio"}
        </button>
      </div>

      {buildMutation.isError && (
        <p className="text-xs text-rose-700" role="alert">
          {(buildMutation.error as Error).message}
        </p>
      )}

      {portfolioQuery.isLoading && (
        <div className="rounded-md border border-slate-200 bg-white p-5 text-sm text-slate-500">
          Loading latest validated paper portfolio…
        </div>
      )}

      {isNotFound && (
        <div className="rounded-md border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-600">
          No paper portfolio snapshot exists yet. Run research on at least one company in{" "}
          <Link to="/research" className="font-medium text-slate-900 underline">
            Company Research
          </Link>{" "}
          or click Rebuild Paper Portfolio.
        </div>
      )}

      {portfolioQuery.isError && !isNotFound && (
        <div
          role="alert"
          className="rounded-md border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
        >
          Failed to load paper portfolio.
        </div>
      )}

      {p && (
        <>
          <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-900">
                  {p.status}
                </span>
                <span className="text-xs text-slate-600">
                  Policy: <code>{p.allocation_policy_version}</code> • Paper Capital:{" "}
                  <strong className="text-slate-900">
                    {p.capital_assumption.toLocaleString()}
                  </strong>
                </span>
              </div>

              <div className="flex flex-wrap gap-2 text-xs">
                <span className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2 py-0.5">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                  Position cap &le; {(p.constraints.max_position_weight * 100).toFixed(0)}%:{" "}
                  {p.constraints.position_cap_respected ? "Pass" : "Fail"}
                </span>
                <span className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2 py-0.5">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                  Sector cap &le; {(p.constraints.max_sector_weight * 100).toFixed(0)}%:{" "}
                  {p.constraints.sector_cap_respected ? "Pass" : "Fail"}
                </span>
                <span className="inline-flex items-center gap-1 rounded border border-slate-200 bg-slate-50 px-2 py-0.5">
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                  Sum = 100%: {p.constraints.weights_sum_to_one ? "Pass" : "Fail"}
                </span>
              </div>
            </div>

            {p.warnings.length > 0 && (
              <ul className="mt-3 space-y-1 text-xs text-amber-900">
                {p.warnings.map((w) => (
                  <li key={w} className="flex items-center gap-1.5">
                    <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            )}

            <div className="mt-4 grid gap-6 lg:grid-cols-12">
              <div
                tabIndex={0}
                role="region"
                aria-labelledby="portfolio-positions-caption"
                className="overflow-x-auto rounded border border-slate-200 lg:col-span-7"
              >
                <table className="w-full border-collapse text-left text-sm">
                  <caption id="portfolio-positions-caption" className="sr-only">
                    Paper portfolio allocations and residual cash
                  </caption>
                  <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                    <tr>
                      <th scope="col" className="px-3 py-2">
                        Asset
                      </th>
                      <th scope="col" className="px-3 py-2">
                        Sector
                      </th>
                      <th scope="col" className="px-3 py-2">
                        Weight
                      </th>
                      <th scope="col" className="px-3 py-2">
                        Paper Amount
                      </th>
                      <th scope="col" className="px-3 py-2">
                        Ann. Vol
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    {p.positions.map((pos) => (
                      <tr key={pos.company_code}>
                        <th scope="row" className="px-3 py-2 font-mono font-semibold text-slate-950">
                          <Link
                            to={`/research?company=${encodeURIComponent(pos.company_code)}`}
                            className="underline underline-offset-2"
                          >
                            {pos.company_code}
                          </Link>
                        </th>
                        <td className="px-3 py-2 text-xs text-slate-700">
                          {pos.sector ?? "Unavailable"}
                        </td>
                        <td className="px-3 py-2 font-mono tabular-nums">
                          {(pos.weight * 100).toFixed(2)}%
                        </td>
                        <td className="px-3 py-2 font-mono tabular-nums">
                          {pos.allocation_amount.toLocaleString()}
                        </td>
                        <td className="px-3 py-2 font-mono text-xs tabular-nums">
                          {pos.annualised_volatility !== null
                            ? `${(pos.annualised_volatility * 100).toFixed(2)}%`
                            : "—"}
                        </td>
                      </tr>
                    ))}
                    <tr className="bg-slate-50 font-medium">
                      <th scope="row" className="px-3 py-2 font-mono text-slate-800">
                        PAPER_CASH
                      </th>
                      <td className="px-3 py-2 text-xs text-slate-600">Residual Cash</td>
                      <td className="px-3 py-2 font-mono tabular-nums">
                        {(p.cash_weight * 100).toFixed(2)}%
                      </td>
                      <td className="px-3 py-2 font-mono tabular-nums">
                        {p.cash_amount.toLocaleString()}
                      </td>
                      <td className="px-3 py-2 text-xs text-slate-500">0.00%</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <div className="h-56 lg:col-span-5">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData} margin={{ top: 8, right: 12, bottom: 8, left: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis unit="%" tick={{ fontSize: 11 }} width={42} />
                    <Tooltip />
                    <Bar dataKey="weightPct" fill="#0f172a" name="Weight (%)" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </section>

          <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-base font-semibold text-slate-950">
              Historical Replay Risk & Stress Analysis
            </h2>

            <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-4">
              <div className="rounded bg-slate-50 p-3">
                <dt className="text-xs text-slate-500">Replay Cumulative Return</dt>
                <dd className="mt-0.5 font-mono font-semibold text-slate-950">
                  {p.risk_metrics.cumulative_return !== null
                    ? `${(p.risk_metrics.cumulative_return * 100).toFixed(2)}%`
                    : "Unavailable"}
                </dd>
              </div>
              <div className="rounded bg-slate-50 p-3">
                <dt className="text-xs text-slate-500">Ann. Volatility</dt>
                <dd className="mt-0.5 font-mono font-semibold text-slate-950">
                  {p.risk_metrics.annualised_volatility !== null
                    ? `${(p.risk_metrics.annualised_volatility * 100).toFixed(2)}%`
                    : "Unavailable"}
                </dd>
              </div>
              <div className="rounded bg-slate-50 p-3">
                <dt className="text-xs text-slate-500">Max Historical Drawdown</dt>
                <dd className="mt-0.5 font-mono font-semibold text-slate-950">
                  {p.risk_metrics.max_drawdown !== null
                    ? `${(p.risk_metrics.max_drawdown * 100).toFixed(2)}%`
                    : "Unavailable"}
                </dd>
              </div>
              <div className="rounded bg-slate-50 p-3">
                <dt className="text-xs text-slate-500">Replay Sharpe Ratio</dt>
                <dd className="mt-0.5 font-mono font-semibold text-slate-950">
                  {p.risk_metrics.sharpe_ratio !== null
                    ? p.risk_metrics.sharpe_ratio.toFixed(2)
                    : "Unavailable"}
                </dd>
              </div>
            </dl>

            <div className="mt-4 space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                Stress Scenarios (Hypothetical — Not Forecasts)
              </h3>
              <div className="grid gap-3 md:grid-cols-2">
                {p.risk_metrics.stress_scenarios.map((sc) => (
                  <div key={sc.scenario_name} className="rounded border border-slate-200 p-3 text-xs">
                    <div className="flex items-center justify-between font-semibold text-slate-900">
                      <span>{sc.scenario_name}</span>
                      <span className="font-mono text-rose-800">
                        {sc.estimated_portfolio_impact_pct.toFixed(2)}%
                      </span>
                    </div>
                    <p className="mt-1 text-slate-600">{sc.notes}</p>
                  </div>
                ))}
              </div>
            </div>

            <ul className="mt-4 list-disc space-y-1 pl-4 text-xs text-slate-500">
              {p.risk_metrics.disclosures.map((d) => (
                <li key={d}>{d}</li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}
