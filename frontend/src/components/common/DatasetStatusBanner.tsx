import { AlertTriangle, Database, Clock } from "lucide-react";
import type { DatasetStatus } from "../../types/api";

interface DatasetStatusBannerProps {
  status?: DatasetStatus;
  isLoading: boolean;
  isError: boolean;
}

export function DatasetStatusBanner({
  status,
  isLoading,
  isError,
}: DatasetStatusBannerProps) {
  if (isLoading) {
    return (
      <div className="rounded-md border border-slate-200 bg-white px-4 py-3 text-sm text-slate-600">
        Loading dataset status…
      </div>
    );
  }

  if (isError || !status) {
    return (
      <div
        role="alert"
        className="flex items-start gap-2.5 rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-900"
      >
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <div>
          <p className="font-medium">Backend API unreachable</p>
          <p className="text-xs text-rose-800">
            Start the FastAPI backend on port 8000 and refresh to view dataset status.
          </p>
        </div>
      </div>
    );
  }

  return (
    <section
      aria-label="Dataset and cutoff status"
      className="rounded-md border border-slate-200 bg-white p-4 shadow-xs"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-4 text-sm">
          <div className="flex items-center gap-1.5 font-medium text-slate-900">
            <Database className="h-4 w-4 text-slate-600" aria-hidden="true" />
            <span>Dataset:</span>
            <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">
              {status.dataset_version ?? "Not loaded"}
            </code>
            {status.is_synthetic && (
              <span className="rounded border border-amber-300 bg-amber-100 px-1.5 py-0.5 text-xs font-semibold text-amber-900">
                SYNTHETIC FIXTURE
              </span>
            )}
          </div>

          <div className="flex items-center gap-1.5 text-slate-700">
            <Clock className="h-4 w-4 text-slate-500" aria-hidden="true" />
            <span>Cutoff (UTC):</span>
            <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">
              {status.cutoff_at ?? "Not configured"}
            </code>
          </div>
        </div>

        <div className="flex items-center gap-3 text-xs text-slate-600">
          <span>
            Companies: <strong className="text-slate-900">{status.company_count}</strong>
          </span>
          <span>
            Eligible prices:{" "}
            <strong className="text-slate-900">{status.price_observation_count}</strong>
          </span>
          <span>
            Provider:{" "}
            <code className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-900">
              {status.llm_provider}
            </code>
          </span>
        </div>
      </div>

      {status.warnings.length > 0 && (
        <ul className="mt-3 space-y-1 border-t border-slate-100 pt-2.5 text-xs text-amber-900">
          {status.warnings.map((warning) => (
            <li key={warning} className="flex items-center gap-1.5">
              <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-700" aria-hidden="true" />
              <span>{warning}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
