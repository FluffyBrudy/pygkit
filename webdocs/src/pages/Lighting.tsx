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
  { id: "update", label: "Update" },
  { id: "render", label: "Render order" },
  { id: "matrix", label: "Combination matrix" },
  { id: "recipes", label: "Recipes" },
  { id: "fog-of-war", label: "Fog of war & clearance" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "performance", label: "Performance & caching" },
  { id: "api-summary", label: "API summary" },
  { id: "full-demo", label: "Full demo" },
];

const JUMPS = [
  { id: "setup", label: "Setup" },
  { id: "configure", label: "Configure" },
  { id: "update", label: "Update" },
  { id: "render", label: "Render" },
  { id: "matrix", label: "Matrix" },
  { id: "recipes", label: "Recipes" },
  { id: "nothing-happened", label: "Nothing happened?" },
  { id: "full-demo", label: "Full demo" },
];

export default function Lighting() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Light rooms, cast shadows, and keep fog of war
      </h1>
      <p className="mt-2 text-base text-muted">
        Composite point lights, spotlights, and wind-reactive flames onto a
        low-resolution <code className="inline-code">LightMap</code> with rect
        occlusion and persistent explored memory.
      </p>
      <PageMeta
        kind="Guide"
        requires="pygkit[lighting]"
        since="2.3.0"
        demo={{ label: "lighting_demo.py", to: "/examples#lighting_demo" }}
      />
      <SectionPills items={JUMPS} />

      <h2 id="at-a-glance" className="doc-h2">
        At a glance
      </h2>
      <div className="my-4 grid gap-4 sm:grid-cols-2">
        <figure className="doc-card overflow-hidden">
          <img
            src="/images/lighting.png"
            alt="lighting_demo.py showing torch, campfire, spotlight, shadows, and fog memory"
            className="aspect-video w-full bg-obsidian object-contain"
          />
          <figcaption className="px-3 py-2 text-xs text-muted">
            <code className="inline-code">lighting_demo.py</code>: torch,
            campfire, spotlight, moon, and clearance trail.
          </figcaption>
        </figure>
        <figure className="doc-card overflow-hidden">
          <img
            src="/images/lighting-walls.png"
            alt="lighting_walls_demo.py showing wall faces lit while shadows stay dark behind them"
            className="aspect-video w-full bg-obsidian object-contain"
          />
          <figcaption className="px-3 py-2 text-xs text-muted">
            <code className="inline-code">lighting_walls_demo.py</code>:{" "}
            <code className="inline-code">wall_reveal=True</code> lights visible
            wall faces while space behind stays shadowed.
          </figcaption>
        </figure>
      </div>

      <h2 id="setup" className="doc-h2">
        Smallest working setup
      </h2>
      <p className="doc-p">
        Create one <code className="inline-code">LightMap</code> matching your
        scene surface size, set ambient darkness and optional occluders, then
        clear, advance, render lights, and apply each frame.
      </p>
      <CodeBlock
        scope="fragment"
        title="lighting_pipeline.py"
        code={`from pygkit.lighting import LightMap, PointLight, tile_rects

lightmap = LightMap((800, 600), scale=0.5, explored_dim=0.35)
lightmap.set_ambient((20, 25, 40), 0.15)
lightmap.set_occluders(tile_rects(32, solid_cells))

torch = PointLight(radius=160, color=(255, 190, 120), intensity=1.1)
torch.set_flicker(frequency=8.0, amplitude=0.15, jitter=0.05)
torch.set_wobble(amplitude=2.5, frequency=1.1)

# Per frame (after drawing scene tiles and entities):
lightmap.clear()
torch.advance(dt)
torch.render(lightmap, torch_x, torch_y)
lightmap.reveal(player.x, player.y, 96)
lightmap.apply(scene)`}
      />

      <h2 id="configure" className="doc-h2">
        Configure
      </h2>
      <p className="doc-p">
        Public constructors and setup methods verified in{" "}
        <code className="inline-code">pygkit.lighting</code>:
      </p>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Symbol / Method</th>
              <th>Defaults &amp; Parameters</th>
              <th>What it controls</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td className="font-mono text-xs text-cyan">LightMap</td>
              <td className="font-mono text-xs">
                (size, scale=0.5, pixelated=False, explored_dim=None,
                explored_tint=None, wall_reveal=True)
              </td>
              <td>
                Scene-sized light accumulator. <code className="inline-code">scale</code>{" "}
                0.25–0.5 speeds up rendering; <code className="inline-code">explored_dim</code>{" "}
                enables fog memory.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">set_ambient</td>
              <td className="font-mono text-xs">(color=(0, 0, 0), intensity=0.0)</td>
              <td>
                Base scene darkness combined at <code className="inline-code">apply()</code>{" "}
                time (never stored into fog memory).
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">set_explored / reset_explored / clear_clearance</td>
              <td className="font-mono text-xs">
                set_explored(dim, tint=None)
              </td>
              <td>
                Toggle or retune fog memory, wipe all explored + clearance layers
                on a new level, or clear only clearance reveals.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">set_occluders / add_occluder / remove_occluder / clear_occluders</td>
              <td className="font-mono text-xs">rects in scene pixels</td>
              <td>
                Scene-space <code className="inline-code">pygame.Rect</code>{" "}
                blockers used for hard shadows and wall reveal.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">tile_rects</td>
              <td className="font-mono text-xs">
                (tile_size, cells, origin=(0, 0), merge=True)
              </td>
              <td>
                Converts solid <code className="inline-code">(col, row)</code>{" "}
                grid cells into merged scene rects. Pass{" "}
                <code className="inline-code">merge=False</code> to light only
                the front row of thick walls.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">PointLight</td>
              <td className="font-mono text-xs">
                (radius=100, color=(255,255,255), intensity=1.0, falloff="exp",
                exponent=4.0, cast_shadows=True)
              </td>
              <td>Radial light with optional flicker, wobble, and tweens.</td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">Spotlight</td>
              <td className="font-mono text-xs">
                (radius=200, color=(255,255,255), intensity=1.0, cone=math.pi/4,
                softness=0.15, falloff="exp", exponent=4.0, rotation_step=4.0,
                max_rotations=12, cast_shadows=True)
              </td>
              <td>
                Directional cone light. <code className="inline-code">cone</code>{" "}
                is a half-angle in radians.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">DynamicLight</td>
              <td className="font-mono text-xs">
                (radius=120, color=(255,170,90), intensity=1.0, exponent=4.0,
                stretch=1.8, core_shift=0.35, seed=0, direction=(0.0, 0.0),
                cast_shadows=True)
              </td>
              <td>
                Elongated directional glow whose hot core shifts against wind or
                flow direction.
              </td>
            </tr>
            <tr>
              <td className="font-mono text-xs text-cyan">LightGroup</td>
              <td className="font-mono text-xs">
                add / add_provider / set_position / set_provider / remove /
                clear / update(dt) / render(lightmap)
              </td>
              <td>
                Manages fixed coordinates or callable position providers for a
                group of lights.
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <Callout kind="warn" title="Direction & angle mismatch between Spotlight and DynamicLight">
        <ul className="list-disc space-y-1 pl-4">
          <li>
            <code className="inline-code">Spotlight.set_direction(angle)</code>{" "}
            takes <strong>radians</strong>, and{" "}
            <code className="inline-code">Spotlight.cone</code> is a{" "}
            <strong>half-angle</strong> in radians.
          </li>
          <li>
            <code className="inline-code">
              DynamicLight.set_direction(direction, strength=1.0)
            </code>{" "}
            takes <strong>compass degrees</strong> (<code className="inline-code">0</code>{" "}
            right, <code className="inline-code">90</code> down,{" "}
            <code className="inline-code">180</code> left,{" "}
            <code className="inline-code">270</code> up).
          </li>
        </ul>
      </Callout>

      <h2 id="update" className="doc-h2">
        Update
      </h2>
      <p className="doc-p">
        Lights do not read frame clocks on their own. Call{" "}
        <code className="inline-code">light.advance(dt)</code> (or{" "}
        <code className="inline-code">group.update(dt)</code>) with{" "}
        <code className="inline-code">dt</code> in seconds to drive flicker,
        positional wobble, and <code className="inline-code">fade_to</code> /{" "}
        <code className="inline-code">radius_to</code> /{" "}
        <code className="inline-code">color_to</code> tweens.
      </p>

      <h2 id="render" className="doc-h2">
        Render order
      </h2>
      <PipelineStrip
        title="Mandatory lighting frame order"
        steps={[
          {
            step: "1. Scene",
            label: "Draw world onto scene",
            detail: "Background, tiles, sprites, and any lit SpriteOutline.",
            accent: "emerald",
          },
          {
            step: "2. Clear & Lights",
            label: "clear() -> advance -> render",
            detail: "Reset current lights, advance(dt), then render lights to lightmap.",
            accent: "amber",
          },
          {
            step: "3. Reveal & Apply",
            label: "reveal() -> apply(scene)",
            detail: "Optional fog clearance brush, then multiply lightmap onto scene.",
            accent: "cyan",
          },
          {
            step: "4. Post & UI",
            label: "Emissive -> UI -> flip",
            detail: "Draw emissive outlines/sprites after apply(), then HUD and debug.",
            accent: "coral",
          },
        ]}
      />
      <p className="doc-p">
        <code className="inline-code">lightmap.apply(surface, blend=SCENE_MULT, remember=True)</code>{" "}
        mutates <code className="inline-code">surface</code> in place. Available
        blend constants: <code className="inline-code">RGB_ADD</code>,{" "}
        <code className="inline-code">RGB_SUB</code>,{" "}
        <code className="inline-code">RGB_MULT</code>,{" "}
        <code className="inline-code">RGB_MIN</code>,{" "}
        <code className="inline-code">RGB_MAX</code>,{" "}
        <code className="inline-code">LIGHT_ADD</code>,{" "}
        <code className="inline-code">LIGHT_REMEMBER</code>,{" "}
        <code className="inline-code">FOG_DIM</code>, and{" "}
        <code className="inline-code">SCENE_MULT</code>.
      </p>

      <h2 id="matrix" className="doc-h2">
        Combination matrix
      </h2>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Ambient</th>
              <th><code className="inline-code">explored_dim</code></th>
              <th>Result</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><code className="inline-code">0</code></td>
              <td><code className="inline-code">None</code></td>
              <td>Pitch black outside lights; no fog memory</td>
            </tr>
            <tr>
              <td>Low blue <code className="inline-code">(20,25,40), 0.15</code></td>
              <td><code className="inline-code">None</code></td>
              <td>Moonlit scene; no fog memory</td>
            </tr>
            <tr>
              <td><code className="inline-code">0</code></td>
              <td><code className="inline-code">0.35</code></td>
              <td>Black unexplored areas; dim remembered light</td>
            </tr>
            <tr>
              <td>Low blue</td>
              <td><code className="inline-code">0.35</code></td>
              <td>Moonlit fog of war</td>
            </tr>
            <tr>
              <td>High ambient</td>
              <td>Any</td>
              <td>Fog memory becomes hard to distinguish</td>
            </tr>
            <tr>
              <td>Any</td>
              <td><code className="inline-code">None</code> + <code className="inline-code">reveal()</code></td>
              <td><code className="inline-code">reveal()</code> does nothing</td>
            </tr>
            <tr>
              <td>Any</td>
              <td><code className="inline-code">0.35</code> + <code className="inline-code">reveal()</code></td>
              <td>Persistent full-brightness clearance trail</td>
            </tr>
            <tr>
              <td><code className="inline-code">wall_reveal=True</code></td>
              <td>Any</td>
              <td>Lit visible wall faces; space behind stays dark</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h3 className="doc-h3">Quick tuning knobs</h3>
      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>If you want…</th>
              <th>Change</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>Darker world</td><td>Lower ambient color or intensity</td></tr>
            <tr><td>Softer light falloff</td><td><code className="inline-code">falloff="exp"</code> or <code className="inline-code">"smooth"</code> with lower <code className="inline-code">exponent</code></td></tr>
            <tr><td>Tighter hot core</td><td>Higher <code className="inline-code">exponent</code></td></tr>
            <tr><td>Hard-edged glow</td><td><code className="inline-code">falloff="sharp"</code></td></tr>
            <tr><td>Moonlight without shadows</td><td><code className="inline-code">cast_shadows=False</code> on that light</td></tr>
            <tr><td>Disable all shadows</td><td><code className="inline-code">lightmap.shadows = False</code></td></tr>
            <tr><td>Thick wall front row only</td><td><code className="inline-code">tile_rects(..., merge=False)</code></td></tr>
            <tr><td>Chunky pixel-art light</td><td><code className="inline-code">pixelated=True</code></td></tr>
            <tr><td>Faster lighting pass</td><td><code className="inline-code">scale=0.25</code> to <code className="inline-code">0.5</code></td></tr>
            <tr><td>New level reset</td><td><code className="inline-code">lightmap.reset_explored()</code></td></tr>
          </tbody>
        </table>
      </div>

      <h2 id="recipes" className="doc-h2">
        Recipes
      </h2>

      <h3 className="doc-h3">Torch</h3>
      <CodeBlock
        scope="fragment"
        title="recipe_torch.py"
        code={`torch = PointLight(radius=160, color=(255, 190, 120), intensity=1.1)
torch.set_flicker(frequency=8.0, amplitude=0.15, jitter=0.05, seed=1.0)
torch.set_wobble(amplitude=2.5, frequency=1.1, seed=0.4)`}
      />

      <h3 className="doc-h3">Campfire / windy flame</h3>
      <CodeBlock
        scope="fragment"
        title="recipe_campfire.py"
        code={`fire = DynamicLight(radius=160, color=(255, 170, 90), intensity=1.15, seed=3)
fire.set_direction(270, 0.6)  # compass degrees: 270 = up
fire.set_flicker(frequency=7.0, amplitude=0.25, jitter=0.09)
fire.set_wobble(amplitude=3.0, frequency=0.9)
fire.set_regen_interval(3)    # optional: re-bake glow every 3 frames`}
      />

      <h3 className="doc-h3">Moonlight / ambient fill</h3>
      <CodeBlock
        scope="fragment"
        title="recipe_moon.py"
        code={`moon = PointLight(
    radius=250,
    color=(200, 215, 255),
    intensity=0.55,
    cast_shadows=False,
)`}
      />

      <h3 className="doc-h3">Flashlight / cone</h3>
      <CodeBlock
        scope="fragment"
        title="recipe_spotlight.py"
        code={`import math

spot = Spotlight(
    radius=300,
    cone=0.6,       # half-angle in radians
    softness=0.18,
    color=(255, 240, 200),
    intensity=1.0,
)
spot.set_direction(math.atan2(target_y - player.y, target_x - player.x))`}
      />

      <h3 id="fog-of-war" className="doc-h3">
        Fog of war &amp; clearance
      </h3>
      <figure className="doc-card my-4 overflow-hidden">
        <img
          src="/images/lighting-fog.png"
          alt="lighting_fog_demo.py showing dim light memory and bright clearance trail"
          className="aspect-video w-full bg-obsidian object-contain"
        />
        <figcaption className="px-3 py-2 text-xs text-muted">
          <code className="inline-code">lighting_fog_demo.py</code>: dim trail =
          light memory (<code className="inline-code">explored_dim</code>),
          bright trail = <code className="inline-code">reveal()</code>{" "}
          clearance.
        </figcaption>
      </figure>
      <CodeBlock
        scope="fragment"
        title="recipe_fog.py"
        code={`lightmap = LightMap(size, scale=0.5, explored_dim=0.35)
lightmap.set_ambient((20, 24, 44), 0.12)
# Per frame:
lightmap.reveal(player.x, player.y, 110)`}
      />

      <h3 className="doc-h3">Lightning flash</h3>
      <p className="doc-p">
        There is no dedicated lightning class. Pair a short-lived{" "}
        <code className="inline-code">PointLight</code> pulse with{" "}
        <code className="inline-code">Flash</code> from{" "}
        <Link to="/transitions" className="text-cyan hover:underline">
          transitions
        </Link>
        :
      </p>
      <CodeBlock
        scope="fragment"
        title="recipe_lightning.py"
        code={`from pygkit.transitions import Flash

flash = Flash((235, 245, 255))
flash.start(0.18)
# Per frame after lightmap.apply(scene):
flash.update(dt)
flash.render(screen, scene)`}
      />

      <h3 className="doc-h3">Negative light / shadow brush</h3>
      <CodeBlock
        scope="fragment"
        title="recipe_negative_light.py"
        code={`from pygkit.lighting import RGB_SUB

shadow.render(lightmap, x, y, blend=RGB_SUB)`}
      />

      <h3 className="doc-h3">Grouped lights</h3>
      <CodeBlock
        scope="fragment"
        title="recipe_group.py"
        code={`from pygkit.lighting import LightGroup

group = LightGroup()
group.add(torch, 120, 300)
group.add(player_light, lambda: (player.x, player.y))
# Per frame:
group.update(dt)
group.render(lightmap)`}
      />

      <h2 id="nothing-happened" className="doc-h2">
        Nothing happened?
      </h2>
      <SymptomTable
        rows={[
          {
            symptom: "Screen is black",
            cause: "apply() called before drawing scene; no lights rendered; ambient too low; wrong target surface",
            fix: "Draw scene first, render at least one light or set ambient > 0, then call lightmap.apply(scene).",
          },
          {
            symptom: "Lights do nothing",
            cause: "Rendered after apply(); light coordinates outside scene bounds; intensity 0",
            fix: "Render lights between lightmap.clear() and lightmap.apply(scene) using scene-space coordinates.",
          },
          {
            symptom: "Fog never appears",
            cause: "explored_dim=None on LightMap",
            fix: "Pass explored_dim=0.35 (or call lightmap.set_explored(0.35)).",
          },
          {
            symptom: "reveal() does nothing",
            cause: "Fog memory disabled (explored_dim=None)",
            fix: "Enable explored_dim on LightMap or via set_explored() before calling reveal().",
          },
          {
            symptom: "Fog never clears on level change",
            cause: "reset_explored() not called when switching levels",
            fix: "Call lightmap.reset_explored() (or clear_clearance() for clearance only).",
          },
          {
            symptom: "Shadows missing",
            cause: "No occluders set; cast_shadows=False; lightmap.shadows=False; occluders in wrong coordinate space",
            fix: "Pass scene-space pygame.Rects to set_occluders() and confirm cast_shadows and lightmap.shadows are True.",
          },
          {
            symptom: "Wall faces stay dark",
            cause: "wall_reveal=False; merged multi-row wall rect; light does not touch wall",
            fix: "Keep wall_reveal=True and use tile_rects(..., merge=False) when thick walls should reveal their front row.",
          },
          {
            symptom: "Spotlight points wrong",
            cause: "Passed degrees instead of radians, or assumed cone is a full angle",
            fix: "Pass math.atan2(dy, dx) in radians to set_direction(); treat cone as half-angle.",
          },
          {
            symptom: "Glow looks blocky",
            cause: "pixelated=True or very low scale",
            fix: "Set pixelated=False and raise scale toward 0.5–1.0.",
          },
          {
            symptom: "Ambient washes out fog",
            cause: "Ambient intensity too high relative to explored_dim",
            fix: "Lower ambient intensity (0.05–0.20 works well with explored_dim=0.35).",
          },
          {
            symptom: "Everything is too dark",
            cause: "apply() called twice in one frame, or scene alpha/multiply mismatch",
            fix: "Call lightmap.apply(scene) once per frame.",
          },
        ]}
      />

      <h2 id="performance" className="doc-h2">
        Performance &amp; caching
      </h2>
      <ul className="my-3 list-disc space-y-1.5 pl-5 text-[15px] text-ink/90">
        <li>
          Keep <code className="inline-code">LightMap.scale</code> around{" "}
          <code className="inline-code">0.25–0.5</code>: light sprites bake at
          lightmap resolution while preserving scene-space radii.
        </li>
        <li>
          <code className="inline-code">Spotlight</code> caches quantized angle
          buckets (<code className="inline-code">rotation_step=4.0</code>,{" "}
          <code className="inline-code">max_rotations=12</code>). Pass{" "}
          <code className="inline-code">rotation_step=0</code> only if you need
          exact per-frame rotation.
        </li>
        <li>
          Offscreen lights are culled before sprite preparation, and scratch
          surfaces for intensity dimming are reused.
        </li>
      </ul>

      <h2 id="api-summary" className="doc-h2">
        API summary
      </h2>
      <p className="doc-p">
        Public exports in <code className="inline-code">pygkit.lighting</code>:{" "}
        <code className="inline-code">LightMap</code>,{" "}
        <code className="inline-code">PointLight</code>,{" "}
        <code className="inline-code">Spotlight</code>,{" "}
        <code className="inline-code">DynamicLight</code>,{" "}
        <code className="inline-code">LightGroup</code>,{" "}
        <code className="inline-code">tile_rects</code>,{" "}
        <code className="inline-code">glow_sprite</code>,{" "}
        <code className="inline-code">spotlight_sprite</code>,{" "}
        <code className="inline-code">dynamic_glow_sprite</code>,{" "}
        <code className="inline-code">clear_sprite_cache</code>, and blend
        constants. See{" "}
        <Link to="/api#lighting" className="text-cyan hover:underline">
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
        title="Run lighting demos"
        code={`python examples/lighting_demo.py
python examples/lighting_fog_demo.py
python examples/lighting_walls_demo.py`}
      />
      <p className="doc-p text-sm text-muted">
        Controls in <code className="inline-code">lighting_demo.py</code>:{" "}
        <code className="inline-code">B</code> blend,{" "}
        <code className="inline-code">P</code> pixelated,{" "}
        <code className="inline-code">S</code> scale,{" "}
        <code className="inline-code">L/T/C</code> toggle lights,{" "}
        <code className="inline-code">O</code> occlusion,{" "}
        <code className="inline-code">F</code> fog,{" "}
        <code className="inline-code">G</code> clearance,{" "}
        <code className="inline-code">X</code> reset fog, arrow keys wind,{" "}
        <code className="inline-code">M</code> mouse player light.
      </p>
    </DocPage>
  );
}
