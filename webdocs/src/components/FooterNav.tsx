import { Link, useLocation } from "react-router-dom";
import { FLAT } from "../nav";

export default function FooterNav() {
  const { pathname } = useLocation();
  const i = FLAT.findIndex((n) => n.to === pathname);
  if (i === -1) return null;
  const prev = FLAT[i - 1];
  const next = FLAT[i + 1];

  return (
    <footer className="mt-16 grid gap-3 border-t border-border pt-6 sm:grid-cols-2">
      {prev ? (
        <Link
          to={prev.to}
          className="doc-card-hover flex flex-col px-4 py-3 text-left"
        >
          <span className="font-mono text-[11px] uppercase tracking-wider text-muted">
            ← Previous
          </span>
          <span className="mt-0.5 font-medium text-ink">{prev.label}</span>
        </Link>
      ) : (
        <span />
      )}
      {next ? (
        <Link
          to={next.to}
          className="doc-card-hover flex flex-col px-4 py-3 text-right"
        >
          <span className="font-mono text-[11px] uppercase tracking-wider text-muted">
            Next →
          </span>
          <span className="mt-0.5 font-medium text-cyan">{next.label}</span>
        </Link>
      ) : (
        <span />
      )}
    </footer>
  );
}
