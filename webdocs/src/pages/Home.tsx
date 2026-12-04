import { Link } from "react-router-dom";
import CodeBlock from "../components/CodeBlock";
import { VERSION } from "../nav";

type OutcomeCard = {
  title: string;
  outcome: string;
  to: string;
  extra: string;
  accent: string;
};

const OUTCOMES: OutcomeCard[] = [
  {
    title: "Light a dark room",
    outcome: "Flickering torches, campfires, directional spotlights, and rect shadows.",
    to: "/lighting",
    extra: "pygkit[lighting]",
    accent: "border-l-amber",
  },
  {
    title: "Add a fog of war",
    outcome: "Persistent explored memory plus wall-aware clearance trails.",
    to: "/lighting#fog-of-war",
    extra: "pygkit[lighting]",
    accent: "border-l-amber",
  },
  {
    title: "Glow or outline a sprite",
    outcome: "Cached alpha-mask rims and outer glows that stay lit or emissive.",
    to: "/effects",
    extra: "pygkit[effects]",
    accent: "border-l-cyan",
  },
  {
    title: "Build a HUD & menus",
    outcome: "Progress bars, cooldown sweeps, buttons, menubars, containers, dialogs.",
    to: "/ui",
    extra: "pygkit[ui]",
    accent: "border-l-cyan",
  },
  {
    title: "Animate a character",
    outcome: "One AnimationPlayer across mixed spritesheet cell sizes and grids.",
    to: "/animation",
    extra: "pygkit[animation]",
    accent: "border-l-emerald",
  },
  {
    title: "Scroll a parallax background",
    outcome: "Tiled or clamped layers driven by Camera2D follow, deadzone, and shake.",
    to: "/parallax",
    extra: "pygkit[parallax]",
    accent: "border-l-emerald",
  },
  {
    title: "Fade or shake the screen",
    outcome: "FadeToBlack, Crossfade, Flash, IrisIn/IrisOut, Slide, PixelDissolve, Shake.",
    to: "/transitions",
    extra: "pygkit[transitions]",
    accent: "border-l-violet",
  },
  {
    title: "Play sound effects",
    outcome: "Dedicated main and sfx channel pools with per-bus volume and fades.",
    to: "/audio",
    extra: "pygkit[audio]",
    accent: "border-l-violet",
  },
  {
    title: "Make an inventory",
    outcome: "Grid slots, stacking, weight caps, drag-and-drop, and tooltips.",
    to: "/inventory",
    extra: "pygkit[inventory]",
    accent: "border-l-amber",
  },
  {
    title: "Wire signals, timers & easing",
    outcome: "Eagerly imported SignalBus, Timer, SimpleInterpolation, and text helpers.",
    to: "/core",
    extra: "core",
    accent: "border-l-emerald",
  },
  {
    title: "Inspect hitboxes & logs",
    outcome: "Deferred world-space shapes, lazy watches, logfmt/JSONL, and F3/F4/F5 HUD.",
    to: "/debug",
    extra: "pygkit[debug]",
    accent: "border-l-coral",
  },
];

const COMPOSITIONS = [
  {
    pair: "Lighting + Outlines",
    rule: "Draw lit outlines before lightmap.apply(scene); draw emissive outlines after it.",
    to: "/effects#render",
  },
  {
    pair: "Lighting + Flash",
    rule: "Pair LightMap with transitions.Flash for lightning strikes without a separate lightning class.",
    to: "/lighting#recipes",
  },
  {
    pair: "Parallax + Debug",
    rule: "Pass Camera2D to debug.set_camera(camera) so debug.rect(..., space='world') aligns with the scene.",
    to: "/debug#world-space",
  },
];

