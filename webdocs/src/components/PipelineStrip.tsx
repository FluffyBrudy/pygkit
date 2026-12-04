export type PipelineStep = {
  step: string;
  label: string;
  detail?: string;
  accent?: "amber" | "cyan" | "emerald" | "coral";
};

const ACCENT_RING: Record<NonNullable<PipelineStep["accent"]>, string> = {
  amber: "border-amber/50 text-amber",
  cyan: "border-cyan/50 text-cyan",
  emerald: "border-emerald/50 text-emerald",
  coral: "border-coral/50 text-coral",
};

export default function PipelineStrip({
  title = "Frame Order",
  steps,
}: {
  title?: string;
  steps: PipelineStep[];
}) {
  return (
    <div className="my-5 rounded-lg border border-border bg-surface p-4">
      <div className="mb-3 font-mono text-xs font-semibold uppercase tracking-wider text-muted">
        {title}
      </div>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s) => {
          const ring = ACCENT_RING[s.accent ?? "cyan"];
          return (
            <div
              key={s.step}
              className="rounded-md border border-border bg-elevated/70 p-3"
            >
              <div className={`mb-1 inline-block rounded border px-1.5 py-0.5 font-mono text-[11px] font-semibold ${ring}`}>
                {s.step}
              </div>
              <div className="font-mono text-[13px] font-medium text-ink">
                {s.label}
              </div>
              {s.detail && (
                <div className="mt-1 text-xs leading-snug text-muted">
                  {s.detail}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
