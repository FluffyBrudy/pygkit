import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import {
  PLAYGROUND_PRESETS,
  PRESET_BY_ID,
  type ControlDef,
} from "../playground/presets";
import {
  PYGAME_CE_PIN,
  PYODIDE_VERSION,
  ensurePyodide,
  pushAction,
  runPlaygroundCode,
  setMousePos,
  stopPlayground,
  syncParams,
  type ParamMap,
  type ParamValue,
} from "../playground/pyodideRunner";

type ConsoleLine = { id: number; text: string; isError: boolean };
type PyodideHandle = Awaited<ReturnType<typeof ensurePyodide>>;

export default function Playground() {
  const [searchParams, setSearchParams] = useSearchParams();
  const requestedId = searchParams.get("demo") ?? "lighting";
  const preset = useMemo(
    () => PRESET_BY_ID.get(requestedId) ?? PLAYGROUND_PRESETS[0],
    [requestedId],
  );

  const [values, setValues] = useState<ParamMap>(() => ({ ...preset.defaults }));
  const [tab, setTab] = useState<"controls" | "code">("controls");
  const [codeText, setCodeText] = useState<string>(() =>
    preset.buildCode(preset.defaults),
  );
  const [codeDirty, setCodeDirty] = useState(false);

  const [phase, setPhase] = useState<"idle" | "loading" | "running" | "error">(
    "idle",
  );
  const [statusMsg, setStatusMsg] = useState<string>("Initializing runtime…");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [consoleLines, setConsoleLines] = useState<ConsoleLine[]>([]);
  const [copied, setCopied] = useState(false);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const pyodideRef = useRef<PyodideHandle | null>(null);
  const lineIdRef = useRef(0);
  const launchIdRef = useRef(0);

  const appendOutput = useCallback((text: string, isError: boolean) => {
    lineIdRef.current += 1;
    const id = lineIdRef.current;
    setConsoleLines((prev) => [...prev.slice(-79), { id, text, isError }]);
  }, []);

  const launchPreset = useCallback(
    async (nextPreset = preset, nextValues = values, sourceOverride?: string) => {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const myLaunch = ++launchIdRef.current;
      setPhase("loading");
      setErrorMsg(null);
      try {
        const pyodide = await ensurePyodide(
          canvas,
          (msg) => {
            if (launchIdRef.current === myLaunch) setStatusMsg(msg);
          },
          appendOutput,
        );
        if (launchIdRef.current !== myLaunch) return;
        pyodideRef.current = pyodide;
        const [w, h] = nextPreset.canvasSize;
        const source = sourceOverride ?? nextPreset.buildCode(nextValues);
        setStatusMsg("Starting demo loop…");
        await runPlaygroundCode(pyodide, canvas, w, h, nextValues, source);
        if (launchIdRef.current === myLaunch) {
          setPhase("running");
        }
      } catch (err) {
        if (launchIdRef.current !== myLaunch) return;
        const msg = err instanceof Error ? err.message : String(err);
        setErrorMsg(msg);
        setPhase("error");
      }
    },
    [appendOutput, preset, values],
  );

  // Reset state & start demo whenever preset changes
  useEffect(() => {
    const fresh = { ...preset.defaults };
    setValues(fresh);
    setCodeDirty(false);
    setCodeText(preset.buildCode(fresh));
    setConsoleLines([]);
    void launchPreset(preset, fresh);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [preset.id]);

  // Stop background Python task when leaving /playground
  useEffect(() => {
    return () => {
      launchIdRef.current += 1;
      void stopPlayground(pyodideRef.current);
    };
  }, []);

  const updateParam = (key: string, val: ParamValue) => {
    const next = { ...values, [key]: val };
    setValues(next);
    if (!codeDirty) {
      setCodeText(preset.buildCode(next));
    }
    if (pyodideRef.current) {
      void syncParams(pyodideRef.current, next);
    }
  };

  const triggerAction = (actionId: string) => {
    if (pyodideRef.current) {
      void pushAction(pyodideRef.current, actionId);
    }
  };

  const resetDefaults = () => {
    const fresh = { ...preset.defaults };
    setValues(fresh);
    setCodeDirty(false);
    const freshCode = preset.buildCode(fresh);
    setCodeText(freshCode);
    if (pyodideRef.current) {
      void syncParams(pyodideRef.current, fresh);
      if (codeDirty) {
        void launchPreset(preset, fresh, freshCode);
      }
    }
  };

  const handleRunEditedCode = () => {
    setConsoleLines([]);
    void launchPreset(preset, values, codeText);
  };

  const handlePointer = (
    e: React.PointerEvent<HTMLCanvasElement>,
    inside: boolean,
  ) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;
    const [w, h] = preset.canvasSize;
    const x = ((e.clientX - rect.left) / rect.width) * w;
    const y = ((e.clientY - rect.top) / rect.height) * h;
    setMousePos(pyodideRef.current, x, y, inside);
  };

  const copyCode = async () => {
    try {
      await navigator.clipboard.writeText(codeText);
      setCopied(true);
      setTimeout(() => setCopied(false), 1400);
    } catch {
      // clipboard unavailable
    }
  };

  const [cw, ch] = preset.canvasSize;

  return (
    <main className="max-w-6xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-ink">
            Interactive Playground
          </h1>
          <p className="mt-1 text-sm text-muted">
            Live <code className="inline-code">pygkit</code> running on real{" "}
            <code className="inline-code">pygame-ce</code> in WebAssembly. Tune
            parameters from the side panel or edit the Python directly.
          </p>
        </div>
        <Link
          to={preset.guideTo}
          className="rounded-md border border-border bg-surface px-3 py-1.5 font-mono text-xs text-cyan hover:border-cyan/60"
        >
          Read {preset.extra} guide →
        </Link>
      </div>

      <PageMeta
        kind="Recipe"
        requires={`pygkit[${preset.extra}] · Pyodide ${PYODIDE_VERSION} · pygame-ce ${PYGAME_CE_PIN}`}
        since="2.3.0"
      />

      <div className="mb-5 flex flex-wrap items-center gap-3">
        <label className="flex items-center gap-2 text-xs text-muted">
          <span className="font-mono uppercase tracking-wider">Demo:</span>
          <select
            value={preset.id}
            onChange={(e) => setSearchParams({ demo: e.target.value })}
            className="rounded-md border border-border-strong bg-surface px-3 py-1.5 font-mono text-xs text-ink focus:border-cyan focus:outline-none"
          >
            {PLAYGROUND_PRESETS.map((item) => (
              <option key={item.id} value={item.id}>
                {item.title} ({item.extra})
              </option>
            ))}
          </select>
        </label>

        <button
          type="button"
          onClick={() => void launchPreset(preset, values, codeDirty ? codeText : undefined)}
          className="rounded-md border border-border bg-surface px-3 py-1.5 font-mono text-xs text-ink hover:border-cyan/60"
        >
          Restart
        </button>

        <button
          type="button"
          onClick={() => {
            launchIdRef.current += 1;
            void stopPlayground(pyodideRef.current);
            setPhase("idle");
            setStatusMsg("Stopped.");
          }}
          className="rounded-md border border-border bg-surface px-3 py-1.5 font-mono text-xs text-muted hover:border-coral/60 hover:text-coral"
        >
          Stop
        </button>

        <span className="ml-auto rounded border border-amber/40 bg-amber/10 px-2.5 py-1 font-mono text-[11px] text-amber">
          Experimental · Pyodide {PYODIDE_VERSION}
        </span>
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_22rem]">
        {/* Left: Canvas Stage + Console */}
        <div className="space-y-4">
          <div className="doc-card overflow-hidden">
            <div className="flex items-center justify-between border-b border-border bg-elevated px-3.5 py-2 text-xs">
              <span className="font-medium text-ink">{preset.title}</span>
              <span className="font-mono text-[11px] text-muted">
                {cw}×{ch} · move mouse over canvas
              </span>
            </div>

            <div className="relative flex items-center justify-center bg-[#070a0e]">
              <canvas
                id="pygame-canvas"
                ref={canvasRef}
                width={cw}
                height={ch}
                onPointerMove={(e) => handlePointer(e, true)}
                onPointerEnter={(e) => handlePointer(e, true)}
                onPointerLeave={(e) => handlePointer(e, false)}
                className="block h-auto w-full cursor-crosshair"
                style={{ aspectRatio: `${cw} / ${ch}` }}
              />

              {phase !== "running" && (
                <div className="absolute inset-0 flex flex-col items-center justify-center bg-obsidian/80 p-6 text-center backdrop-blur-xs">
                  {phase === "error" ? (
                    <>
                      <img
                        src={preset.staticImage}
                        alt={preset.title}
                        className="mb-3 max-h-52 rounded border border-border object-contain"
                      />
                      <div className="font-mono text-xs text-coral">
                        Pyodide runtime failed: {errorMsg}
                      </div>
                      <button
                        type="button"
                        onClick={() => void launchPreset(preset, values)}
                        className="mt-3 rounded-md bg-cyan px-3.5 py-1.5 font-mono text-xs font-semibold text-obsidian"
                      >
                        Retry Pyodide
                      </button>
                    </>
                  ) : (
                    <>
                      <div className="mb-2 h-5 w-5 animate-spin rounded-full border-2 border-cyan border-t-transparent" />
                      <div className="font-mono text-xs text-ink">
                        {statusMsg}
                      </div>
                      <div className="mt-1 text-[11px] text-muted">
                        First boot downloads Pyodide {PYODIDE_VERSION} +{" "}
                        pygame-ce {PYGAME_CE_PIN}
                      </div>
                    </>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="doc-card overflow-hidden">
            <div className="flex items-center justify-between border-b border-border bg-elevated px-3.5 py-1.5">
              <span className="font-mono text-[11px] uppercase tracking-wider text-muted">
                Python Console
              </span>
              <button
                type="button"
                onClick={() => setConsoleLines([])}
                className="font-mono text-[11px] text-muted hover:text-ink"
              >
                Clear
              </button>
            </div>
            <div className="max-h-36 min-h-[3.5rem] overflow-y-auto bg-[#090d12] p-3 font-mono text-xs leading-relaxed">
              {consoleLines.length === 0 ? (
                <span className="text-muted/70">
                  stdout and Python tracebacks appear here.
                </span>
              ) : (
                consoleLines.map((line) => (
                  <div
                    key={line.id}
                    className={line.isError ? "text-coral" : "text-ink/85"}
                  >
                    {line.text}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Right: Side Workbench (Controls | Code) */}
        <aside className="doc-card flex flex-col overflow-hidden">
          <div className="flex border-b border-border bg-elevated">
            <button
              type="button"
              onClick={() => setTab("controls")}
              className={`flex-1 py-2.5 font-mono text-xs font-medium transition-colors ${
                tab === "controls"
                  ? "border-b-2 border-cyan bg-surface text-cyan"
                  : "text-muted hover:text-ink"
              }`}
            >
              Controls
            </button>
            <button
              type="button"
              onClick={() => setTab("code")}
              className={`flex-1 py-2.5 font-mono text-xs font-medium transition-colors ${
                tab === "code"
                  ? "border-b-2 border-cyan bg-surface text-cyan"
                  : "text-muted hover:text-ink"
              }`}
            >
              Code {codeDirty ? "•" : ""}
            </button>
          </div>

          {tab === "controls" ? (
            <div className="flex flex-1 flex-col p-4">
              <p className="mb-4 text-xs leading-relaxed text-muted">
                {preset.subtitle}
              </p>

              {codeDirty && (
                <div className="mb-4 rounded-md border border-amber/40 bg-amber/10 p-2.5 text-xs text-amber">
                  Running custom code edits. Click{" "}
                  <button
                    type="button"
                    onClick={resetDefaults}
                    className="underline"
                  >
                    Reset to preset
                  </button>{" "}
                  to re-bind sliders.
                </div>
              )}

              <div className="space-y-4">
                {preset.controls.map((ctrl) => (
                  <ControlField
                    key={ctrl.type === "action" ? ctrl.action : ctrl.key}
                    ctrl={ctrl}
                    value={ctrl.type === "action" ? undefined : values[ctrl.key]}
                    onChange={(v) => {
                      if (ctrl.type !== "action") updateParam(ctrl.key, v);
                    }}
                    onAction={() => {
                      if (ctrl.type === "action") triggerAction(ctrl.action);
                    }}
                  />
                ))}
              </div>

              <div className="mt-auto pt-5">
                <button
                  type="button"
                  onClick={resetDefaults}
                  className="w-full rounded-md border border-border bg-elevated py-2 font-mono text-xs text-muted hover:border-border-strong hover:text-ink"
                >
                  Reset defaults
                </button>
              </div>
            </div>
          ) : (
            <div className="flex flex-1 flex-col p-3">
              <div className="mb-2 flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-muted">
                  playground.py
                </span>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    onClick={copyCode}
                    className="rounded border border-border bg-elevated px-2 py-1 font-mono text-[11px] text-muted hover:text-ink"
                  >
                    {copied ? "Copied" : "Copy"}
                  </button>
                  <button
                    type="button"
                    onClick={handleRunEditedCode}
                    className="rounded bg-cyan px-2.5 py-1 font-mono text-[11px] font-semibold text-obsidian hover:opacity-90"
                  >
                    Run Code
                  </button>
                </div>
              </div>
              <textarea
                value={codeText}
                onChange={(e) => {
                  setCodeText(e.target.value);
                  setCodeDirty(true);
                }}
                spellCheck={false}
                className="min-h-[26rem] flex-1 resize-y rounded-md border border-border bg-[#090d12] p-3 font-mono text-xs leading-relaxed text-ink focus:border-cyan focus:outline-none"
              />
            </div>
          )}
        </aside>
      </div>

      <Callout kind="note" title="About this playground">
        Runs unmodified <code className="inline-code">pygkit</code> 2.3.0 inside
        Pyodide {PYODIDE_VERSION} (<code className="inline-code">pygame-ce</code>{" "}
        {PYGAME_CE_PIN})—no JavaScript canvas reimplementation. Audio demos stay
        docs-only because browser audio requires user-gesture mixer setup.
      </Callout>
    </main>
  );
}

function ControlField({
  ctrl,
  value,
  onChange,
  onAction,
}: {
  ctrl: ControlDef;
  value: ParamValue | undefined;
  onChange: (v: ParamValue) => void;
  onAction: () => void;
}) {
  if (ctrl.type === "action") {
    return (
      <button
        type="button"
        onClick={onAction}
        className="w-full rounded-md border border-cyan/40 bg-cyan/10 py-1.5 font-mono text-xs font-medium text-cyan transition-colors hover:bg-cyan/20"
      >
        {ctrl.label}
      </button>
    );
  }

  if (ctrl.type === "toggle") {
    const checked = Boolean(value);
    return (
      <label className="flex cursor-pointer items-center justify-between gap-2 text-xs">
        <span className="font-mono text-ink/90">{ctrl.label}</span>
        <input
          type="checkbox"
          checked={checked}
          onChange={(e) => onChange(e.target.checked)}
          className="h-4 w-4 accent-cyan"
        />
      </label>
    );
  }

  if (ctrl.type === "select") {
    return (
      <label className="block text-xs">
        <span className="mb-1 block font-mono text-ink/90">{ctrl.label}</span>
        <select
          value={String(value ?? "")}
          onChange={(e) => onChange(e.target.value)}
          className="w-full rounded-md border border-border bg-elevated px-2.5 py-1.5 font-mono text-xs text-ink focus:border-cyan focus:outline-none"
        >
          {ctrl.options.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </label>
    );
  }

  if (ctrl.type === "color") {
    return (
      <label className="flex items-center justify-between gap-2 text-xs">
        <span className="font-mono text-ink/90">{ctrl.label}</span>
        <div className="flex items-center gap-2">
          <span className="font-mono text-[11px] text-muted">
            {String(value)}
          </span>
          <input
            type="color"
            value={String(value ?? "#78dcff")}
            onChange={(e) => onChange(e.target.value)}
            className="h-7 w-10 cursor-pointer rounded border border-border bg-elevated"
          />
        </div>
      </label>
    );
  }

  const num = Number(value ?? ctrl.min);
  return (
    <label className="block text-xs">
      <div className="mb-1 flex items-center justify-between">
        <span className="font-mono text-ink/90">{ctrl.label}</span>
        <span className="font-mono text-[11px] text-cyan">
          {Number.isInteger(ctrl.step) ? num : num.toFixed(2)}
          {ctrl.unit ?? ""}
        </span>
      </div>
      <input
        type="range"
        min={ctrl.min}
        max={ctrl.max}
        step={ctrl.step}
        value={num}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full accent-cyan"
      />
    </label>
  );
}
