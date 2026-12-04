export type TocItem = { id: string; label: string };

export default function Toc({
  items,
  variant = "inline",
}: {
  items: TocItem[];
  variant?: "inline" | "rail";
}) {
  if (items.length === 0) return null;

  if (variant === "rail") {
    return (
      <nav aria-label="On this page" className="sticky top-20">
        <div className="mb-3 font-mono text-[11px] font-semibold uppercase tracking-wider text-muted">
          On this page
        </div>
        <ul className="space-y-1 border-l border-border pl-3">
          {items.map((it) => (
            <li key={it.id}>
              <a
                href={`#${it.id}`}
                className="block py-1 text-[13px] text-muted transition-colors hover:text-cyan"
              >
                {it.label}
              </a>
            </li>
          ))}
        </ul>
      </nav>
    );
  }

  return (
    <aside className="doc-card my-5 p-4 xl:hidden">
      <div className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-wider text-amber">
        On this page
      </div>
      <ul className="grid gap-1 sm:grid-cols-2">
        {items.map((it) => (
          <li key={it.id}>
            <a
              href={`#${it.id}`}
              className="block py-0.5 text-[13px] text-muted transition-colors hover:text-cyan"
            >
              <span className="mr-1.5 text-cyan">›</span>
              {it.label}
            </a>
          </li>
        ))}
      </ul>
    </aside>
  );
}
