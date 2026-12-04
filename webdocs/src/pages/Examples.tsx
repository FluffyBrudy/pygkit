import { useState } from "react";
import { Link } from "react-router-dom";
import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";

type GalleryItem = {
  id: string;
  file: string;
  title: string;
  shows: string;
  extra: string;
  guideTo: string;
  playgroundId?: string;
  image: string;
  controls: string;
};

const GALLERY: GalleryItem[] = [
  {
    id: "lighting_demo",
    file: "examples/lighting_demo.py",
    title: "Night Scene Lighting",
    shows: "Moonlight, flickering torch, wind-reactive campfire, spotlight, occlusion, fog, and clearance.",
    extra: "lighting",
    guideTo: "/lighting",
    playgroundId: "lighting",
    image: "/images/lighting.png",
    controls: "B blend · P pixelated · S scale · L/T/C lights · O occlusion · F fog · G clearance · X reset · Arrows wind",
  },
  {
    id: "lighting_fog",
    file: "examples/lighting_fog_demo.py",
    title: "Fog of War & Clearance",
    shows: "Dim explored light memory vs bright wall-blocked clearance trails.",
    extra: "lighting",
    guideTo: "/lighting#fog-of-war",
    playgroundId: "lighting_fog",
    image: "/images/lighting-fog.png",
    controls: "Mouse explore · F clearance · L lantern · X reset",
  },
  {
    id: "lighting_walls",
    file: "examples/lighting_walls_demo.py",
    title: "Wall Reveal Comparison",
    shows: "Lit visible wall faces with wall_reveal=True while space behind walls stays dark.",
    extra: "lighting",
    guideTo: "/lighting",
    playgroundId: "lighting_walls",
    image: "/images/lighting-walls.png",
    controls: "Mouse guide lantern · W toggle wall reveal · F fog · G clearance · X reset",
  },
  {
    id: "effects",
    file: "examples/effects_outline_demo.py",
    title: "Sprite Outlines & Glow",
    shows: "Cached alpha-mask rims, pulsing buff aura, and lit vs emissive ordering.",
    extra: "effects",
    guideTo: "/effects",
    playgroundId: "effects",
    image: "/images/effects-outlines.png",
    controls: "Mouse move · O outlines · L lightmap · E emissive/lit · F fog · X reset",
  },
  {
    id: "ui",
    file: "examples/ui_demo.py",
    title: "HUD Bars & Cooldowns",
    shows: "ProgressBarUI, Timer-driven CooldownOverlay cells, HBox, and AnchorLayout.",
    extra: "ui",
    guideTo: "/ui",
    playgroundId: "ui",
    image: "/images/ui.png",
    controls: "SPACE toggle HP · 1/2/3 trigger cooldowns · D toggle disabled · R reset",
  },
  {
    id: "animation",
    file: "examples/animation_demo.py",
    title: "Mixed-Size Spritesheets",
    shows: "One AnimationPlayer switching between 32px idle and 48px run sheets.",
    extra: "animation",
    guideTo: "/animation",
    playgroundId: "animation",
    image: "/images/animation.png",
    controls: "LEFT/RIGHT switch idle/run · SPACE pause/resume · R reset",
  },
  {
    id: "inventory",
    file: "examples/inventory_demo.py",
    title: "Grid Inventory & Chest",
    shows: "Stacking, weight totals, procedural item icons, drag-and-drop, and tooltips.",
    extra: "inventory",
    guideTo: "/inventory",
    image: "/images/inventory.png",
    controls: "I player bag · C chest · Drag move · Right-drag split · ESC close",
  },
  {
    id: "parallax",
    file: "examples/parallax/grotto_runner.py",
    title: "Grotto Parallax + Camera2D",
    shows: "Multi-layer parallax scroll driven by a follow Camera2D.",
    extra: "parallax",
    guideTo: "/parallax",
    image: "/images/parallax-grotto.png",
    controls: "A/D or Left/Right move · SPACE toggle auto-run",
  },
  {
    id: "parallax_factors",
    file: "examples/parallax/factor_lab.py",
    title: "Parallax Factor Lab",
    shows: "Zero, overdrive (>1.0), and reverse (<0) factors with top/center/bottom anchors.",
    extra: "parallax",
    guideTo: "/parallax",
    playgroundId: "parallax",
    image: "/images/parallax-factors.png",
    controls: "1/2/3 anchor · F cycle factor preset",
  },
  {
    id: "transitions",
    file: "examples/transitions_demo.py",
    title: "Scene Transitions",
    shows: "FadeToBlack, Crossfade, Flash, IrisIn/IrisOut, Slide, PixelDissolve, Shake.",
    extra: "transitions",
    guideTo: "/transitions",
    playgroundId: "transitions",
    image: "/images/transitions.png",
    controls: "SPACE trigger · LEFT/RIGHT switch transition type",
  },
  {
    id: "showcase",
    file: "examples/demo.py",
    title: "All-in-One Showcase",
    shows: "Combines SoundManager, UI bars/cooldowns, TransitionRunner, Timer, and text helpers.",
    extra: "all",
    guideTo: "/quick-start",
    image: "/images/showcase.png",
    controls: "Arrows move · D/S cooldowns · T transition · Q quit",
  },
];

