export type JumpPill = { id: string; label: string };

export default function SectionPills({ items }: { items: JumpPill[] }) {
  return (
    <nav
      aria-label="Section shortcuts"
      className="my-4 flex flex-wrap items-center gap-1.5"
    >
      {items.map((item) => (
        <a
          key={item.id}
          href={`#${item.id}`}
          className="rounded-md border border-border bg-surface px-2.5 py-1 font-mono text-xs text-muted transition-colors hover:border-cyan/50 hover:bg-elevated hover:text-cyan"
        >
          {item.label}
        </a>
      ))}
    </nav>
  );
}
