import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, FileText, ShieldAlert } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  fetchCompanies,
  fetchPassageDetail,
  fetchPassages,
} from "../services/companiesApi";
import type { PassageListItem } from "../types/api";

const SOURCE_TYPES = [
  "",
  "OFFICIAL_FILING",
  "EARNINGS_TRANSCRIPT",
  "MACRO_RELEASE",
  "ESTABLISHED_NEWS",
  "SOCIAL_POST",
];

function ActionBadge({ action }: { action: PassageListItem["recommended_action"] }) {
  if (action === "QUARANTINE") {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-amber-300 bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-950">
        <ShieldAlert className="h-3 w-3" aria-hidden="true" />
        QUARANTINE
      </span>
    );
  }
  if (action === "REJECT") {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-rose-300 bg-rose-100 px-2 py-0.5 text-xs font-semibold text-rose-950">
        <AlertTriangle className="h-3 w-3" aria-hidden="true" />
        REJECT
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-xs font-semibold text-emerald-900">
      <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
      ACCEPT
    </span>
  );
}

export function EvidencePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [companyFilter, setCompanyFilter] = useState(searchParams.get("company") ?? "");
  const [sourceTypeFilter, setSourceTypeFilter] = useState("");
  const [queryText, setQueryText] = useState("");

  const selectedSourceId = searchParams.get("source_id") ?? "";
  const selectedPassageId = searchParams.get("passage_id") ?? "";

  const companiesQuery = useQuery({
    queryKey: ["companies", "evidence-filter"],
    queryFn: () => fetchCompanies({ limit: 100 }),
  });

  const passagesQuery = useQuery({
    queryKey: ["passages", companyFilter, sourceTypeFilter, queryText],
    queryFn: () =>
      fetchPassages({
        company_code: companyFilter || undefined,
        source_type: sourceTypeFilter || undefined,
        q: queryText || undefined,
        limit: 50,
      }),
  });

  const detailQuery = useQuery({
    queryKey: ["passage-detail", selectedSourceId, selectedPassageId],
    queryFn: () => fetchPassageDetail(selectedSourceId, selectedPassageId),
    enabled: Boolean(selectedSourceId && selectedPassageId),
  });

  function selectPassage(item: PassageListItem) {
    const next = new URLSearchParams(searchParams);
    next.set("source_id", item.source_id);
    next.set("passage_id", item.passage_id);
    setSearchParams(next);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-950">Evidence Explorer</h1>
        <p className="mt-1 text-sm text-slate-600">
          Inspect cutoff-eligible source passages, SHA-256 integrity status, trust tiers, and
          manipulation flags. Untrusted text is displayed strictly as quoted data.
        </p>
      </div>

      <section className="rounded-md border border-slate-200 bg-white p-4 shadow-xs">
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label
              htmlFor="ev-company"
              className="block text-xs font-medium uppercase tracking-wide text-slate-600"
            >
              Company (plus Macro)
            </label>
            <select
              id="ev-company"
              value={companyFilter}
              onChange={(e) => setCompanyFilter(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900"
            >
              <option value="">All companies & macro</option>
              {companiesQuery.data?.items.map((c) => (
                <option key={c.company_code} value={c.company_code}>
                  {c.company_code}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="ev-source-type"
              className="block text-xs font-medium uppercase tracking-wide text-slate-600"
            >
              Source Type
            </label>
            <select
              id="ev-source-type"
              value={sourceTypeFilter}
              onChange={(e) => setSourceTypeFilter(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900"
            >
              {SOURCE_TYPES.map((st) => (
                <option key={st || "all"} value={st}>
                  {st || "All source types"}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label
              htmlFor="ev-query"
              className="block text-xs font-medium uppercase tracking-wide text-slate-600"
            >
              Keyword Search
            </label>
            <input
              id="ev-query"
              type="search"
              value={queryText}
              onChange={(e) => setQueryText(e.target.value)}
              placeholder="Search passage text or title…"
              className="mt-1 w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-900"
            />
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-12">
        <section className="space-y-3 lg:col-span-7">
          {passagesQuery.isLoading && (
            <div className="rounded-md border border-slate-200 bg-white p-4 text-sm text-slate-500">
              Loading eligible passages…
            </div>
          )}

          {passagesQuery.isError && (
            <div
              role="alert"
              className="rounded-md border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
            >
              Failed to load passages from API.
            </div>
          )}

          {passagesQuery.data && passagesQuery.data.items.length === 0 && (
            <div className="rounded-md border border-dashed border-slate-300 bg-white p-5 text-sm text-slate-600">
              No cutoff-eligible passages match the current filters.
            </div>
          )}

          {passagesQuery.data?.items.map((item) => {
            const isSelected =
              item.source_id === selectedSourceId && item.passage_id === selectedPassageId;
            return (
              <article
                key={item.passage_id}
                className={[
                  "rounded-md border bg-white p-4 shadow-xs transition-colors",
                  isSelected ? "border-slate-900 ring-1 ring-slate-900" : "border-slate-200",
                ].join(" ")}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <span className="font-mono font-semibold text-slate-950">
                      {item.passage_id}
                    </span>
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-700">
                      {item.source_type} (Tier {item.source_tier})
                    </span>
                    {item.company_code && (
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-slate-700">
                        {item.company_code}
                      </span>
                    )}
                  </div>
                  <ActionBadge action={item.recommended_action} />
                </div>

                {item.title && (
                  <h2 className="mt-2 text-sm font-semibold text-slate-900">{item.title}</h2>
                )}
                {item.heading && (
                  <p className="text-xs font-medium text-slate-500">Section: {item.heading}</p>
                )}

                <p className="mt-2 line-clamp-3 rounded bg-slate-50 p-2.5 text-sm text-slate-800">
                  {item.passage_text}
                </p>

                {item.risk_flags.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {item.risk_flags.map((flag) => (
                      <span
                        key={flag}
                        className="rounded border border-amber-300 bg-amber-50 px-1.5 py-0.5 font-mono text-[11px] text-amber-900"
                      >
                        {flag}
                      </span>
                    ))}
                  </div>
                )}

                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                  <span>Available (UTC): {item.available_at ?? "Missing"}</span>
                  <button
                    type="button"
                    onClick={() => selectPassage(item)}
                    className="font-medium text-slate-900 underline underline-offset-2 hover:text-slate-600"
                  >
                    Open exact passage
                  </button>
                </div>
              </article>
            );
          })}
        </section>

        <aside className="lg:col-span-5">
          <div className="sticky top-4 rounded-md border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
              <FileText className="h-4 w-4 text-slate-600" aria-hidden="true" />
              <h2 className="text-sm font-semibold text-slate-950">Passage Inspection</h2>
            </div>

            {!selectedSourceId || !selectedPassageId ? (
              <p className="mt-4 text-sm text-slate-500">
                Select any passage on the left to verify its source metadata, SHA-256 integrity
                hash, and exact quoted text.
              </p>
            ) : detailQuery.isLoading ? (
              <p className="mt-4 text-sm text-slate-500">Verifying passage…</p>
            ) : detailQuery.isError ? (
              <p className="mt-4 text-sm text-rose-700" role="alert">
                Passage could not be loaded (it may be post-cutoff or unavailable).
              </p>
            ) : detailQuery.data ? (
              <div className="mt-4 space-y-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <code className="text-xs font-semibold text-slate-950">
                    {detailQuery.data.passage_id}
                  </code>
                  <ActionBadge action={detailQuery.data.recommended_action} />
                </div>

                <dl className="grid grid-cols-2 gap-2 rounded bg-slate-50 p-3 text-xs">
                  <div>
                    <dt className="text-slate-500">Source ID</dt>
                    <dd className="font-mono text-slate-900">{detailQuery.data.source_id}</dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Page / Ref</dt>
                    <dd className="text-slate-900">
                      {detailQuery.data.page_number ?? detailQuery.data.row_reference ?? "—"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Integrity Check</dt>
                    <dd className="font-medium text-slate-900">
                      {detailQuery.data.integrity_ok ? "SHA-256 Verified" : "HASH MISMATCH"}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-slate-500">Cutoff Eligible</dt>
                    <dd className="font-medium text-slate-900">
                      {detailQuery.data.temporally_eligible ? "Eligible" : "Ineligible"}
                    </dd>
                  </div>
                </dl>

                <div>
                  <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                    Quoted Untrusted Source Text
                  </p>
                  <blockquote className="mt-1 rounded border border-slate-200 bg-slate-50 p-3 whitespace-pre-wrap text-sm text-slate-900">
                    {detailQuery.data.passage_text}
                  </blockquote>
                </div>

                <p className="break-all font-mono text-[11px] text-slate-500">
                  SHA-256: {detailQuery.data.content_hash}
                </p>
              </div>
            ) : null}
          </div>
        </aside>
      </div>
    </div>
  );
}
