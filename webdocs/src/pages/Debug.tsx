import { Link } from "react-router-dom";
import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import SectionPills from "../components/SectionPills";
import SymptomTable from "../components/SymptomTable";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "setup", label: "Setup" },
  { id: "config", label: "DebugConfig" },
  { id: "watches", label: "Lazy watches" },
  { id: "world-space", label: "Shapes & world space" },
  { id: "logging", label: "Logging & events" },
  { id: "controls", label: "F3 / F4 / F5 & render order" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "config", label: "Config" },
  { id: "watches", label: "Watches" },
  { id: "world-space", label: "Shapes" },
  { id: "logging", label: "Logging" },
  { id: "controls", label: "F3/F4/F5" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Debug() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Inspect watches, hitboxes, and coalesced logs
      </h1>
      <p className="mt-2 text-base text-muted">
        Lazily loaded <code className="inline-code">Debug</code> session with
        coalesced <code className="inline-code">logfmt</code> /{" "}
        <code className="inline-code">jsonl</code> logs, lazy HUD watches, and
        a deferred draw queue flushed once before{" "}
        <code className="inline-code">pygame.display.flip()</code>.
      </p>
      <PageMeta kind="Guide" requires="pygkit[debug]" since="2.3.0" />
      <SectionPills items={JUMPS} />

      <h2 id="setup" className="doc-h2">
        Setup
      </h2>
      <CodeBlock
        scope="fragment"
        title="debug_setup.py"
        code={`import pygame
from pygkit.debug import Debug

debug = Debug(file="debug.log", coalesce="session")
debug.set_camera(camera)          # enables space="world"
debug.watch("player/pos", lambda: (hero.x, hero.y))

while running:
    for event in pygame.event.get():
        debug.handle_event(event)  # F3 HUD, F4 logs, F5 shapes
        ...
    debug.rect(hero.hitbox, color="red", space="world")
    debug.render(screen)           # last call before display.flip()
    pygame.display.flip()`}
      />

      <h2 id="config" className="doc-h2">
        DebugConfig
      </h2>
      <p className="doc-p">
        Pass a <code className="inline-code">DebugConfig</code> as{" "}
        <code className="inline-code">config=</code>, or pass the same fields as
        keyword options. Do not pass both in one call.
      </p>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Field</th>
              <th>Default</th>
              <th>Effect</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">enabled</td>
              <td className="font-mono text-xs">True</td>
              <td>Opens the log sink and enables capture on construction.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">level</td>
              <td className="font-mono text-xs">"debug"</td>
              <td>Minimum level written: debug, info, warning, error, critical.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">file / file_format</td>
              <td className="font-mono text-xs">None / "logfmt"</td>
              <td>
                Optional log file. <code className="inline-code">"jsonl"</code>{" "}
                writes one JSON object per line.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">console</td>
              <td className="font-mono text-xs">False</td>
              <td>Echo entries to the terminal as well.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">capture</td>
              <td className="font-mono text-xs">"pygkit"</td>
              <td>
                Logger name bridged into Debug; <code className="inline-code">None</code>{" "}
                disables the logging bridge.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">coalesce / coalesce_window</td>
              <td className="font-mono text-xs">"session" / 5.0</td>
              <td>
                Group repeated entries by key: <code className="inline-code">"none"</code>,{" "}
                <code className="inline-code">"session"</code>, or{" "}
                <code className="inline-code">"window"</code> seconds.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">hud_visible / hud_position</td>
              <td className="font-mono text-xs">True / (8, 8)</td>
              <td>Initial HUD visibility and screen position.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">hotkeys</td>
              <td className="font-mono text-xs">True</td>
              <td>Enables F3/F4/F5 handling in <code className="inline-code">handle_event</code>.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">show_shapes / max_primitives</td>
              <td className="font-mono text-xs">True / 8192</td>
              <td>
                Draw queued primitives and cap the per-frame queue.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">log_visible / log_tail</td>
              <td className="font-mono text-xs">False / 8</td>
              <td>Show the on-screen log panel and how many tail lines to draw.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">flush_interval</td>
              <td className="font-mono text-xs">1.0</td>
              <td>Seconds between file flushes.</td>
            </tr>
          </tbody>
        </table>
      </div>
      <CodeBlock
        scope="fragment"
        title="debug_config.py"
        code={`from pygkit.debug import Debug, DebugConfig

debug = Debug(
    config=DebugConfig(
        file="debug.jsonl",
        file_format="jsonl",
        console=True,
        coalesce="window",
        coalesce_window=2.0,
        hud_visible=False,
        hotkeys=True,
    )
)`}
      />

      <h2 id="watches" className="doc-h2">
        Lazy watches
      </h2>
      <p className="doc-p">
        Pass callables to <code className="inline-code">debug.watch(name, provider)</code>.
        Callables are evaluated only when logging is enabled or the HUD is
        visible, keeping disabled frames cheap. Remove entries with{" "}
        <code className="inline-code">unwatch(name)</code> or{" "}
        <code className="inline-code">clear_watches()</code>.
      </p>

      <h2 id="world-space" className="doc-h2">
        Shapes &amp; world space
      </h2>
      <p className="doc-p">
        Queue <code className="inline-code">rect</code>,{" "}
        <code className="inline-code">line</code>,{" "}
        <code className="inline-code">circle</code>,{" "}
        <code className="inline-code">polygon</code>,{" "}
        <code className="inline-code">point</code>, and{" "}
        <code className="inline-code">label</code> calls anywhere during update
        or render. Pass <code className="inline-code">space="world"</code> after
        registering <code className="inline-code">set_camera(camera)</code> or{" "}
        <code className="inline-code">set_world_transform(...)</code> so world
        hitboxes line up on screen.
      </p>

      <h2 id="logging" className="doc-h2">
        Logging &amp; events
      </h2>
      <p className="doc-p">
        Use <code className="inline-code">debug.log(...)</code>,{" "}
        <code className="inline-code">info()</code>,{" "}
        <code className="inline-code">warning()</code>,{" "}
        <code className="inline-code">error()</code>, and{" "}
        <code className="inline-code">event(...)</code>. Repeated entries
        coalesce with counts in the file and on-screen log panel; pass{" "}
        <code className="inline-code">key=</code> to group the same event across
        call sites. Set <code className="inline-code">file_format="jsonl"</code>{" "}
        for one JSON object per line, or wire{" "}
        <code className="inline-code">install_excepthook()</code> and{" "}
        <code className="inline-code">capture_logging()</code>.
      </p>
      <p className="doc-p">
        For structured entries use{" "}
        <code className="inline-code">
          debug.event("enemy_hit", level="info", key="combat", damage=12)
        </code>
        . Coalesced results are exposed as{" "}
        <code className="inline-code">DebugEntry</code> objects on{" "}
        <code className="inline-code">debug.entries</code>, including the repeat{" "}
        <code className="inline-code">count</code>.
      </p>

      <h2 id="controls" className="doc-h2">
        F3 / F4 / F5 &amp; render order
      </h2>
      <Callout kind="danger" title="Call debug.render(screen) last before flip()">
        Render <code className="inline-code">debug.render(screen)</code> on the
        final presentation surface (after scene scaling, lighting, and UI) right
        before <code className="inline-code">pygame.display.flip()</code> so the
        HUD is never scaled or covered by game layers.
      </Callout>
      <ul className="my-3 list-disc space-y-1.5 pl-5 text-[15px] text-ink/90">
        <li><code className="inline-code">F3</code> — toggle HUD &amp; watches</li>
        <li><code className="inline-code">F4</code> — toggle on-screen log panel</li>
        <li><code className="inline-code">F5</code> — toggle queued debug shapes</li>
      </ul>

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "HUD or shapes not visible",
            cause: "debug.render(screen) not called, or drawn before scene/UI overwrites it",
            fix: "Call debug.render(screen) once immediately before pygame.display.flip().",
          },
          {
            symptom: "Overlay text is blurry or tiny",
            cause: "debug.render() called on a low-res offscreen scene surface before scaling",
            fix: "Render debug onto the final window surface after scaling or letterboxing.",
          },
          {
            symptom: "F3/F4/F5 keys do nothing",
            cause: "debug.handle_event(event) missing from event loop, or hotkeys=False",
            fix: "Forward every Pygame event to debug.handle_event(event).",
          },
          {
            symptom: "World-space hitboxes draw at wrong coordinates",
            cause: "space='world' used without set_camera() or set_world_transform()",
            fix: "Register your Camera2D via debug.set_camera(camera).",
          },
        ]}
      />

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run debug demo"
        code={`python examples/debug_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        See <Link to="/api#debug" className="text-cyan hover:underline">API Index</Link>{" "}
        for all exported debug symbols.
      </p>
    </DocPage>
  );
}
