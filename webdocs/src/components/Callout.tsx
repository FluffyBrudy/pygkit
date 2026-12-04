import type { ReactNode } from "react";

const KINDS = {
  note: {
    border: "border-l-cyan",
    bg: "bg-cyan/5",
    text: "text-cyan",
    label: "Note",
  },
  tip: {
    border: "border-l-emerald",
    bg: "bg-emerald/5",
    text: "text-emerald",
    label: "Tip",
  },
  warn: {
    border: "border-l-amber",
    bg: "bg-amber/5",
    text: "text-amber",
    label: "Gotcha",
  },
  danger: {
    border: "border-l-coral",
    bg: "bg-coral/5",
    text: "text-coral",
    label: "Order Warning",
  },
} as const;

type Kind = keyof typeof KINDS;

export default function Callout({
  kind = "note",
  title,
  id,
  children,
}: {
  kind?: Kind;
  title?: string;
  id?: string;
  children: ReactNode;
}) {
  const k = KINDS[kind];
  return (
    <aside
      id={id}
      className={`my-6 rounded-r-lg border border-border border-l-4 ${k.border} ${k.bg} px-4 py-3.5`}
    >
      <div className={`mb-1.5 font-mono text-xs font-semibold uppercase tracking-wider ${k.text}`}>
        {title ?? k.label}
      </div>
      <div className="text-[14.5px] leading-relaxed text-ink/90">{children}</div>
    </aside>
  );
}
