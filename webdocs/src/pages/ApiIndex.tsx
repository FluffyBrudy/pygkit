import { Link } from "react-router-dom";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "lighting", label: "lighting" },
  { id: "effects", label: "effects" },
  { id: "ui", label: "ui" },
  { id: "animation", label: "animation" },
  { id: "parallax", label: "parallax" },
  { id: "transitions", label: "transitions" },
  { id: "audio", label: "audio" },
  { id: "inventory", label: "inventory" },
  { id: "debug", label: "debug" },
  { id: "core", label: "core (signals, utils, protocols)" },
];

type Group = {
  id: string;
  module: string;
  guide: string;
  symbols: string[];
};

const GROUPS: Group[] = [
  {
    id: "lighting",
    module: "pygkit.lighting",
    guide: "/lighting",
    symbols: [
      "LightMap",
      "PointLight",
      "Spotlight",
      "DynamicLight",
      "LightGroup",
      "tile_rects",
      "glow_sprite",
      "spotlight_sprite",
      "dynamic_glow_sprite",
      "clear_sprite_cache",
      "RGB_ADD",
      "RGB_SUB",
      "RGB_MULT",
      "RGB_MIN",
      "RGB_MAX",
      "RGBA_ADD",
      "RGBA_SUB",
      "RGBA_MULT",
      "RGBA_MIN",
      "RGBA_MAX",
      "LIGHT_ADD",
      "LIGHT_REMEMBER",
      "FOG_DIM",
      "SCENE_MULT",
    ],
  },
  {
    id: "effects",
    module: "pygkit.effects",
    guide: "/effects",
    symbols: ["SpriteOutline", "outline_surface", "outline_points"],
  },
  {
    id: "ui",
    module: "pygkit.ui",
    guide: "/ui",
    symbols: [
      "Button",
      "Panel",
      "Container",
      "Menubar",
      "ProgressBarUI",
      "CooldownOverlay",
      "DialogBox",
      "DialogConfig",
      "DialogColors",
      "DialogLine",
      "TypewriterSpeed",
      "AnchorLayout",
      "HBox",
      "VBox",
      "GridBox",
      "UIBase",
      "UIOptions",
      "BoxModel",
      "BoxModelResult",
      "generate_box_model",
      "UIStyle",
      "StatePaint",
      "ResolvedStyle",
      "ColorLike",
      "GradientLike",
      "ShadowLike",
      "StateKey",
      "STATE_KEYS",
      "SKIN_STATE_KEYS",
      "Skin",
      "resolve_style",
      "validate_style",
    ],
  },
  {
    id: "animation",
    module: "pygkit.animation",
    guide: "/animation",
    symbols: [
      "AnimationPlayer",
      "AnimationSheet",
      "PackOptions",
      "pack_spritesheet",
    ],
  },
  {
    id: "parallax",
    module: "pygkit.parallax",
    guide: "/parallax",
    symbols: ["ParallaxBackground", "ParallaxLayer", "Camera2D"],
  },
  {
    id: "transitions",
    module: "pygkit.transitions",
    guide: "/transitions",
    symbols: [
      "TransitionRunner",
      "TransitionState",
      "FadeToBlack",
      "FadeFromBlack",
      "Crossfade",
      "Flash",
      "IrisIn",
      "IrisOut",
      "Slide",
      "PixelDissolve",
      "Shake",
    ],
  },
  {
    id: "audio",
    module: "pygkit.audio",
    guide: "/audio",
    symbols: ["SoundManager", "SFX_CHANNELS", "DEFAULT_SFX_CHANNELS"],
  },
  {
    id: "inventory",
    module: "pygkit.inventory",
    guide: "/inventory",
    symbols: [
      "Inventory",
      "InventoryConfig",
      "ItemData",
      "ItemStack",
      "InventoryEvent",
      "RARITY_COLORS",
      "DEFAULT_INVENTORY_CONFIG",
      "AssetCache",
      "get_cache",
      "generate_procedural_icon",
      "render_quantity_text",
      "Tooltip",
      "DragDropState",
      "InventoryWidget",
      "InventoryManager",
    ],
  },
  {
    id: "debug",
    module: "pygkit.debug",
    guide: "/debug",
    symbols: ["Debug", "DebugConfig", "DebugEntry"],
  },
  {
    id: "core",
    module: "pygkit (core)",
    guide: "/core",
    symbols: [
      "Signal",
      "SignalBus",
      "signal",
      "Timer",
      "SimpleInterpolation",
      "lerp",
      "smoothstep",
      "ease_in_out",
      "ease_out",
      "ease_in",
      "load_font",
      "outline",
      "shadow",
      "wrap",
      "render_multiline",
      "fit",
      "Lazy",
      "lazy",
      "resolve",
      "safe_repr",
      "safe_str",
      "Renderable",
      "UIElement",
      "Drawable",
      "Updateable",
      "Clickable",
      "Widget",
    ],
  },
];

export default function ApiIndex() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Public API Index
      </h1>
      <p className="mt-2 text-base text-muted">
        Every symbol in <code className="inline-code">pygkit.__all__</code>{" "}
        grouped by module, linking to its lifecycle guide.
      </p>
      <PageMeta kind="Reference" requires="pygkit 2.3.0" since="2.3.0" />

      <div className="space-y-6">
        {GROUPS.map((g) => (
          <section key={g.id} id={g.id} className="doc-card p-4">
            <div className="flex items-center justify-between gap-2 border-b border-border pb-2.5">
              <h2 className="font-mono text-base font-semibold text-amber">
                {g.module}
              </h2>
              <Link to={g.guide} className="font-mono text-xs text-cyan hover:underline">
                Lifecycle guide →
              </Link>
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {g.symbols.map((sym) => (
                <code
                  key={sym}
                  className="rounded border border-border bg-elevated px-2 py-0.5 font-mono text-xs text-ink/90"
                >
                  {sym}
                </code>
              ))}
            </div>
          </section>
        ))}
      </div>
    </DocPage>
  );
}
