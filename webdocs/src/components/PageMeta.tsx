import { Link } from "react-router-dom";

export type PageKind = "Guide" | "Recipe" | "Reference" | "Start";

const KIND_CLASSES: Record<PageKind, string> = {
  Start: "border-emerald/40 bg-emerald/10 text-emerald",
  Guide: "border-cyan/40 bg-cyan/10 text-cyan",
  Recipe: "border-amber/40 bg-amber/10 text-amber",
  Reference: "border-violet/40 bg-violet/10 text-violet",
};

type Props = {
  kind: PageKind;
  requires: string;
  since?: string;
  demo?: { label: string; to: string };
};

export default function PageMeta({
  kind,
  requires,
  since = "2.3.0",
  demo,
}: Props) {
  return (
    <div className="my-4 flex flex-wrap items-center gap-2 border-b border-border pb-4 font-mono text-xs">
      <span className={`rounded border px-2.5 py-0.5 font-medium ${KIND_CLASSES[kind]}`}>
        {kind}
      </span>
      <span className="rounded border border-border bg-surface px-2.5 py-0.5 text-ink/90">
        {requires}
      </span>
      <span className="rounded border border-border bg-surface px-2.5 py-0.5 text-muted">
        pygkit {since}
      </span>
      {demo && (
        <Link
          to={demo.to}
          className="ml-auto rounded border border-amber/40 bg-amber/10 px-2.5 py-0.5 text-amber transition-colors hover:bg-amber/20"
        >
          Demo: {demo.label}
        </Link>
      )}
    </div>
  );
}
