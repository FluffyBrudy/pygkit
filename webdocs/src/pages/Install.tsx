import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "requirements", label: "Requirements" },
  { id: "extras", label: "Install & extras" },
  { id: "lazy-imports", label: "Lazy imports vs submodule imports" },
];

const EXTRAS: [string, string, string][] = [
  ["core (no extra)", "signals, utils, protocols", "Eagerly available on import pygkit"],
  ["ui", "pygkit.ui", "Button, Panel, Container, Menubar, ProgressBarUI, CooldownOverlay, DialogBox, layouts"],
  ["lighting", "pygkit.lighting", "LightMap, PointLight, Spotlight, DynamicLight, LightGroup, tile_rects, blend flags"],
  ["effects", "pygkit.effects", "SpriteOutline, outline_surface, outline_points"],
  ["animation", "pygkit.animation", "AnimationPlayer, AnimationSheet, PackOptions, pack_spritesheet"],
  ["parallax", "pygkit.parallax", "ParallaxBackground, ParallaxLayer, Camera2D"],
  ["transitions", "pygkit.transitions", "TransitionRunner, FadeToBlack, FadeFromBlack, Crossfade, Flash, IrisIn/Out, Slide, PixelDissolve, Shake"],
  ["audio", "pygkit.audio", "SoundManager, SFX_CHANNELS, DEFAULT_SFX_CHANNELS"],
  ["inventory", "pygkit.inventory", "Inventory, InventoryConfig, ItemData, InventoryWidget, InventoryManager"],
  ["debug", "pygkit.debug", "Debug, DebugConfig, DebugEntry"],
  ["all", "everything", "Includes every subsystem extra above"],
];

export default function Install() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Install and imports
      </h1>
      <p className="mt-2 text-base text-muted">
        Install <code className="inline-code">pygkit</code> once, import only
        what your game loop touches, and keep startup cheap.
      </p>
      <PageMeta kind="Start" requires="pip install pygkit" since="2.3.0" />

      <h2 id="requirements" className="doc-h2">
        Requirements
      </h2>
      <ul className="my-3 list-disc space-y-1.5 pl-5 text-[15px] text-ink/90">
        <li>Python 3.10 or newer (tested up to 3.13).</li>
        <li>
          <code className="inline-code">pygame-ce&gt;=2.5</code> (not legacy{" "}
          <code className="inline-code">pygame</code>).
        </li>
        <li>
          <code className="inline-code">typing_extensions&gt;=4.6</code> is
          installed automatically on Python &lt; 3.11.
        </li>
      </ul>

      <h2 id="extras" className="doc-h2">
        Install &amp; extras
      </h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Install commands"
        code={`pip install pygkit              # installs pygkit + pygame-ce
pip install "pygkit[lighting]"  # named extra for lighting
pip install "pygkit[all]"       # every extra`}
      />

      <Callout kind="note" title="About optional extras in 2.3.0">
        In <code className="inline-code">pyproject.toml</code>, all subsystem
        extras (<code className="inline-code">ui</code>,{" "}
        <code className="inline-code">lighting</code>,{" "}
        <code className="inline-code">effects</code>, etc.) are currently empty
        slots because every subsystem runs on pure{" "}
        <code className="inline-code">pygame-ce</code> and the Python standard
        library. Installing <code className="inline-code">pygkit</code> already
        includes every module at runtime; naming extras in your requirements
        keeps your project ready if optional speedups (such as NumPy or Pillow)
        are added later.
      </Callout>

      <div className="doc-table-wrap">
        <table className="doc-table">
          <thead>
            <tr>
              <th>Extra</th>
              <th>Module</th>
              <th>Includes</th>
            </tr>
          </thead>
          <tbody>
            {EXTRAS.map(([extra, mod, desc]) => (
              <tr key={extra}>
                <td className="font-mono text-xs text-cyan">{extra}</td>
                <td className="font-mono text-xs text-amber">{mod}</td>
                <td>{desc}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 id="lazy-imports" className="doc-h2">
        Lazy imports vs submodule imports
      </h2>
      <p className="doc-p">
        Running <code className="inline-code">import pygkit</code> loads only
        core (<code className="inline-code">signals</code>,{" "}
        <code className="inline-code">utils</code>, and{" "}
        <code className="inline-code">protocols</code>). Subsystems load lazily
        when you access an attribute on <code className="inline-code">pygkit</code>{" "}
        or import the submodule directly. Direct submodule imports are the
        recommended style in game code.
      </p>
      <CodeBlock
        scope="fragment"
        title="Recommended import style"
        code={`import pygkit                                # loads core only (signals, utils, protocols)
from pygkit.lighting import LightMap, PointLight
from pygkit.effects import SpriteOutline
from pygkit.ui import Button, Container`}
      />
    </DocPage>
  );
}