export default function Examples() {
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const copyCmd = async (id: string, file: string) => {
    try {
      await navigator.clipboard.writeText(`python ${file}`);
      setCopiedId(id);
      setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1400);
    } catch {
      // clipboard unavailable
    }
  };

  return (
    <main className="max-w-5xl">
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Examples Gallery
      </h1>
      <p className="mt-2 max-w-2xl text-base text-muted">
        Every screenshot below was captured directly from the real{" "}
        <code className="inline-code">examples/</code> script running under{" "}
        <code className="inline-code">pygame-ce</code>. Audio stays docs-only
        (run <code className="inline-code">python examples/audio_demo.py</code>{" "}
        locally).
      </p>
      <PageMeta kind="Reference" requires="pip install pygkit" since="2.3.0" />

      <Callout kind="note" title="Static screenshots — run locally to interact">
        These cards show real captured PNG frames, not live browser embeds. To
        test mouse movement and hotkeys, run the{" "}
        <code className="inline-code">python examples/...</code> command in your
        terminal to open the Pygame CE window.
      </Callout>

      <div className="my-6 grid gap-5 md:grid-cols-2">
        {GALLERY.map((item) => (
          <article
            key={item.id}
            id={item.id}
            className="doc-card flex flex-col overflow-hidden"
          >
            <div className="relative">
              <img
                src={item.image}
                alt={`${item.title} static screenshot from ${item.file}`}
                className="aspect-video w-full border-b border-border bg-obsidian object-contain"
                loading="lazy"
              />
              <span className="absolute right-2.5 top-2.5 rounded border border-border-strong bg-obsidian/90 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-amber">
                Static capture
              </span>
            </div>
            <div className="flex flex-1 flex-col p-4">
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-ink">{item.title}</h2>
                <span className="rounded border border-border bg-elevated px-2 py-0.5 font-mono text-[11px] text-cyan">
                  pygkit[{item.extra}]
                </span>
              </div>
              <p className="mt-1.5 text-[13.5px] text-muted">{item.shows}</p>
              <div className="mt-3 flex items-center justify-between gap-2 rounded border border-border bg-[#0d1219] px-2.5 py-1.5 font-mono text-xs text-ink">
                <span className="truncate">python {item.file}</span>
                <button
                  type="button"
                  onClick={() => copyCmd(item.id, item.file)}
                  className="shrink-0 rounded border border-border bg-surface px-2 py-0.5 text-[11px] text-muted hover:border-cyan/60 hover:text-ink"
                >
                  {copiedId === item.id ? "Copied" : "Copy"}
                </button>
              </div>
              <p className="mt-2 text-xs text-muted">
                <strong className="text-ink/80">Local window controls:</strong>{" "}
                {item.controls}
              </p>
              <div className="mt-auto flex items-center justify-between gap-2 pt-3 text-xs">
                <Link to={item.guideTo} className="font-mono text-cyan hover:underline">
                  Read guide →
                </Link>
                {item.playgroundId && (
                  <Link
                    to={`/playground?demo=${item.playgroundId}`}
                    className="rounded border border-amber/40 bg-amber/10 px-2.5 py-1 font-mono text-[11px] font-medium text-amber transition-colors hover:bg-amber/20"
                  >
                    Open in Playground
                  </Link>
                )}
              </div>
            </div>
          </article>
        ))}
      </div>

      <h2 className="doc-h2">Headless verification</h2>
      <CodeBlock
        language="bash"
        scope="command"
        title="Run headless smoke tests"
        code={`SDL_VIDEODRIVER=dummy python examples/lighting_demo.py --frames 120
SDL_VIDEODRIVER=dummy python examples/lighting_fog_demo.py --frames 120
SDL_VIDEODRIVER=dummy python examples/effects_outline_demo.py --frames 120
SDL_VIDEODRIVER=dummy python examples/animation_demo.py --frames 120`}
      />
    </main>
  );
}
