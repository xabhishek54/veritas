interface PlaceholderStagePageProps {
  title: string;
  phase: string;
  description: string;
}

export function PlaceholderStagePage({
  title,
  phase,
  description,
}: PlaceholderStagePageProps) {
  return (
    <div className="space-y-4">
      <div>
        <span className="inline-block rounded border border-slate-300 bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
          {phase}
        </span>
        <h1 className="mt-2 text-xl font-semibold text-slate-950">{title}</h1>
      </div>

      <div className="rounded-md border border-dashed border-slate-300 bg-white p-6 text-sm text-slate-600">
        <p>{description}</p>
        <p className="mt-2 text-xs text-slate-500">
          No illustrative or fabricated outputs are shown prior to backend implementation and
          dataset verification.
        </p>
      </div>
    </div>
  );
}
