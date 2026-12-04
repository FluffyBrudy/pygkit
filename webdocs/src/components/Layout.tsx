import { useEffect, useState, type ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { FLAT, NAV, REPO, VERSION } from "../nav";
import FooterNav from "./FooterNav";
import SearchModal from "./SearchModal";

export default function Layout({ children }: { children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  useEffect(() => setOpen(false), [pathname]);
  const current = FLAT.find((n) => n.to === pathname);

  return (
    <div className="min-h-screen bg-obsidian text-ink">
      <header className="fixed inset-x-0 top-0 z-40 h-14 border-b border-border bg-obsidian/95 backdrop-blur">
        <div className="flex h-full items-center gap-3 px-4 lg:px-6">
          <button
            type="button"
            onClick={() => setOpen((v) => !v)}
            className="rounded-md border border-border bg-surface px-2.5 py-1 font-mono text-xs text-ink lg:hidden"
            aria-label="Toggle navigation"
          >
            {open ? "Close" : "Menu"}
          </button>

          <Link to="/" className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 items-center justify-center rounded-md border border-amber/50 bg-amber/15 font-mono text-xs font-bold text-amber">
              pk
            </span>
            <span className="font-mono text-sm font-semibold tracking-tight text-ink">
              pygkit
            </span>
          </Link>

          <span className="rounded border border-border bg-surface px-2 py-0.5 font-mono text-[11px] text-amber">
            v{VERSION}
          </span>

          <span className="hidden text-xs text-muted md:inline">
            {current ? `· ${current.label}` : "· Pygame CE runtime kit"}
          </span>

          <span className="flex-1" />

          <SearchModal />

          <a
            href={REPO}
            target="_blank"
            rel="noreferrer"
            className="rounded-md border border-border bg-surface px-3 py-1.5 font-mono text-xs text-muted transition-colors hover:border-border-strong hover:text-ink"
          >
            GitHub
          </a>
        </div>
      </header>

      <aside
        className={`fixed bottom-0 left-0 top-14 z-30 w-64 overflow-y-auto border-r border-border bg-obsidian px-3 py-5 transition-transform lg:translate-x-0 ${
          open ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <nav aria-label="Sidebar navigation" className="space-y-6">
          {NAV.map((group) => (
            <div key={group.title}>
              <div className="mb-2 px-2.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-muted">
                {group.title}
              </div>
              <ul className="space-y-0.5">
                {group.items.map((item) => (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      end={item.to === "/"}
                      className={({ isActive }) =>
                        `flex items-center justify-between rounded-md px-2.5 py-1.5 text-[13.5px] transition-colors ${
                          isActive
                            ? "bg-cyan/15 font-medium text-cyan"
                            : "text-muted hover:bg-surface hover:text-ink"
                        }`
                      }
                    >
                      <span>{item.label}</span>
                      {item.badge && (
                        <span className="rounded border border-border bg-surface px-1.5 py-0.5 font-mono text-[10px] text-amber">
                          {item.badge}
                        </span>
                      )}
                    </NavLink>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </nav>
      </aside>

      {open && (
        <div
          className="fixed inset-0 top-14 z-20 bg-black/50 lg:hidden"
          onClick={() => setOpen(false)}
        />
      )}

      <div className="pt-14 lg:pl-64">
        <div className="mx-auto max-w-6xl px-5 py-8 sm:px-8 lg:px-10">
          {children}
          <div className="max-w-3xl">
            <FooterNav />
          </div>
        </div>
      </div>
    </div>
  );
}
