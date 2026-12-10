import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { DatasetStatusBanner } from "../components/common/DatasetStatusBanner";
import { fetchCompanies, fetchDatasetStatus } from "../services/companiesApi";

export function DashboardPage() {
  const statusQuery = useQuery({
    queryKey: ["dataset-status"],
    queryFn: fetchDatasetStatus,
  });

  const companiesQuery = useQuery({
    queryKey: ["companies", "dashboard"],
    queryFn: () => fetchCompanies({ limit: 20, offset: 0 }),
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
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-base font-semibold text-slate-950">
            Imported Anonymised Companies
          </h2>
          <Link
            to="/research"
            className="text-sm font-medium text-slate-800 underline underline-offset-4 hover:text-slate-950"
          >
            Open Company Research
          </Link>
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
    </div>
  );
}
