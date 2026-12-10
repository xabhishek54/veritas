import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { DatasetStatusBanner } from "../components/common/DatasetStatusBanner";
import { fetchCompanies, fetchDatasetStatus } from "../services/companiesApi";
import { fetchLatestPortfolio } from "../services/forecastPortfolioApi";
import { fetchResearchRuns } from "../services/researchApi";

export function DashboardPage() {
  const [companySearch, setCompanySearch] = useState("");

  const statusQuery = useQuery({
    queryKey: ["dataset-status"],
    queryFn: fetchDatasetStatus,
  });

  const companiesQuery = useQuery({
    queryKey: ["companies", "dashboard", companySearch],
    queryFn: () =>
      fetchCompanies({
        search: companySearch.trim() || undefined,
        limit: 50,
        offset: 0,
      }),
  });

  const runsQuery = useQuery({
    queryKey: ["research-runs", "dashboard"],
    queryFn: () => fetchResearchRuns({ limit: 10 }),
  });

  const portfolioQuery = useQuery({
    queryKey: ["latest-portfolio", "dashboard"],
    queryFn: fetchLatestPortfolio,
    retry: false,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-950">Research Desk Overview</h1>
        <p className="mt-1 text-sm text-slate-600">
          Frozen anonymised dataset status, available companies, and pipeline readiness.
        </p>
      </div>

      <DatasetStatusBanner
        status={statusQuery.data}
        isLoading={statusQuery.isLoading}
        isError={statusQuery.isError}
      />

      <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-950">
              Imported Anonymised Companies
            </h2>
            {companiesQuery.data && (
              <p className="text-xs text-slate-500">
                Showing {companiesQuery.data.items.length} of {companiesQuery.data.total} companies
              </p>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <label htmlFor="dashboard-company-search" className="sr-only">
              Search anonymised companies
            </label>
            <input
              id="dashboard-company-search"
              type="search"
              value={companySearch}
              onChange={(e) => setCompanySearch(e.target.value)}
              placeholder="Filter code or sector…"
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-900"
            />
            <Link
              to="/research"
              className="text-sm font-medium text-slate-800 underline underline-offset-4 hover:text-slate-950"
            >
              Open Company Research
            </Link>
          </div>
        </div>

        {companiesQuery.isLoading && (
          <p className="mt-4 text-sm text-slate-500">Loading companies…</p>
        )}

        {companiesQuery.isError && (
          <p className="mt-4 text-sm text-rose-700" role="alert">
            Could not load company list from API.
          </p>
        )}

        {companiesQuery.data && companiesQuery.data.items.length === 0 && (
          <div className="mt-4 rounded border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600">
            No companies imported yet. Run{" "}
            <code className="rounded bg-slate-200 px-1 py-0.5 text-xs">
              python -m app.ingestion.inspect_dataset
            </code>{" "}
            after placing the dataset files, or load the synthetic vertical-slice fixture.
          </div>
        )}

        {companiesQuery.data && companiesQuery.data.items.length > 0 && (
          <div
            tabIndex={0}
            role="region"
            aria-labelledby="dashboard-companies-caption"
            className="mt-4 overflow-x-auto rounded border border-slate-200"
          >
            <table className="w-full border-collapse text-left text-sm">
              <caption id="dashboard-companies-caption" className="sr-only">
                Imported anonymised companies and cutoff-eligible price counts
              </caption>
              <thead className="bg-slate-50 text-xs font-semibold uppercase tracking-wide text-slate-600">
                <tr>
                  <th scope="col" className="px-4 py-2.5">
                    Company Code
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Sector
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Eligible Prices
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Latest Observation (UTC)
                  </th>
                  <th scope="col" className="px-4 py-2.5">
                    Action
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 bg-white">
                {companiesQuery.data.items.map((company) => (
                  <tr key={company.company_code} className="hover:bg-slate-50">
                    <th scope="row" className="px-4 py-2.5 font-mono font-medium text-slate-950">
                      {company.company_code}
                    </th>
                    <td className="px-4 py-2.5 text-slate-700">
                      {company.sector ?? "Unavailable"}
                    </td>
                    <td className="px-4 py-2.5 tabular-nums text-slate-800">
                      {company.price_count}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-xs text-slate-600">
                      {company.latest_observed_at ?? "—"}
                    </td>
                    <td className="px-4 py-2.5">
                      <Link
                        to={`/research?company=${encodeURIComponent(company.company_code)}`}
                        className="font-medium text-slate-900 underline underline-offset-2 hover:text-slate-600"
                      >
                        Inspect coverage
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
        <h2 className="text-base font-semibold text-slate-950">Recent Research Runs</h2>
        {runsQuery.isLoading && <p className="mt-3 text-sm text-slate-500">Loading runs…</p>}
        {runsQuery.data && runsQuery.data.items.length === 0 && (
          <p className="mt-3 text-sm text-slate-600">
            No research runs yet. Select a company in Company Research to start one.
          </p>
        )}
        {runsQuery.data && runsQuery.data.items.length > 0 && (
          <ul className="mt-3 divide-y divide-slate-200 text-sm">
            {runsQuery.data.items.map((run) => (
              <li key={run.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono font-semibold text-slate-950">
                    {run.company_code}
                  </span>
                  <span className="rounded border border-slate-300 bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-800">
                    {run.status}
                  </span>
                  {run.is_mock_mode && (
                    <span className="rounded border border-amber-300 bg-amber-100 px-1.5 py-0.5 text-[11px] font-semibold text-amber-900">
                      MOCK
                    </span>
                  )}
                </div>
                <Link
                  to={`/research?company=${encodeURIComponent(run.company_code)}&run_id=${encodeURIComponent(run.id)}`}
                  className="text-xs font-medium text-slate-900 underline underline-offset-2 hover:text-slate-600"
                >
                  Open report
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="rounded-md border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-slate-950">Latest Paper Portfolio</h2>
          <Link
            to="/portfolio"
            className="text-sm font-medium text-slate-800 underline underline-offset-4 hover:text-slate-950"
          >
            Open Paper Portfolio
          </Link>
        </div>
        {portfolioQuery.data ? (
          <div className="mt-3 flex flex-wrap gap-6 text-sm text-slate-700">
            <span>
              Status: <strong className="text-slate-950">{portfolioQuery.data.status}</strong>
            </span>
            <span>
              Positions:{" "}
              <strong className="text-slate-950">{portfolioQuery.data.positions.length}</strong>
            </span>
            <span>
              Paper Cash:{" "}
              <strong className="font-mono text-slate-950">
                {(portfolioQuery.data.cash_weight * 100).toFixed(2)}%
              </strong>
            </span>
          </div>
        ) : (
          <p className="mt-3 text-sm text-slate-600">
            No paper portfolio snapshot constructed yet.
          </p>
        )}
      </section>
    </div>
  );
}
