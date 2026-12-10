import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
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
  fetchCompanyDetail,
  fetchCompanyPrices,
} from "../services/companiesApi";

export function CompanyResearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [searchInput, setSearchInput] = useState("");
  const selectedCode = searchParams.get("company") ?? "";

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

  const chartData =
    pricesQuery.data?.points.map((pt) => ({
      date: pt.observed_at.slice(0, 10),
      close: pt.close,
      volume: pt.volume,
    })) ?? [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-950">Company Research</h1>
        <p className="mt-1 text-sm text-slate-600">
          Select an anonymised company to inspect cutoff-eligible historical data and coverage.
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

            <button
              type="button"
              disabled
              title="Multi-agent research workflow will be enabled in Phase 3."
              className="cursor-not-allowed rounded-md border border-slate-300 bg-slate-100 px-3.5 py-2 text-xs font-medium text-slate-500"
            >
              Start Research Run (Phase 3)
            </button>
          </div>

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
