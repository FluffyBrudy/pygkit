import { Link } from "react-router-dom";
import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import PipelineStrip from "../components/PipelineStrip";
import SectionPills from "../components/SectionPills";
import SymptomTable from "../components/SymptomTable";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "at-a-glance", label: "At a glance" },
  { id: "setup", label: "Smallest working setup" },
  { id: "configure", label: "Configure" },
  { id: "render", label: "Lit vs emissive order" },
  { id: "caching", label: "Coordinates, animation & caching" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "api-summary", label: "API summary" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "configure", label: "Configure" },
  { id: "render", label: "Draw order" },
  { id: "caching", label: "Caching & keys" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Effects() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Outline sprites and add outer glow
      </h1>
      <p className="mt-2 text-base text-muted">
        Generate silhouette rims and blurred outer glows from any sprite&apos;s
        alpha mask—including holes and disconnected parts—and cache them per
        sprite.
      </p>
      <PageMeta
        kind="Guide"
        requires="pygkit[effects]"
        since="2.3.0"
        demo={{ label: "effects_outline_demo.py", to: "/examples#effects" }}
      />
      <SectionPills items={JUMPS} />

      <h2 id="at-a-glance" className="doc-h2">
        At a glance
      </h2>
      <figure className="doc-card my-4 overflow-hidden">
        <img
          src="/images/effects-outlines.png"
          alt="effects_outline_demo.py showing emissive cyan player glow and lit chest/powerup outlines"
          className="aspect-video w-full bg-obsidian object-contain"
        />
        <figcaption className="px-3 py-2 text-xs text-muted">
          <code className="inline-code">effects_outline_demo.py</code>: cached
          player buff aura, rarity-colored item glows, and interaction chest rim.
        </figcaption>
      </figure>

      <h2 id="setup" className="doc-h2">
        Smallest working setup
      </h2>
      <CodeBlock
        scope="fragment"
        title="outline_setup.py"
        code={`from pygkit.effects import SpriteOutline

outline = SpriteOutline(
    (120, 220, 255),
    thickness=2,
    glow=4,
    glow_color=(50, 150, 255),
)

# Lit: lighting dims the outline.
outline.draw(scene, player_sprite, player.x, player.y)
lightmap.apply(scene)

# Emissive: outline stays readable in darkness.
lightmap.apply(scene)
outline.draw(scene, player_sprite, player.x, player.y)`}
      />

      <h2 id="configure" className="doc-h2">
        Configure
      </h2>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Symbol / Method</th>
              <th>Signature</th>
              <th>Behavior</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">SpriteOutline</td>
              <td className="font-mono text-xs">
                (color=(255,255,255), thickness=1, *, glow=0, glow_color=None,
                alpha=None, max_cache=16)
              </td>
              <td>
                Cached outline style. <code className="inline-code">glow=0</code>{" "}
                disables the blur pass; <code className="inline-code">glow_color=None</code>{" "}
                reuses rim color.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">draw</td>
              <td className="font-mono text-xs">
                (target, sprite, x, y, *, center=True, key=None, blend=0,
                glow_blend=pygame.BLEND_RGBA_ADD, alpha=None) -&gt; Rect
              </td>
              <td>
                Blits glow then rim. <code className="inline-code">x, y</code>{" "}
                are center coordinates by default; pass{" "}
                <code className="inline-code">center=False</code> for top-left.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">surface / glow_surface</td>
              <td className="font-mono text-xs">
                (sprite, *, key=None) -&gt; Surface | None
              </td>
              <td>
                Returns cached padded surfaces (padded by{" "}
                <code className="inline-code">thickness + glow + 2</code> px per
                side). Do not mutate returned surfaces.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">clear_cache</td>
              <td className="font-mono text-xs">()</td>
              <td>Clears cached rim and glow surfaces.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">outline_surface</td>
              <td className="font-mono text-xs">
                (surface, color=(255,255,255), thickness=1, *, glow=0,
                glow_color=None, alpha=None) -&gt; Surface
              </td>
              <td>One-shot padded outline surface without caching.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">outline_points</td>
              <td className="font-mono text-xs">
                (surface_or_mask, every=1) -&gt; list[tuple[int, int]]
              </td>
              <td>
                Wraps <code className="inline-code">Mask.outline()</code> and
                returns a single contour point list (not holes).
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="render" className="doc-h2">
        Lit vs emissive draw order
      </h2>
      <PipelineStrip
        title="Where outlines sit relative to LightMap"
        steps={[
          {
            step: "1. Scene",
            label: "Draw sprites",
            detail: "Draw world tiles and sprites onto scene.",
            accent: "emerald",
          },
          {
            step: "2. Lit outlines",
            label: "outline.draw(...) [optional]",
            detail: "Draw here so lighting dims the rim with the sprite.",
            accent: "amber",
          },
          {
            step: "3. Lighting",
            label: "clear -> lights -> reveal -> apply",
            detail: "Multiply LightMap onto scene.",
            accent: "cyan",
          },
          {
            step: "4. Emissive + UI",
            label: "outline.draw(...) -> UI",
            detail: "Draw here so buff/hover outlines stay bright in dark areas.",
            accent: "coral",
          },
        ]}
      />

      <h2 id="caching" className="doc-h2">
        Coordinates, animation &amp; caching
      </h2>
      <Callout kind="tip" title="Reused surfaces and animated sprites">
        Cache keys use <code className="inline-code">(id(sprite), key, sprite.get_size())</code>.
        If your animation reuses one <code className="inline-code">Surface</code>{" "}
        in place across frames, pass a frame identifier as{" "}
        <code className="inline-code">key=</code>. If you mutate a surface in
        place without changing <code className="inline-code">key</code>, call{" "}
        <code className="inline-code">outline.clear_cache()</code>.
      </Callout>
      <ul className="my-3 list-disc space-y-1.5 pl-5 text-[15px] text-ink/90">
        <li>
          <code className="inline-code">SpriteOutline.draw()</code> builds rims
          from the alpha mask, so interior holes and disconnected limbs are
          outlined automatically.
        </li>
        <li>
          <code className="inline-code">outline_points()</code> wraps{" "}
          <code className="inline-code">Mask.outline()</code> and returns one
          outer contour only; use it when you specifically need a polygon point
          list.
        </li>
        <li>
          <code className="inline-code">alpha</code> can be fixed at construction
          or overridden per <code className="inline-code">draw()</code> call for
          pulsing buff auras.
        </li>
        <li>
          <code className="inline-code">max_cache</code> defaults to{" "}
          <code className="inline-code">16</code>.
        </li>
      </ul>

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "Outline is offset",
            cause: "x/y are center coordinates by default (center=True)",
            fix: "Pass center=False when x and y are top-left coordinates.",
          },
          {
            symptom: "Outline is stale after frame change",
            cause: "Same Surface object mutated in place across frames",
            fix: "Pass a distinct key= per frame or call clear_cache().",
          },
          {
            symptom: "Outline invisible in dark room",
            cause: "Drawn before lightmap.apply(scene)",
            fix: "Move outline.draw(...) after lightmap.apply(scene) for emissive outlines.",
          },
          {
            symptom: "Outline too bright",
            cause: "Additive glow + high alpha or bright color",
            fix: "Pass a lower alpha= or darker glow_color.",
          },
          {
            symptom: "Glow clipped at edge",
            cause: "Drawing right against the target surface border",
            fix: "Keep padding (thickness + glow + 2 px) inside the target surface if needed.",
          },
          {
            symptom: "Glow missing",
            cause: "glow=0, glow_color matches background/rim, or alpha too low",
            fix: "Set glow > 0 (for example glow=4) and check alpha.",
          },
          {
            symptom: "outline_points() misses holes",
            cause: "Mask.outline() returns a single contour",
            fix: "Use SpriteOutline or outline_surface() when holes or disconnected pieces matter.",
          },
          {
            symptom: "Cache keeps growing",
            cause: "High max_cache or unbounded unique key values",
            fix: "Lower max_cache and reuse stable keys for sprite sheets.",
          },
          {
            symptom: "Outline draws over or behind sprite unexpectedly",
            cause: "Draw order between sprite blit and outline.draw()",
            fix: "Draw outline before the sprite to sit behind it, or after to layer on top.",
          },
        ]}
      />

      <h2 id="api-summary" className="doc-h2">
        API summary
      </h2>
      <p className="doc-p">
        Public exports in <code className="inline-code">pygkit.effects</code>:{" "}
        <code className="inline-code">SpriteOutline</code>,{" "}
        <code className="inline-code">outline_surface</code>,{" "}
        <code className="inline-code">outline_points</code>. See{" "}
        <Link to="/api#effects" className="text-cyan hover:underline">
          API Index
        </Link>
        .
      </p>

      <h2 id="full-demo" className="doc-h2">
        Full demo
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run effects demo"
        code={`python examples/effects_outline_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        Controls: mouse moves player, <code className="inline-code">O</code>{" "}
        outlines, <code className="inline-code">L</code> light map,{" "}
        <code className="inline-code">E</code> emissive vs lit,{" "}
        <code className="inline-code">F</code> fog,{" "}
        <code className="inline-code">X</code> reset fog.
      </p>
    </DocPage>
  );
}
