import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Lock } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { fetchForecasts } from "../services/forecastPortfolioApi";

export function ForecastsPage() {
  const [companyFilter, setCompanyFilter] = useState("");

  const forecastsQuery = useQuery({
    queryKey: ["forecasts", companyFilter],
    queryFn: () =>
      fetchForecasts({
        company_code: companyFilter.trim() || undefined,
        limit: 100,
      }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-950">
          Immutable Forecast Commitments
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Committed binary outperform probabilities, horizons, benchmark conventions, and
          walk-forward calibration disclosures. Outperform probabilities are not expected returns.
        </p>
      </div>

      <section className="rounded-md border border-slate-200 bg-white p-4 shadow-xs">
        <div className="max-w-xs">
          <label
            htmlFor="fc-company-filter"
            className="block text-xs font-medium uppercase tracking-wide text-slate-600"
          >
            Filter by company code
          </label>
          <input
            id="fc-company-filter"
            type="search"
            value={companyFilter}
            onChange={(e) => setCompanyFilter(e.target.value)}
            placeholder="e.g. COMPANY_A01"
            className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900"
          />
        </div>
      </section>

      {forecastsQuery.isLoading && (
        <div className="rounded-md border border-slate-200 bg-white p-5 text-sm text-slate-500">
          Loading committed forecasts…
        </div>
      )}

      {forecastsQuery.isError && (
        <div
          role="alert"
          className="rounded-md border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
        >
          Failed to load forecast commitments.
        </div>
      )}

      {forecastsQuery.data && forecastsQuery.data.items.length === 0 && (
        <div className="rounded-md border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-600">
          No forecast commitments yet. Start a research run in{" "}
          <Link to="/research" className="font-medium text-slate-900 underline">
            Company Research
          </Link>{" "}
          to commit an immutable probability forecast.
        </div>
      )}

      {forecastsQuery.data && forecastsQuery.data.items.length > 0 && (
        <section className="space-y-4">
          <div className="flex items-start gap-2 rounded-md border border-amber-200 bg-amber-50 p-3 text-xs text-amber-950">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>
              Calibration note: Reliability diagrams and aggregate Brier scores require matured or
              authorised evaluation outcomes. Small samples are not claimed as calibrated.
            </span>
          </div>

          <div
            tabIndex={0}
            role="region"
            aria-labelledby="forecasts-table-caption"
            className="overflow-x-auto rounded-md border border-slate-200 bg-white shadow-xs"
          >
            <table className="w-full border-collapse text-left text-sm">
              <caption id="forecasts-table-caption" className="sr-only">
                Immutable probabilistic forecast commitments
              </caption>
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                <tr>
                  <th scope="col" className="px-4 py-2.5">
                    Company / Version
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Event & Horizon
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Committed Prob.
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Stat. Baseline
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Calibration & Model
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Origin (UTC)
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {forecastsQuery.data.items.map((fc) => (
                  <tr key={fc.forecast_id} className="align-top hover:bg-slate-50">
                    <th scope="row" className="px-4 py-3 font-normal">
                      <div className="flex items-center gap-1.5 font-mono font-semibold text-slate-950">
                        <Lock className="h-3.5 w-3.5 text-slate-500" aria-hidden="true" />
                        <span>{fc.company_code}</span>
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px]">
                          v{fc.forecast_version}
                        </span>
                      </div>
                      <Link
                        to={`/research?company=${encodeURIComponent(fc.company_code)}&run_id=${encodeURIComponent(fc.research_run_id)}`}
                        className="mt-1 inline-block text-xs text-slate-700 underline underline-offset-2"
                      >
                        Run {fc.research_run_id.slice(0, 8)}
                      </Link>
                    </th>
                    <td className="px-4 py-3 text-xs text-slate-800">
                      <p className="font-medium">
                        {fc.forecast_type} ({fc.horizon_days}d)
                      </p>
                      <p className="mt-0.5 text-slate-500">{fc.benchmark_definition}</p>
                    </td>
                    <td className="px-4 py-3 font-mono font-semibold text-slate-950">
                      {fc.probability !== null ? `${(fc.probability * 100).toFixed(1)}%` : "Inconclusive"}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-700">
                      {fc.statistical_probability !== null
                        ? `${(fc.statistical_probability * 100).toFixed(1)}%`
                        : "Unavailable"}
                    </td>
                    <td className="px-4 py-3 text-xs text-slate-700">
                      <span className="inline-block rounded border border-slate-300 bg-slate-100 px-1.5 py-0.5 font-mono text-[11px]">
                        {fc.calibration_status}
                      </span>
                      <p className="mt-1 font-mono text-[11px] text-slate-500">
                        {fc.model_version}
                      </p>
                      {fc.limitations.length > 0 && (
                        <p className="mt-1 text-[11px] text-slate-500">{fc.limitations[0]}</p>
                      )}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-600">
                      {fc.origin_at.slice(0, 10)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