export default function Home() {
  return (
    <main className="max-w-4xl">
      <div className="mb-8">
        <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-surface px-3 py-1 font-mono text-xs text-muted">
          <span className="h-2 w-2 rounded-full bg-emerald" />
          <span>pygkit {VERSION} · Pygame CE 2.5+ · Python 3.10+</span>
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-ink sm:text-4xl">
          What do you want to build?
        </h1>
        <p className="mt-3 max-w-2xl text-base leading-7 text-muted">
          <code className="inline-code">pygkit</code> is a general-purpose Pygame
          CE runtime kit made of independent subsystems. Pick the piece you
          need, copy the setup order, and keep a failure table open when
          something renders black or ignores input.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link
            to="/quick-start"
            className="rounded-md bg-cyan px-4 py-2 text-sm font-semibold text-obsidian transition-opacity hover:opacity-90"
          >
            Quick Start loop
          </Link>
          <Link
            to="/lighting"
            className="rounded-md border border-amber/50 bg-amber/10 px-4 py-2 text-sm font-medium text-amber transition-colors hover:bg-amber/20"
          >
            Lighting guide
          </Link>
          <Link
            to="/examples"
            className="rounded-md border border-border bg-surface px-4 py-2 text-sm font-medium text-ink transition-colors hover:border-border-strong hover:bg-elevated"
          >
            Examples gallery
          </Link>
        </div>
      </div>

      <section aria-labelledby="outcomes">
        <div className="mb-3 flex items-baseline justify-between">
          <h2 id="outcomes" className="text-lg font-semibold text-ink">
            Pick a subsystem by outcome
          </h2>
          <Link to="/install" className="font-mono text-xs text-cyan hover:underline">
            Install & lazy imports →
          </Link>
        </div>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {OUTCOMES.map((card) => (
            <Link
              key={card.title}
              to={card.to}
              className={`doc-card-hover flex flex-col justify-between border-l-4 ${card.accent} p-4`}
            >
              <div>
                <div className="font-semibold text-ink">{card.title}</div>
                <p className="mt-1.5 text-[13.5px] leading-snug text-muted">
                  {card.outcome}
                </p>
              </div>
              <div className="mt-3 font-mono text-[11px] text-cyan">
                {card.extra}
              </div>
            </Link>
          ))}
        </div>
      </section>

      <section className="mt-10" aria-labelledby="visual-preview">
        <div className="grid gap-4 md:grid-cols-2">
          <Link to="/lighting" className="doc-card-hover overflow-hidden">
            <img
              src="/images/lighting.png"
              alt="pygkit lighting demo with torch, campfire, spotlight, shadows, and fog of war"
              className="aspect-video w-full bg-obsidian object-contain"
            />
            <div className="p-3.5">
              <div className="font-medium text-ink">2D Lighting + Fog of War</div>
              <div className="mt-0.5 text-xs text-muted">
                Point, spot, and wind-reactive flame lights with rect occlusion.
              </div>
            </div>
          </Link>
          <Link to="/effects" className="doc-card-hover overflow-hidden">
            <img
              src="/images/effects-outlines.png"
              alt="pygkit effects demo showing cached sprite silhouette outlines and glow"
              className="aspect-video w-full bg-obsidian object-contain"
            />
            <div className="p-3.5">
              <div className="font-medium text-ink">Cached Sprite Outlines</div>
              <div className="mt-0.5 text-xs text-muted">
                Alpha-mask rims and outer glows drawn lit or emissive around lighting.
              </div>
            </div>
          </Link>
        </div>
      </section>

      <section className="mt-10" aria-labelledby="compose">
        <h2 id="compose" className="doc-h2">
          Combining subsystems
        </h2>
        <p className="doc-p">
          Subsystems do not depend on each other by default. When you use two
          together in one loop, these handoff points matter:
        </p>
        <div className="grid gap-3 sm:grid-cols-3">
          {COMPOSITIONS.map((c) => (
            <Link key={c.pair} to={c.to} className="doc-card-hover p-3.5">
              <div className="font-mono text-xs font-semibold text-amber">
                {c.pair}
              </div>
              <p className="mt-1.5 text-[13px] leading-snug text-muted">
                {c.rule}
              </p>
            </Link>
          ))}
        </div>
      </section>

      <section className="mt-10" aria-labelledby="install-fast">
        <h2 id="install-fast" className="doc-h2">
          Install in one command
        </h2>
        <CodeBlock
          language="bash"
          scope="command"
          title="Install pygkit"
          code={`pip install pygkit`}
        />
      </section>
    </main>
  );
}
