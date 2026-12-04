import { Link } from "react-router-dom";
import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import SectionPills from "../components/SectionPills";
import SymptomTable from "../components/SymptomTable";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "at-a-glance", label: "At a glance" },
  { id: "setup", label: "Smallest working setup" },
  { id: "configure", label: "Configure" },
  { id: "update", label: "Update & playback" },
  { id: "recipe", label: "Idle / run / attack recipe" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "configure", label: "Configure" },
  { id: "update", label: "Update" },
  { id: "recipe", label: "Recipe" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Animation() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Animate characters across mixed spritesheets
      </h1>
      <p className="mt-2 text-base text-muted">
        One <code className="inline-code">AnimationPlayer</code> manages
        multiple named states where each state owns its own{" "}
        <code className="inline-code">AnimationSheet</code>—even when cell sizes
        and grid dimensions differ.
      </p>
      <PageMeta
        kind="Guide"
        requires="pygkit[animation]"
        since="2.3.0"
        demo={{ label: "animation_demo.py", to: "/examples#animation" }}
      />
      <SectionPills items={JUMPS} />

      <h2 id="at-a-glance" className="doc-h2">
        At a glance
      </h2>
      <figure className="doc-card my-4 overflow-hidden">
        <img
          src="/images/animation.png"
          alt="animation_demo.py switching between 32px idle sheet and 48px run sheet"
          className="aspect-video w-full bg-obsidian object-contain"
        />
        <figcaption className="px-3 py-2 text-xs text-muted">
          <code className="inline-code">animation_demo.py</code>: one player
          switching between a 32x32 idle sheet and a 48x48 run sheet anchored at{" "}
          <code className="inline-code">midbottom</code>.
        </figcaption>
      </figure>

      <h2 id="setup" className="doc-h2">
        Smallest working setup
      </h2>
      <CodeBlock
        scope="fragment"
        title="animation_setup.py"
        code={`from pygkit.animation import AnimationPlayer, AnimationSheet

player = AnimationPlayer(fps=8, loop=True)
player.play("idle", AnimationSheet.load("idle_sheet.png", rows=1, cols=4))
player.play("run", AnimationSheet.load("run_sheet.png", rows=1, cols=6), fps=14)
player.play("idle")

# Per frame:
player.update(dt)  # dt in seconds
img = player.image
if img is not None:
    screen.blit(img, img.get_rect(midbottom=(x, ground_y)))`}
      />

      <h2 id="configure" className="doc-h2">
        Configure
      </h2>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Symbol / Method</th>
              <th>Parameters</th>
              <th>Notes</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">AnimationPlayer</td>
              <td className="font-mono text-xs">(fps=10.0, loop=False, on_finish=None)</td>
              <td>Default playback settings used when a state does not override them.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">AnimationSheet</td>
              <td className="font-mono text-xs">
                (image, rows=1, cols=1, pattern=None, scale=1.0, start_row=0,
                start_col=0, sheet_rows=None, sheet_cols=None)
              </td>
              <td>
                Accepts a file path, <code className="inline-code">pygame.Surface</code>,
                or directory of frame images.{" "}
                <code className="inline-code">AnimationSheet.load(...)</code> and{" "}
                <code className="inline-code">AnimationSheet.from_directory(...)</code>{" "}
                are explicit classmethods.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">play</td>
              <td className="font-mono text-xs">
                (name, sheet=None, *, fps=None, loop=None, on_finish=..., restart=False)
              </td>
              <td>
                Registers <code className="inline-code">name</code> on first use
                (requires <code className="inline-code">sheet</code>). Re-calling{" "}
                <code className="inline-code">play(current_state)</code> keeps
                the current frame unless <code className="inline-code">restart=True</code>.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">pack_spritesheet</td>
              <td className="font-mono text-xs">
                Packing helper with <code className="inline-code">PackOptions</code>
              </td>
              <td>Packs loose frames into a grid spritesheet.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="update" className="doc-h2">
        Update &amp; playback
      </h2>
      <Callout kind="warn" title="AnimationPlayer.update(dt) expects seconds">
        Pass <code className="inline-code">dt = clock.tick(60) / 1000.0</code>,
        not raw milliseconds. Passing milliseconds skips through entire
        animations in one frame.
      </Callout>
      <p className="doc-p">
        Read <code className="inline-code">player.image</code>,{" "}
        <code className="inline-code">player.frame_index</code>,{" "}
        <code className="inline-code">player.finished</code>, and control
        playback with <code className="inline-code">player.pause()</code>,{" "}
        <code className="inline-code">player.resume()</code>, and{" "}
        <code className="inline-code">player.reset()</code>. Anchor mixed cell
        sizes using <code className="inline-code">img.get_rect(midbottom=...)</code>{" "}
        so feet stay planted on the ground line.
      </p>

      <h2 id="recipe" className="doc-h2">
        Idle / run / attack recipe
      </h2>
      <CodeBlock
        scope="fragment"
        title="recipe_states.py"
        code={`from pygkit.animation import AnimationPlayer, AnimationSheet

anim = AnimationPlayer(fps=10, loop=True)
anim.play("idle", AnimationSheet.load("idle.png", rows=1, cols=4))
anim.play("run", AnimationSheet.load("run.png", rows=1, cols=6), fps=14)
anim.play(
    "attack",
    AnimationSheet.from_directory("frames/attack", pattern="*.png"),
    fps=16,
    loop=False,
    on_finish=lambda: anim.play("idle"),
)

anim.play("idle")
# On attack input:
anim.play("attack", restart=True)`}
      />

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "player.image is None",
            cause: "play() was never called after registering states, or no state registered yet",
            fix: "Call player.play(state_name) with a registered state before reading player.image.",
          },
          {
            symptom: "Animation finishes instantly",
            cause: "dt passed in milliseconds instead of seconds",
            fix: "Divide clock.tick(60) by 1000.0 before passing dt to update(dt).",
          },
          {
            symptom: "Frames look cropped or misaligned",
            cause: "Wrong rows or cols passed to AnimationSheet",
            fix: "Match rows and cols to the sheet's cell grid, or use from_directory() for loose files.",
          },
          {
            symptom: "One-shot attack does not replay",
            cause: "play('attack') called while 'attack' is already active without restart=True",
            fix: "Pass restart=True, or switch back to 'idle' via on_finish.",
          },
          {
            symptom: "Sprite floats or sinks when switching states",
            cause: "Blitting top-left across sheets with different heights",
            fix: "Position with img.get_rect(midbottom=(x, ground_y)).",
          },
        ]}
      />

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run animation demo"
        code={`python examples/animation_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        Controls: <code className="inline-code">LEFT/RIGHT</code> switch{" "}
        <code className="inline-code">idle</code> /{" "}
        <code className="inline-code">run</code>,{" "}
        <code className="inline-code">SPACE</code> pause/resume,{" "}
        <code className="inline-code">R</code> reset. See{" "}
        <Link to="/api#animation" className="text-cyan hover:underline">
          API Index
        </Link>
        .
      </p>
    </DocPage>
  );
}
