import { useState } from "react";
import SyntaxHighlighter from "react-syntax-highlighter/dist/esm/prism-light";
import oneDark from "react-syntax-highlighter/dist/esm/styles/prism/one-dark";
import python from "react-syntax-highlighter/dist/esm/languages/prism/python";
import bash from "react-syntax-highlighter/dist/esm/languages/prism/bash";
import json from "react-syntax-highlighter/dist/esm/languages/prism/json";

SyntaxHighlighter.registerLanguage("python", python);
SyntaxHighlighter.registerLanguage("bash", bash);
SyntaxHighlighter.registerLanguage("json", json);

type Scope = "runnable" | "fragment" | "command";

type Props = {
  code: string;
  title?: string;
  language?: "python" | "bash" | "json" | "text";
  scope?: Scope;
};

const SCOPE_BADGE: Record<Scope, { label: string; cls: string }> = {
  runnable: {
    label: "Runnable",
    cls: "border-emerald/40 bg-emerald/10 text-emerald",
  },
  fragment: {
    label: "Fragment",
    cls: "border-amber/40 bg-amber/10 text-amber",
  },
  command: {
    label: "Shell",
    cls: "border-border-strong bg-control text-muted",
  },
};

export default function CodeBlock({
  code,
  title,
  language = "python",
  scope,
}: Props) {
  const [copied, setCopied] = useState(false);
  const resolvedScope: Scope =
    scope ?? (language === "bash" ? "command" : "fragment");
  const badge = SCOPE_BADGE[resolvedScope];

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code.trimEnd());
      setCopied(true);
      setTimeout(() => setCopied(false), 1400);
    } catch {
      // clipboard unavailable
    }
  };

  return (
    <figure className="my-5 overflow-hidden rounded-lg border border-border bg-[#0d1219]">
      <figcaption className="flex items-center gap-2.5 border-b border-border bg-elevated/80 px-3.5 py-2">
        <span className="flex-1 truncate font-mono text-xs text-muted">
          {title ?? (language === "bash" ? "terminal" : "example.py")}
        </span>
        <span
          className={`rounded border px-2 py-0.5 font-mono text-[11px] font-medium ${badge.cls}`}
        >
          {badge.label}
        </span>
        <button
          type="button"
          onClick={copy}
          className="rounded border border-border bg-surface px-2.5 py-0.5 font-mono text-[11px] text-muted transition-colors hover:border-cyan/60 hover:text-ink"
        >
          {copied ? "Copied" : "Copy"}
        </button>
      </figcaption>
      <SyntaxHighlighter
        language={language}
        style={oneDark}
        customStyle={{
          margin: 0,
          padding: "0.95rem 1.1rem",
          background: "#0d1219",
          fontSize: "13.5px",
          lineHeight: "1.6",
          fontFamily: '"JetBrains Mono", ui-monospace, SFMono-Regular, monospace',
        }}
        codeTagProps={{
          style: {
            fontFamily: "inherit",
          },
        }}
      >
        {code.trimEnd()}
      </SyntaxHighlighter>
    </figure>
  );
}
