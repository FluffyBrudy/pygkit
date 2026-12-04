export const SITE_URL = "https://pygkit.vercel.app";

export const SITE_DESCRIPTION =
  "pygkit documentation: recipe-first Pygame CE runtime kit for 2D lighting, sprite outlines, UI widgets, animation, parallax, transitions, audio, inventory, and debugging.";

export type Seo = { title: string; description: string };

export const SEO: Record<string, Seo> = {
  "/": {
    title: "pygkit — Pygame CE runtime kit docs",
    description:
      "What do you want to build? Recipe-first guides, draw-order pipelines, and troubleshooting tables for pygkit 2.3.0.",
  },
  "/install": {
    title: "Install — pygkit docs",
    description:
      "pip install pygkit, optional extras, and lazy subsystem imports in pygkit 2.3.0.",
  },
  "/quick-start": {
    title: "Quick Start — pygkit docs",
    description:
      "One complete runnable Pygame CE game loop wiring core timers, UI, and lighting.",
  },
  "/lighting": {
    title: "2D Lighting & Fog of War — pygkit docs",
    description:
      "LightMap, PointLight, Spotlight, DynamicLight, LightGroup, rect occlusion, wall reveal, fog memory, and troubleshooting.",
  },
  "/effects": {
    title: "Sprite Outlines & Glow — pygkit docs",
    description:
      "SpriteOutline, outline_surface, and outline_points: cached silhouette rims, outer glow, and lit vs emissive draw order.",
  },
  "/ui": {
    title: "UI Widgets & Layout — pygkit docs",
    description:
      "Button, Panel, Container, Menubar, ProgressBarUI, CooldownOverlay, DialogBox, AnchorLayout, HBox/VBox/GridBox, and UIStyle.",
  },
  "/animation": {
    title: "AnimationPlayer & Sheets — pygkit docs",
    description:
      "Multi-sheet AnimationPlayer, mixed cell sizes, AnimationSheet.load, pack_spritesheet, and dt in seconds.",
  },
  "/parallax": {
    title: "Parallax & Camera2D — pygkit docs",
    description:
      "ParallaxBackground, ParallaxLayer wrap modes and factors, and Camera2D follow, deadzone, bounds, and shake.",
  },
  "/transitions": {
    title: "Screen Transitions — pygkit docs",
    description:
      "TransitionRunner, FadeToBlack, FadeFromBlack, Crossfade, Flash, IrisIn/IrisOut, Slide, PixelDissolve, and Shake.",
  },
  "/audio": {
    title: "Audio & SoundManager — pygkit docs",
    description:
      "SoundManager channel pools, main vs sfx volume buses, fades, and troubleshooting.",
  },
  "/inventory": {
    title: "Inventory System — pygkit docs",
    description:
      "InventoryConfig, ItemData, Inventory stacking and weight limits, InventoryWidget, and InventoryManager.",
  },
  "/core": {
    title: "Core: Signals, Timers, Easing & Text — pygkit docs",
    description:
      "Eagerly loaded pygkit core: Signal, SignalBus, Timer, SimpleInterpolation, easing functions, text helpers, and protocols.",
  },
  "/debug": {
    title: "Debug Overlay & Logging — pygkit docs",
    description:
      "Debug session, lazy watch() values, coalesced logfmt/JSONL logs, world-space shapes, and F3/F4/F5 overlay controls.",
  },
  "/examples": {
    title: "Examples Gallery — pygkit docs",
    description:
      "Real captured screenshots, run commands, and keyboard controls for all pygkit example scripts.",
  },
  "/playground": {
    title: "Interactive Playground — pygkit docs",
    description:
      "Run pygkit live in the browser via Pyodide + pygame-ce with interactive parameter sliders and editable Python.",
  },
  "/api": {
    title: "Public API Index — pygkit docs",
    description:
      "Concise public API index grouped by subsystem for pygkit 2.3.0.",
  },
};

export const SITEMAP_ROUTES: { path: string; priority: string }[] = [
  { path: "/", priority: "1.0" },
  { path: "/install", priority: "0.8" },
  { path: "/quick-start", priority: "0.9" },
  { path: "/lighting", priority: "1.0" },
  { path: "/effects", priority: "0.9" },
  { path: "/ui", priority: "0.8" },
  { path: "/animation", priority: "0.8" },
  { path: "/parallax", priority: "0.8" },
  { path: "/transitions", priority: "0.8" },
  { path: "/audio", priority: "0.7" },
  { path: "/inventory", priority: "0.7" },
  { path: "/core", priority: "0.7" },
  { path: "/debug", priority: "0.8" },
  { path: "/examples", priority: "0.8" },
  { path: "/playground", priority: "0.9" },
  { path: "/api", priority: "0.8" },
];
