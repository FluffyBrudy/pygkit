import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type KeyboardEvent as ReactKeyboardEvent,
} from "react";
import { useNavigate } from "react-router-dom";

type IndexSection = { id: string; head: string; text: string };
type IndexPage = { route: string; title: string; sections: IndexSection[] };
type Hit = {
  route: string;
  title: string;
  id: string;
  head: string;
  score: number;
  snippet: string;
};

let indexPromise: Promise<IndexPage[]> | null = null;
let indexCache: IndexPage[] | null = null;

function loadIndex(): Promise<IndexPage[]> {
  if (indexCache !== null) return Promise.resolve(indexCache);
  if (indexPromise === null) {
    indexPromise = fetch("/search-index.json")
      .then(async (r) => {
        if (!r.ok) throw new Error(`search index unavailable (${r.status})`);
        const ct = r.headers.get("content-type") ?? "";
        if (!ct.includes("json")) throw new Error("search index unavailable");
        return (await r.json()) as IndexPage[];
      })
      .then((pages) => {
        if (pages.length === 0) {
          indexPromise = null;
          throw new Error("search index is empty");
        }
        indexCache = pages;
        return pages;
      })
      .catch((err: unknown) => {
        indexPromise = null;
        indexCache = null;
        throw err;
      });
  }
  return indexPromise;
}

function snippetAround(text: string, term: string): string {
  const at = text.toLowerCase().indexOf(term);
  if (at < 0) return text.slice(0, 96);
  const start = Math.max(0, at - 32);
  const raw = text.slice(start, start + 115);
  return (
    (start > 0 ? "…" : "") +
    raw.trim() +
    (start + 115 < text.length ? "…" : "")
  );
}

function scoreIndex(query: string, pages: IndexPage[]): Hit[] {
  const terms = query.toLowerCase().split(/\s+/).filter(Boolean);
  if (terms.length === 0) return [];
  const hits: Hit[] = [];
  for (const page of pages) {
    const pageTitle = page.title.toLowerCase();
    for (const section of page.sections) {
      const head = section.head.toLowerCase();
      const text = section.text.toLowerCase();
      let score = 0;
      for (const term of terms) {
        if (head.includes(term)) score += 40;
        else if (pageTitle.includes(term)) score += 22;
        else if (text.includes(term)) score += 10;
        else {
          score = 0;
          break;
        }
      }
      if (score <= 0) continue;
      hits.push({
        route: page.route,
        title: page.title,
        id: section.id,
        head: section.head,
        score,
        snippet: snippetAround(section.text, terms[terms.length - 1]),
      });
    }
  }
  hits.sort((a, b) => b.score - a.score);
  return hits.slice(0, 24);
}

export default function SearchModal() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [pages, setPages] = useState<IndexPage[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [cursor, setCursor] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  const openModal = useCallback(() => {
    setOpen(true);
    setError(null);
    loadIndex()
      .then((data) => setPages(data))
      .catch((e: unknown) =>
        setError(e instanceof Error ? e.message : "Failed to load search index"),
      );
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        if (open) setOpen(false);
        else openModal();
      } else if (e.key === "Escape" && open) {
        setOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, openModal]);

  useEffect(() => {
    if (open) {
      setCursor(0);
      setTimeout(() => inputRef.current?.focus(), 10);
    }
  }, [open]);

  const hits = useMemo(() => scoreIndex(query, pages), [query, pages]);

  const go = (hit: Hit) => {
    setOpen(false);
    setQuery("");
    navigate(hit.id ? `${hit.route}#${hit.id}` : hit.route);
  };

  const onInputKey = (e: ReactKeyboardEvent<HTMLInputElement>) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setCursor((c) => (hits.length ? (c + 1) % hits.length : 0));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setCursor((c) => (hits.length ? (c - 1 + hits.length) % hits.length : 0));
    } else if (e.key === "Enter" && hits[cursor]) {
      e.preventDefault();
      go(hits[cursor]);
    }
  };

  return (
    <>
      <button
        type="button"
        onClick={openModal}
        className="flex items-center gap-2 rounded-md border border-border bg-surface px-3 py-1.5 text-xs text-muted transition-colors hover:border-border-strong hover:text-ink"
      >
        <span>Search docs…</span>
        <kbd className="hidden rounded border border-border bg-elevated px-1.5 py-0.5 font-mono text-[10px] text-muted sm:inline">
          ⌘K
        </kbd>
      </button>

      {open && (
        <div
          className="fixed inset-0 z-50 flex items-start justify-center bg-black/70 px-4 pt-20 backdrop-blur-xs"
          onClick={() => setOpen(false)}
        >
          <div
            className="w-full max-w-xl overflow-hidden rounded-xl border border-border-strong bg-surface shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2 border-b border-border px-4 py-3">
              <input
                ref={inputRef}
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setCursor(0);
                }}
                onKeyDown={onInputKey}
                placeholder="Search subsystems, symbols, or symptoms (e.g. screen is black, Spotlight)…"
                className="w-full bg-transparent text-sm text-ink placeholder:text-muted focus:outline-none"
              />
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="rounded border border-border px-2 py-0.5 font-mono text-[11px] text-muted hover:text-ink"
              >
                ESC
              </button>
            </div>

            <div className="max-h-96 overflow-y-auto p-2">
              {error && (
                <div className="p-4 text-sm text-coral">{error}</div>
              )}
              {!error && query.trim() === "" && (
                <div className="p-4 text-xs text-muted">
                  Try searching: <code className="inline-code">LightMap</code>,{" "}
                  <code className="inline-code">explored_dim</code>,{" "}
                  <code className="inline-code">SpriteOutline</code>,{" "}
                  <code className="inline-code">Menubar</code>,{" "}
                  <code className="inline-code">dt</code>
                </div>
              )}
              {!error && query.trim() !== "" && hits.length === 0 && (
                <div className="p-4 text-sm text-muted">
                  No matches for “{query}”.
                </div>
              )}
              {hits.map((hit, idx) => (
                <button
                  key={`${hit.route}#${hit.id}-${idx}`}
                  type="button"
                  onClick={() => go(hit)}
                  className={`block w-full rounded-lg px-3 py-2.5 text-left transition-colors ${
                    idx === cursor ? "bg-elevated text-ink" : "hover:bg-elevated/60"
                  }`}
                >
                  <div className="flex items-center gap-2 text-xs">
                    <span className="font-mono text-cyan">{hit.title}</span>
                    <span className="text-muted">›</span>
                    <span className="font-medium text-ink">{hit.head}</span>
                  </div>
                  {hit.snippet && (
                    <div className="mt-1 line-clamp-1 text-xs text-muted">
                      {hit.snippet}
                    </div>
                  )}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
