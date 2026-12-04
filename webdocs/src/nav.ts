export type NavItem = {
  to: string;
  label: string;
  badge?: string;
};
export type NavGroup = { title: string; items: NavItem[] };

export const NAV: NavGroup[] = [
  {
    title: "START",
    items: [
      { to: "/", label: "Home" },
      { to: "/install", label: "Install" },
      { to: "/quick-start", label: "Quick Start" },
    ],
  },
  {
    title: "VISUAL",
    items: [
      { to: "/lighting", label: "Lighting", badge: "flagship" },
      { to: "/effects", label: "Effects & Outlines", badge: "2.3" },
      { to: "/ui", label: "UI & HUD" },
      { to: "/animation", label: "Animation" },
      { to: "/parallax", label: "Parallax & Camera" },
      { to: "/transitions", label: "Transitions" },
    ],
  },
  {
    title: "SYSTEMS",
    items: [
      { to: "/audio", label: "Audio" },
      { to: "/inventory", label: "Inventory" },
      { to: "/core", label: "Core: Signals & Utils" },
      { to: "/debug", label: "Debug & Overlay", badge: "2.3" },
    ],
  },
  {
    title: "REFERENCE",
    items: [
      { to: "/examples", label: "Examples Gallery" },
      { to: "/playground", label: "Playground", badge: "live" },
      { to: "/api", label: "API Index" },
    ],
  },
];

export const FLAT: NavItem[] = NAV.flatMap((g) => g.items);
export const VERSION = "2.3.0";
export const REPO = "https://github.com/FluffyBrudy/pygkit";
