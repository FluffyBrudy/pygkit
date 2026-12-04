import { Link } from "react-router-dom";
import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import SectionPills from "../components/SectionPills";
import SymptomTable from "../components/SymptomTable";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "signals", label: "Signals & SignalBus" },
  { id: "timers", label: "Timer" },
  { id: "easing", label: "Interpolation & easing" },
  { id: "text", label: "Text helpers" },
  { id: "protocols", label: "Protocols & diagnostics" },
  { id: "recipe", label: "Signal + timer recipe" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "signals", label: "Signals" },
  { id: "timers", label: "Timer" },
  { id: "easing", label: "Easing" },
  { id: "text", label: "Text" },
  { id: "recipe", label: "Recipe" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Core() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Signals, timers, easing, and text helpers
      </h1>
      <p className="mt-2 text-base text-muted">
        Core utilities import eagerly on <code className="inline-code">import pygkit</code>{" "}
        so game events, cooldown timers, easing curves, and outlined text work
        even on a minimal install.
      </p>
      <PageMeta kind="Guide" requires="pip install pygkit (core)" since="2.3.0" />
      <SectionPills items={JUMPS} />

      <h2 id="signals" className="doc-h2">
        Signals &amp; SignalBus
      </h2>
      <p className="doc-p">
        Use <code className="inline-code">Signal</code> directly on objects (or
        the <code className="inline-code">signal</code> descriptor per
        instance), or share named channels through{" "}
        <code className="inline-code">SignalBus</code>.{" "}
        <code className="inline-code">emit()</code> delivers to connected
        callbacks; <code className="inline-code">emit_strict()</code> checks
        argument signatures strictly.
      </p>

      <h2 id="timers" className="doc-h2">
        Timer
      </h2>
      <p className="doc-p">
        <code className="inline-code">Timer(duration, *, loop=False, paused=False, timescale=1.0, start_finished=False)</code>{" "}
        tracks elapsed time in <strong>seconds</strong>. Call{" "}
        <code className="inline-code">timer.update(dt)</code> every frame; it
        returns <code className="inline-code">True</code> when finished (or on
        each loop wrap). Inspect{" "}
        <code className="inline-code">reached()</code>,{" "}
        <code className="inline-code">ratio()</code>,{" "}
        <code className="inline-code">remaining()</code>, and call{" "}
        <code className="inline-code">reset()</code>,{" "}
        <code className="inline-code">pause()</code>, or{" "}
        <code className="inline-code">resume()</code>.
      </p>

      <Callout kind="warn" title="Timer.update(dt) expects seconds">
        Like <code className="inline-code">AnimationPlayer</code> and{" "}
        <code className="inline-code">LightGroup</code>, pass{" "}
        <code className="inline-code">clock.tick(60) / 1000.0</code>, not raw
        milliseconds.
      </Callout>

      <h2 id="easing" className="doc-h2">
        Interpolation &amp; easing
      </h2>
      <p className="doc-p">
        Includes <code className="inline-code">lerp(a, b, t)</code>,{" "}
        <code className="inline-code">smoothstep(t)</code>,{" "}
        <code className="inline-code">ease_in(t)</code>,{" "}
        <code className="inline-code">ease_out(t)</code>,{" "}
        <code className="inline-code">ease_in_out(t)</code>, and{" "}
        <code className="inline-code">SimpleInterpolation(value=1.0, speed=6.0)</code>{" "}
        (<code className="inline-code">set(target)</code>,{" "}
        <code className="inline-code">update(dt)</code>,{" "}
        <code className="inline-code">finished</code>).
      </p>

      <h2 id="text" className="doc-h2">
        Text helpers
      </h2>
      <p className="doc-p">
        Render crisp HUD text without manual surface padding:{" "}
        <code className="inline-code">load_font</code>,{" "}
        <code className="inline-code">outline</code>,{" "}
        <code className="inline-code">shadow</code>,{" "}
        <code className="inline-code">wrap</code>,{" "}
        <code className="inline-code">render_multiline</code>, and{" "}
        <code className="inline-code">fit</code>.
      </p>

      <h2 id="protocols" className="doc-h2">
        Protocols &amp; diagnostics
      </h2>
      <p className="doc-p">
        Typing protocols (<code className="inline-code">Renderable</code>,{" "}
        <code className="inline-code">UIElement</code>,{" "}
        <code className="inline-code">Drawable</code>,{" "}
        <code className="inline-code">Updateable</code>,{" "}
        <code className="inline-code">Clickable</code>,{" "}
        <code className="inline-code">Widget</code>) and deferred evaluation
        helpers (<code className="inline-code">Lazy</code>,{" "}
        <code className="inline-code">lazy</code>,{" "}
        <code className="inline-code">resolve</code>,{" "}
        <code className="inline-code">safe_repr</code>,{" "}
        <code className="inline-code">safe_str</code>) are exported at top
        level.
      </p>

      <h2 id="recipe" className="doc-h2">
        Signal + timer recipe
      </h2>
      <CodeBlock
        scope="fragment"
        title="core_signal_timer.py"
        code={`from pygkit import Signal, SimpleInterpolation, Timer

on_spawn = Signal("spawn")
on_spawn.connect(lambda wave: print(f"Wave {wave} started"))

wave = 1
spawn_timer = Timer(2.0, loop=True)
hp_smooth = SimpleInterpolation(value=1.0, speed=5.0)
hp_smooth.set(0.5)

# Per frame:
if spawn_timer.update(dt):
    on_spawn.emit(wave)
    wave += 1
hp_smooth.update(dt)`}
      />

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "Timer finishes on the first frame",
            cause: "dt passed in milliseconds instead of seconds",
            fix: "Divide clock.tick(60) by 1000.0 before calling timer.update(dt).",
          },
          {
            symptom: "Timer never advances",
            cause: "update(dt) not called or timer.paused is True",
            fix: "Call timer.update(dt) each frame and call resume() if paused.",
          },
          {
            symptom: "SimpleInterpolation snaps or never moves",
            cause: "set(target) not called, or update(dt) omitted",
            fix: "Call set(new_target) when value changes and update(dt) every frame.",
          },
          {
            symptom: "emit_strict() raises TypeError",
            cause: "Connected callback signature does not match emitted arguments",
            fix: "Align listener parameters with emit_strict() args or use emit().",
          },
        ]}
      />

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run core demos"
        code={`python examples/signals_demo.py
python examples/timer_demo.py
python examples/easing_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        See <Link to="/api#core" className="text-cyan hover:underline">API Index</Link>{" "}
        for all exported core symbols.
      </p>
    </DocPage>
  );
}
