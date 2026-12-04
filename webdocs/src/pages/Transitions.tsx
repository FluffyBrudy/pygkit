import { Link } from "react-router-dom";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import SectionPills from "../components/SectionPills";
import SymptomTable from "../components/SymptomTable";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "at-a-glance", label: "At a glance" },
  { id: "setup", label: "Smallest working setup" },
  { id: "classes", label: "Available transitions" },
  { id: "recipe", label: "Scene-change recipe" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "classes", label: "Transitions" },
  { id: "recipe", label: "Scene-change recipe" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Transitions() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Fade, flash, wipe, and shake between scenes
      </h1>
      <p className="mt-2 text-base text-muted">
        Run two-phase out/in scene transitions with{" "}
        <code className="inline-code">TransitionRunner</code> or drive single
        effects like <code className="inline-code">Flash</code> and{" "}
        <code className="inline-code">Shake</code> directly.
      </p>
      <PageMeta
        kind="Guide"
        requires="pygkit[transitions]"
        since="2.3.0"
        demo={{ label: "transitions_demo.py", to: "/examples#transitions" }}
      />
      <SectionPills items={JUMPS} />

      <h2 id="at-a-glance" className="doc-h2">
        At a glance
      </h2>
      <figure className="doc-card my-4 overflow-hidden">
        <img
          src="/images/transitions.png"
          alt="transitions_demo.py mid-transition using IrisIn"
          className="aspect-video w-full bg-obsidian object-contain"
        />
        <figcaption className="px-3 py-2 text-xs text-muted">
          <code className="inline-code">transitions_demo.py</code>: circular{" "}
          <code className="inline-code">IrisIn</code> wipe transitioning out of
          Scene A.
        </figcaption>
      </figure>

      <h2 id="setup" className="doc-h2">
        Smallest working setup
      </h2>
      <CodeBlock
        scope="fragment"
        title="transition_runner.py"
        code={`from pygkit.transitions import FadeFromBlack, FadeToBlack, TransitionRunner

runner = TransitionRunner(FadeToBlack(), FadeFromBlack())
runner.start_out(0.5)

# Per frame:
runner.update(dt)
if runner.done_out:
    swap_to_next_scene()
    runner.start_in(0.5)
runner.render(screen, source=old_scene, target=new_scene)
if runner.done:
    runner.reset()`}
      />

      <h2 id="classes" className="doc-h2">
        Available transitions
      </h2>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Class</th>
              <th>Effect</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">TransitionRunner</td>
              <td>Coordinates an optional <code className="inline-code">fade_out</code> and <code className="inline-code">fade_in</code> via <code className="inline-code">start_out</code>, <code className="inline-code">start_in</code>, <code className="inline-code">done_out</code>, and <code className="inline-code">done</code>.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">FadeToBlack / FadeFromBlack</td>
              <td>Color overlay fade out / fade in.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Crossfade</td>
              <td>Alpha-blends directly from <code className="inline-code">source</code> to <code className="inline-code">target</code>.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Flash</td>
              <td>Quick full-screen colored flash (default 0.15s); also useful with <Link to="/lighting#recipes" className="text-cyan hover:underline">lighting</Link> for lightning.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">IrisIn / IrisOut</td>
              <td>Circular iris close / open wipe.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Slide</td>
              <td>Directional slide (<code className="inline-code">"left"</code>, <code className="inline-code">"right"</code>, <code className="inline-code">"up"</code>, <code className="inline-code">"down"</code>).</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">PixelDissolve</td>
              <td>Blocky pixel grid dissolve (<code className="inline-code">tile_size=8</code>).</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Shake</td>
              <td>Screen offset shake (<code className="inline-code">intensity=8.0</code>).</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="recipe" className="doc-h2">
        Scene-change recipe
      </h2>
      <CodeBlock
        scope="fragment"
        title="recipe_scene_swap.py"
        code={`from pygkit.transitions import IrisIn, IrisOut, TransitionRunner

runner = TransitionRunner(IrisIn(), IrisOut())
transitioning = False

def trigger_level_change():
    global transitioning
    if not transitioning:
        transitioning = True
        runner.start_out(0.6)

# In loop:
if transitioning:
    runner.update(dt)
    if runner.done_out:
        current_scene = next_scene
        runner.start_in(0.6)
    runner.render(screen, current_scene, next_scene)
    if runner.done:
        transitioning = False
        runner.reset()`}
      />

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "Transition stays stuck on frame 0",
            cause: "runner.update(dt) or transition.update(dt) not called",
            fix: "Call update(dt) every frame with dt in seconds before render().",
          },
          {
            symptom: "Screen flashes or shows wrong scene",
            cause: "source and target surfaces swapped too early or wrong surface passed",
            fix: "Swap scenes only when runner.done_out becomes True, right before start_in().",
          },
          {
            symptom: "Render shows blank black frame",
            cause: "render() called before update(), or source/target surface omitted",
            fix: "Pass source= during out phase and target= during in phase.",
          },
          {
            symptom: "Transition restarts mid-fade",
            cause: "Duplicate start_out() / start() calls while active",
            fix: "Guard trigger input with an active transitioning flag.",
          },
        ]}
      />

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run transitions demo"
        code={`python examples/transitions_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        Controls: <code className="inline-code">SPACE</code> trigger,{" "}
        <code className="inline-code">LEFT/RIGHT</code> switch transition type.
        See <Link to="/api#transitions" className="text-cyan hover:underline">API Index</Link>.
      </p>
    </DocPage>
  );
}
