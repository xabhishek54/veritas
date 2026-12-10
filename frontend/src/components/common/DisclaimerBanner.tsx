import { ShieldAlert } from "lucide-react";

export function DisclaimerBanner() {
  return (
    <aside
      aria-label="Educational and paper-trading disclosure"
      className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-950"
    >
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-4 gap-y-1">
        <span className="inline-flex items-center gap-1.5 font-semibold">
          <ShieldAlert className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          Research Prototype
        </span>
        <span>Educational research — not personalised investment advice.</span>
        <span className="text-amber-800">•</span>
        <span>Paper portfolio only — no trades are executed.</span>
        <span className="text-amber-800">•</span>
        <span>Forecasts are uncertain probabilities, not promised outcomes.</span>
      </div>
    </aside>
  );
}
