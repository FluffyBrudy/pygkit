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
  { id: "configure", label: "Configure" },
  { id: "update-render", label: "Update & render order" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "configure", label: "Configure" },
  { id: "update-render", label: "Update & Render" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Parallax() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Scroll parallax backgrounds and follow cameras
      </h1>
      <p className="mt-2 text-base text-muted">
        Pair <code className="inline-code">ParallaxBackground</code> and{" "}
        <code className="inline-code">ParallaxLayer</code> with{" "}
        <code className="inline-code">Camera2D</code> follow, deadzones,
        bounds, and camera shake.
      </p>
      <PageMeta
        kind="Guide"
        requires="pygkit[parallax]"
        since="2.3.0"
        demo={{ label: "grotto_runner.py", to: "/examples#parallax" }}
      />
      <SectionPills items={JUMPS} />

      <h2 id="at-a-glance" className="doc-h2">
        At a glance
      </h2>
      <div className="my-4 grid gap-4 sm:grid-cols-2">
        <figure className="doc-card overflow-hidden">
          <img
            src="/images/parallax-grotto.png"
            alt="grotto_runner.py showing multi-layer parallax scrolling with Camera2D"
            className="aspect-video w-full bg-obsidian object-contain"
          />
          <figcaption className="px-3 py-2 text-xs text-muted">
            <code className="inline-code">parallax/grotto_runner.py</code>:
            4-layer parallax depth driven by <code className="inline-code">Camera2D</code>.
          </figcaption>
        </figure>
        <figure className="doc-card overflow-hidden">
          <img
            src="/images/parallax-factors.png"
            alt="factor_lab.py comparing zero, positive, overdrive, and reverse factors"
            className="aspect-video w-full bg-obsidian object-contain"
          />
          <figcaption className="px-3 py-2 text-xs text-muted">
            <code className="inline-code">parallax/factor_lab.py</code>: zero,
            overdrive (&gt; 1.0), and reverse (&lt; 0) factors with anchors.
          </figcaption>
        </figure>
      </div>

      <h2 id="setup" className="doc-h2">
        Smallest working setup
      </h2>
      <CodeBlock
        scope="fragment"
        title="parallax_setup.py"
        code={`from pygkit.parallax import Camera2D, ParallaxBackground, ParallaxLayer

bg = ParallaxBackground([
    ParallaxLayer(sky_img, factor=0.1, x_mode="tile", y_mode="clamp", anchor="top"),
    ParallaxLayer(hills_img, factor=0.4, x_mode="tile", y_mode="clamp", anchor="bottom"),
    ParallaxLayer(ground_img, factor=1.0, x_mode="tile", y_mode="clamp", anchor="bottom"),
])

cam = Camera2D(800, 600, mode="centered")
cam.lerp_speed = 6.0
cam.follow(player)

# Per frame:
cam.update(dt)
bg.render(screen, *cam.offset)`}
      />

      <h2 id="configure" className="doc-h2">
        Configure
      </h2>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Parameters</th>
              <th>Meaning</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">ParallaxLayer</td>
              <td className="font-mono text-xs">
                (image, factor=0.0, x_mode="tile", y_mode="clamp",
                anchor="bottom", scale=1, offset=(0.0, 0.0))
              </td>
              <td>
                <code className="inline-code">factor</code> can be a scalar or{" "}
                <code className="inline-code">(fx, fy)</code>: <code className="inline-code">0.0</code>{" "}
                pinned, <code className="inline-code">0.1–0.8</code> background
                depth, <code className="inline-code">1.0</code> world speed,{" "}
                <code className="inline-code">&gt; 1.0</code> foreground
                overdrive.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">ParallaxBackground</td>
              <td className="font-mono text-xs">
                (layers=None) · add / remove / render(screen, cam_x, cam_y)
              </td>
              <td>Renders layers in list order using camera coordinates.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Camera2D</td>
              <td className="font-mono text-xs">
                (viewport_width, viewport_height, mode="centered")
              </td>
              <td>
                Follows a target (<code className="inline-code">follow(obj)</code>{" "}
                or <code className="inline-code">follow_at(x, y)</code>),
                supports <code className="inline-code">set_bounds(...)</code>,{" "}
                <code className="inline-code">shake(duration, intensity)</code>,{" "}
                <code className="inline-code">mode="deadzone"</code>, and{" "}
                <code className="inline-code">cam.offset</code>.
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="update-render" className="doc-h2">
        Update &amp; render order
      </h2>
      <ol className="my-3 list-decimal space-y-1.5 pl-5 text-[15px] text-ink/90">
        <li>Move your player or target in world space.</li>
        <li>
          Call <code className="inline-code">cam.update(dt)</code> (seconds).
        </li>
        <li>
          Render <code className="inline-code">bg.render(screen, *cam.offset)</code>{" "}
          before drawing world tiles and sprites.
        </li>
      </ol>

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "Background never moves",
            cause: "Layer factor=0.0, or cam.update(dt) not called",
            fix: "Set non-zero factor (e.g. 0.3) and update the camera with dt each frame.",
          },
          {
            symptom: "Gap or seam when tiling",
            cause: "Image width smaller than seamless pattern or x_mode='clamp'/'once'",
            fix: "Use x_mode='tile' for repeating horizontal layers.",
          },
          {
            symptom: "Foreground/background moves at wrong speed",
            cause: "Layer factor inverted or scaled unexpectedly",
            fix: "Keep distant layers < 1.0, ground at 1.0, foreground > 1.0.",
          },
          {
            symptom: "Camera ignores target",
            cause: "follow() not called, or target lacks .x/.y attributes",
            fix: "Pass an object with .x/.y (or Rect) to cam.follow(), or call cam.follow_at(x, y).",
          },
        ]}
      />

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run parallax demos"
        code={`python examples/parallax/grotto_runner.py
python examples/parallax/factor_lab.py
python examples/parallax/side_runner.py`}
      />
      <p className="doc-p text-sm text-muted">
        See <Link to="/api#parallax" className="text-cyan hover:underline">API Index</Link>{" "}
        for all exported parallax symbols.
      </p>
    </DocPage>
  );
}
