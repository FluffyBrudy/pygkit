import type { ParamMap, ParamValue } from "./pyodideRunner";

export type ControlDef =
  | {
      type: "slider";
      key: string;
      label: string;
      min: number;
      max: number;
      step: number;
      unit?: string;
    }
  | {
      type: "toggle";
      key: string;
      label: string;
    }
  | {
      type: "select";
      key: string;
      label: string;
      options: { value: string; label: string }[];
    }
  | {
      type: "color";
      key: string;
      label: string;
    }
  | {
      type: "action";
      action: string;
      label: string;
    };

export type PlaygroundPreset = {
  id: string;
  title: string;
  subtitle: string;
  extra: string;
  guideTo: string;
  staticImage: string;
  canvasSize: [number, number];
  defaults: ParamMap;
  controls: ControlDef[];
  buildCode: (v: ParamMap) => string;
};

function pyVal(v: ParamValue): string {
  if (typeof v === "boolean") return v ? "True" : "False";
  if (typeof v === "number") return Number.isInteger(v) ? `${v}` : v.toFixed(2);
  return JSON.stringify(v);
}

export const PLAYGROUND_PRESETS: PlaygroundPreset[] = [
  {
    id: "lighting",
    title: "Night Scene Lighting",
    subtitle: "Torch, campfire DynamicLight, Spotlight cone, occluders, and fog of war.",
    extra: "lighting",
    guideTo: "/lighting",
    staticImage: "/images/lighting.png",
    canvasSize: [760, 440],
    defaults: {
      scale: 0.5,
      ambient: 0.16,
      explored_dim: 0.35,
      pixelated: false,
      shadows: true,
      fog: true,
      spotlight: true,
      torch_radius: 170,
      torch_intensity: 1.1,
      wind_dir: 270,
      wind_str: 0.6,
    },
    controls: [
      { type: "slider", key: "scale", label: "LightMap.scale", min: 0.25, max: 1.0, step: 0.25 },
      { type: "slider", key: "ambient", label: "Ambient intensity", min: 0.0, max: 0.6, step: 0.02 },
      { type: "slider", key: "explored_dim", label: "explored_dim", min: 0.0, max: 0.8, step: 0.05 },
      { type: "slider", key: "torch_radius", label: "Torch radius", min: 60, max: 260, step: 5, unit: "px" },
      { type: "slider", key: "torch_intensity", label: "Torch intensity", min: 0.0, max: 2.0, step: 0.05 },
      { type: "slider", key: "wind_dir", label: "Campfire wind dir", min: 0, max: 360, step: 15, unit: "°" },
      { type: "slider", key: "wind_str", label: "Campfire wind str", min: 0.0, max: 1.0, step: 0.05 },
      { type: "toggle", key: "pixelated", label: "pixelated" },
      { type: "toggle", key: "shadows", label: "lightmap.shadows" },
      { type: "toggle", key: "fog", label: "Fog memory" },
      { type: "toggle", key: "spotlight", label: "Show Spotlight (tracks mouse)" },
      { type: "action", action: "reset_fog", label: "Reset Explored Fog" },
    ],
    buildCode: (v) => `import asyncio
import math
import pygame
from pygkit.lighting import DynamicLight, LightMap, PointLight, Spotlight, tile_rects

W, H = 760, 440
# Snapshot of current slider values (edited live via PLAYGROUND_PARAMS when using Controls):
DEFAULTS = {
    "scale": ${pyVal(v.scale)},
    "ambient": ${pyVal(v.ambient)},
    "explored_dim": ${pyVal(v.explored_dim)},
    "pixelated": ${pyVal(v.pixelated)},
    "shadows": ${pyVal(v.shadows)},
    "fog": ${pyVal(v.fog)},
    "spotlight": ${pyVal(v.spotlight)},
    "torch_radius": ${pyVal(v.torch_radius)},
    "torch_intensity": ${pyVal(v.torch_intensity)},
    "wind_dir": ${pyVal(v.wind_dir)},
    "wind_str": ${pyVal(v.wind_str)},
}

def p(key):
    return PLAYGROUND_PARAMS.get(key, DEFAULTS[key])

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    scene = pygame.Surface((W, H))

    bg = pygame.Surface((W, H))
    bg.fill((22, 26, 36))
    for y in range(0, H, 32):
        for x in range(0, W, 32):
            c = 34 if ((x // 32 + y // 32) % 2 == 0) else 28
            pygame.draw.rect(bg, (c, c + 4, c + 12), (x, y, 32, 32))
    pygame.draw.rect(bg, (68, 76, 98), (0, 352, W, H - 352))

    walls = [(11, 10), (12, 10), (20, 6), (20, 7), (20, 8), (20, 9)]
    occluders = tile_rects(32, walls)
    for r in occluders:
        pygame.draw.rect(bg, (95, 86, 110), r)
        pygame.draw.rect(bg, (135, 125, 152), r, 2)

    cur_scale = float(p("scale"))
    cur_fog = bool(p("fog"))
    cur_dim = float(p("explored_dim"))

    lightmap = LightMap((W, H), scale=cur_scale, explored_dim=cur_dim if cur_fog else None)
    lightmap.set_occluders(occluders)

    moon = PointLight(radius=220, color=(190, 210, 255), intensity=0.5, cast_shadows=False)
    torch = PointLight(radius=int(p("torch_radius")), color=(255, 190, 120), intensity=float(p("torch_intensity")))
    torch.set_flicker(frequency=8.0, amplitude=0.15, jitter=0.06)
    torch.set_wobble(amplitude=2.5, frequency=1.1)

    camp = DynamicLight(radius=155, color=(255, 165, 85), intensity=1.15, seed=3)
    camp.set_flicker(frequency=7.0, amplitude=0.22, jitter=0.08)

    player_light = PointLight(radius=135, color=(140, 220, 255), intensity=0.9)
    spot = Spotlight(radius=270, cone=0.55, softness=0.18, color=(255, 240, 200), intensity=1.0)

    t = 0.0
    dt = 1.0 / 60.0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        while PLAYGROUND_ACTIONS:
            act = PLAYGROUND_ACTIONS.pop(0)
            if act == "reset_fog":
                lightmap.reset_explored()

        if abs(float(p("scale")) - cur_scale) > 1e-6:
            cur_scale = float(p("scale"))
            lightmap.set_scale(cur_scale)
        if bool(p("fog")) != cur_fog or abs(float(p("explored_dim")) - cur_dim) > 1e-6:
            cur_fog = bool(p("fog"))
            cur_dim = float(p("explored_dim"))
            lightmap.set_explored(cur_dim if cur_fog else None)

        lightmap.set_ambient((24, 30, 60), float(p("ambient")))
        lightmap.pixelated = bool(p("pixelated"))
        lightmap.shadows = bool(p("shadows"))

        r_torch = int(p("torch_radius"))
        if r_torch != torch.radius:
            torch.radius = r_torch
        torch.intensity = float(p("torch_intensity"))
        camp.set_direction(float(p("wind_dir")), float(p("wind_str")))

        t += dt
        scene.blit(bg, (0, 0))
        pygame.draw.rect(scene, (120, 82, 46), (138, 326, 8, 26))
        pygame.draw.circle(scene, (255, 175, 70), (142, 322), 6)
        pygame.draw.circle(scene, (255, 145, 50), (540, 344), 9)

        if PLAYGROUND_MOUSE.get("inside"):
            mx, my = PLAYGROUND_MOUSE["x"], PLAYGROUND_MOUSE["y"]
        else:
            mx = W * 0.5 + math.sin(t * 0.9) * 180
            my = H * 0.48 + math.cos(t * 1.1) * 90

        lightmap.clear()
        moon.render(lightmap, W - 95, 75)
        torch.advance(dt)
        torch.render(lightmap, 142, 322)
        camp.advance(dt)
        camp.render(lightmap, 540, 344)

        px = W * 0.45 + math.sin(t * 0.7) * 160
        py = 240 + math.cos(t * 0.85) * 70
        player_light.render(lightmap, px, py)
        pygame.draw.circle(scene, (130, 215, 255), (int(px), int(py)), 8)

        if p("spotlight"):
            spot.set_direction(math.atan2(my - 65, mx - 60))
            spot.render(lightmap, 60, 65)

        if cur_fog:
            lightmap.reveal(px, py, 110)

        lightmap.apply(scene)
        screen.blit(scene, (0, 0))
        pygame.display.flip()
        await asyncio.sleep(0)
`,
  },
  {
    id: "lighting_fog",
    title: "Fog of War & Clearance",
    subtitle: "Move the cursor across the room to compare dim light memory vs bright clearance.",
    extra: "lighting",
    guideTo: "/lighting#fog-of-war",
    staticImage: "/images/lighting-fog.png",
    canvasSize: [736, 480],
    defaults: {
      explored_dim: 0.35,
      lantern_radius: 170,
      clearance_radius: 105,
      clearance: true,
      lantern: true,
      wall_reveal: true,
    },
    controls: [
      { type: "slider", key: "explored_dim", label: "explored_dim", min: 0.05, max: 0.75, step: 0.05 },
      { type: "slider", key: "lantern_radius", label: "Lantern radius", min: 70, max: 260, step: 10, unit: "px" },
      { type: "slider", key: "clearance_radius", label: "Clearance radius", min: 40, max: 180, step: 10, unit: "px" },
      { type: "toggle", key: "clearance", label: "Clearance trail (reveal)" },
      { type: "toggle", key: "lantern", label: "Lantern light" },
      { type: "toggle", key: "wall_reveal", label: "wall_reveal" },
      { type: "action", action: "reset_fog", label: "Reset Explored Fog" },
    ],
    buildCode: (v) => `import asyncio
import math
import pygame
from pygkit.lighting import LightMap, PointLight, tile_rects

W, H, TILE = 736, 480, 32
COLS, ROWS = W // TILE, H // TILE
DEFAULTS = {
    "explored_dim": ${pyVal(v.explored_dim)},
    "lantern_radius": ${pyVal(v.lantern_radius)},
    "clearance_radius": ${pyVal(v.clearance_radius)},
    "clearance": ${pyVal(v.clearance)},
    "lantern": ${pyVal(v.lantern)},
    "wall_reveal": ${pyVal(v.wall_reveal)},
}

def p(key):
    return PLAYGROUND_PARAMS.get(key, DEFAULTS[key])

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    scene = pygame.Surface((W, H))

    walls = set()
    for x in range(COLS):
        walls.add((x, 0)); walls.add((x, ROWS - 1))
    for y in range(ROWS):
        walls.add((0, y)); walls.add((COLS - 1, y))
    for x in range(4, 10): walls.add((x, 5))
    for y in range(6, 11): walls.add((15, y))
    for cell in ((7, 10), (11, 8), (18, 4), (18, 11)):
        walls.add(cell)

    bg = pygame.Surface((W, H))
    palette = ((94, 70, 54), (88, 80, 60), (62, 74, 86), (68, 82, 64))
    for cy in range(ROWS):
        for cx in range(COLS):
            r = pygame.Rect(cx * TILE, cy * TILE, TILE, TILE)
            if (cx, cy) in walls:
                pygame.draw.rect(bg, (44, 40, 48), r)
                pygame.draw.rect(bg, (74, 68, 82), r, 2)
            else:
                pygame.draw.rect(bg, palette[(cx * 7 + cy * 11) % 4], r)
                pygame.draw.rect(bg, (30, 30, 40), r, 1)

    cur_dim = float(p("explored_dim"))
    lightmap = LightMap((W, H), scale=0.5, explored_dim=cur_dim, wall_reveal=bool(p("wall_reveal")))
    lightmap.set_occluders(tile_rects(TILE, walls))
    lantern = PointLight(radius=int(p("lantern_radius")), color=(255, 200, 130), intensity=1.15)
    lantern.set_flicker(frequency=6.0, amplitude=0.1, jitter=0.04)

    px, py = W * 0.35, H * 0.55
    t = 0.0
    dt = 1.0 / 60.0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        while PLAYGROUND_ACTIONS:
            if PLAYGROUND_ACTIONS.pop(0) == "reset_fog":
                lightmap.reset_explored()

        if abs(float(p("explored_dim")) - cur_dim) > 1e-6:
            cur_dim = float(p("explored_dim"))
            lightmap.set_explored(cur_dim)
        lightmap.wall_reveal = bool(p("wall_reveal"))
        r_lan = int(p("lantern_radius"))
        if r_lan != lantern.radius:
            lantern.radius = r_lan

        t += dt
        if PLAYGROUND_MOUSE.get("inside"):
            tx, ty = PLAYGROUND_MOUSE["x"], PLAYGROUND_MOUSE["y"]
        else:
            tx = W * 0.5 + math.cos(t * 0.8) * 190
            ty = H * 0.5 + math.sin(t * 1.1) * 110
        px += (tx - px) * 0.16
        py += (ty - py) * 0.16

        scene.blit(bg, (0, 0))
        pygame.draw.circle(scene, (255, 220, 140), (int(px), int(py)), 7)

        lightmap.clear()
        if p("lantern"):
            lantern.advance(dt)
            lantern.render(lightmap, px, py)
        if p("clearance"):
            lightmap.reveal(px, py, float(p("clearance_radius")))
        lightmap.apply(scene)

        screen.blit(scene, (0, 0))
        pygame.display.flip()
        await asyncio.sleep(0)
`,
  },
  {
    id: "lighting_walls",
    title: "Wall Reveal & Occluder Merge",
    subtitle: "Toggle wall_reveal and tile_rects(merge=...) to compare thick-wall lighting.",
    extra: "lighting",
    guideTo: "/lighting",
    staticImage: "/images/lighting-walls.png",
    canvasSize: [736, 480],
    defaults: {
      wall_reveal: true,
      merge_occluders: false,
      fog: true,
      lantern_radius: 190,
    },
    controls: [
      { type: "toggle", key: "wall_reveal", label: "wall_reveal (lit wall face)" },
      { type: "toggle", key: "merge_occluders", label: "tile_rects(..., merge=True)" },
      { type: "toggle", key: "fog", label: "Fog memory" },
      { type: "slider", key: "lantern_radius", label: "Lantern radius", min: 80, max: 280, step: 10, unit: "px" },
      { type: "action", action: "reset_fog", label: "Reset Explored Fog" },
    ],
    buildCode: (v) => `import asyncio
import math
import pygame
from pygkit.lighting import LightMap, PointLight, tile_rects

W, H, TILE = 736, 480, 32
COLS, ROWS = W // TILE, H // TILE
DEFAULTS = {
    "wall_reveal": ${pyVal(v.wall_reveal)},
    "merge_occluders": ${pyVal(v.merge_occluders)},
    "fog": ${pyVal(v.fog)},
    "lantern_radius": ${pyVal(v.lantern_radius)},
}

def p(key):
    return PLAYGROUND_PARAMS.get(key, DEFAULTS[key])

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    scene = pygame.Surface((W, H))

    walls = set()
    for x in range(COLS):
        walls.add((x, 0)); walls.add((x, ROWS - 1))
    for y in range(ROWS):
        walls.add((0, y)); walls.add((COLS - 1, y))
    # Thick 4x4 block: merge=False lights only the front row.
    for y in range(4, 8):
        for x in range(4, 10):
            walls.add((x, y))
    for y in range(2, 10):
        if y not in (6, 7):
            walls.add((15, y))

    bg = pygame.Surface((W, H))
    for cy in range(ROWS):
        for cx in range(COLS):
            r = pygame.Rect(cx * TILE, cy * TILE, TILE, TILE)
            if (cx, cy) in walls:
                pygame.draw.rect(bg, (52, 48, 60), r)
                pygame.draw.rect(bg, (90, 84, 104), r, 2)
            else:
                c = (82, 70, 58) if (cx + cy) % 2 == 0 else (66, 74, 84)
                pygame.draw.rect(bg, c, r)

    cur_merge = bool(p("merge_occluders"))
    cur_fog = bool(p("fog"))
    lightmap = LightMap((W, H), scale=0.5, explored_dim=0.35 if cur_fog else None, wall_reveal=bool(p("wall_reveal")))
    lightmap.set_occluders(tile_rects(TILE, walls, merge=cur_merge))
    lantern = PointLight(radius=int(p("lantern_radius")), color=(255, 205, 135), intensity=1.15)

    px, py = W * 0.52, H * 0.68
    t = 0.0
    dt = 1.0 / 60.0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        while PLAYGROUND_ACTIONS:
            if PLAYGROUND_ACTIONS.pop(0) == "reset_fog":
                lightmap.reset_explored()

        if bool(p("merge_occluders")) != cur_merge:
            cur_merge = bool(p("merge_occluders"))
            lightmap.set_occluders(tile_rects(TILE, walls, merge=cur_merge))
        if bool(p("fog")) != cur_fog:
            cur_fog = bool(p("fog"))
            lightmap.set_explored(0.35 if cur_fog else None)

        lightmap.wall_reveal = bool(p("wall_reveal"))
        r_lan = int(p("lantern_radius"))
        if r_lan != lantern.radius:
            lantern.radius = r_lan

        t += dt
        if PLAYGROUND_MOUSE.get("inside"):
            tx, ty = PLAYGROUND_MOUSE["x"], PLAYGROUND_MOUSE["y"]
        else:
            tx = W * 0.5 + math.sin(t * 0.7) * 180
            ty = H * 0.65 + math.cos(t * 0.9) * 80
        px += (tx - px) * 0.16
        py += (ty - py) * 0.16

        scene.blit(bg, (0, 0))
        pygame.draw.circle(scene, (255, 225, 150), (int(px), int(py)), 7)

        lightmap.clear()
        lantern.render(lightmap, px, py)
        if cur_fog:
            lightmap.reveal(px, py, 105)
        lightmap.apply(scene)

        screen.blit(scene, (0, 0))
        pygame.display.flip()
        await asyncio.sleep(0)
`,
  },
  {
    id: "effects",
    title: "Sprite Outlines & Glow",
    subtitle: "Adjust rim thickness, blur glow, alpha, color, and lit vs emissive draw order.",
    extra: "effects",
    guideTo: "/effects",
    staticImage: "/images/effects-outlines.png",
    canvasSize: [736, 480],
    defaults: {
      outlines: true,
      emissive: true,
      lightmap: true,
      thickness: 2,
      glow: 4,
      alpha: 240,
      rim_color: "#78dcff",
    },
    controls: [
      { type: "toggle", key: "emissive", label: "Emissive (draw after apply)" },
      { type: "toggle", key: "lightmap", label: "Enable LightMap" },
      { type: "toggle", key: "outlines", label: "Show outlines" },
      { type: "slider", key: "thickness", label: "thickness", min: 1, max: 6, step: 1, unit: "px" },
      { type: "slider", key: "glow", label: "glow radius", min: 0, max: 10, step: 1, unit: "px" },
      { type: "slider", key: "alpha", label: "alpha", min: 40, max: 255, step: 5 },
      { type: "color", key: "rim_color", label: "Rim color" },
    ],
    buildCode: (v) => `import asyncio
import math
import pygame
from pygkit.effects import SpriteOutline
from pygkit.lighting import LightMap, PointLight, tile_rects

W, H, TILE = 736, 480, 32
DEFAULTS = {
    "outlines": ${pyVal(v.outlines)},
    "emissive": ${pyVal(v.emissive)},
    "lightmap": ${pyVal(v.lightmap)},
    "thickness": ${pyVal(v.thickness)},
    "glow": ${pyVal(v.glow)},
    "alpha": ${pyVal(v.alpha)},
    "rim_color": ${pyVal(v.rim_color)},
}

def p(key):
    return PLAYGROUND_PARAMS.get(key, DEFAULTS[key])

def make_hero():
    s = pygame.Surface((36, 42), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (220, 200, 165), (10, 4, 16, 14))
    pygame.draw.rect(s, (80, 120, 175), (8, 18, 20, 16), border_radius=4)
    pygame.draw.rect(s, (55, 70, 95), (10, 34, 6, 8))
    pygame.draw.rect(s, (55, 70, 95), (20, 34, 6, 8))
    return s

def make_gem(color):
    s = pygame.Surface((26, 26), pygame.SRCALPHA)
    pygame.draw.polygon(s, color, [(13, 2), (24, 13), (13, 24), (2, 13)])
    return s

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    scene = pygame.Surface((W, H))

    bg = pygame.Surface((W, H))
    for cy in range(H // TILE):
        for cx in range(W // TILE):
            c = (48, 56, 70) if (cx + cy) % 2 == 0 else (40, 46, 58)
            pygame.draw.rect(bg, c, (cx * TILE, cy * TILE, TILE, TILE))

    walls = [(6, 5), (7, 5), (8, 5), (15, 8), (15, 9), (15, 10)]
    occluders = tile_rects(TILE, walls)
    for r in occluders:
        pygame.draw.rect(bg, (32, 34, 42), r)
        pygame.draw.rect(bg, (75, 80, 95), r, 2)

    hero = make_hero()
    gems = [(make_gem((240, 120, 255)), 560, 150), (make_gem((255, 195, 75)), 560, 340)]

    cur_thick = int(p("thickness"))
    cur_glow = int(p("glow"))
    cur_col = str(p("rim_color"))
    hero_outline = SpriteOutline(cur_col, thickness=cur_thick, glow=cur_glow, alpha=int(p("alpha")))
    gem_outline = SpriteOutline((255, 210, 90), thickness=2, glow=3)

    lightmap = LightMap((W, H), scale=0.5, explored_dim=0.25)
    lightmap.set_ambient((16, 18, 30), 0.1)
    lightmap.set_occluders(occluders)
    lantern = PointLight(radius=190, color=(255, 215, 155), intensity=1.1)

    px, py = 260.0, 250.0
    t = 0.0
    dt = 1.0 / 60.0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        if int(p("thickness")) != cur_thick:
            cur_thick = int(p("thickness"))
            hero_outline.thickness = cur_thick
        if int(p("glow")) != cur_glow:
            cur_glow = int(p("glow"))
            hero_outline.glow = cur_glow
        if str(p("rim_color")) != cur_col:
            cur_col = str(p("rim_color"))
            hero_outline.color = cur_col
            hero_outline.glow_color = cur_col

        t += dt
        if PLAYGROUND_MOUSE.get("inside"):
            tx, ty = PLAYGROUND_MOUSE["x"], PLAYGROUND_MOUSE["y"]
        else:
            tx = 320 + math.sin(t * 0.8) * 140
            ty = 250 + math.cos(t * 1.1) * 90
        px += (tx - px) * 0.16
        py += (ty - py) * 0.16

        scene.blit(bg, (0, 0))
        for gem, gx, gy in gems:
            if p("outlines") and not p("emissive"):
                gem_outline.draw(scene, gem, gx, gy)
            scene.blit(gem, gem.get_rect(center=(gx, gy)))

        if p("outlines") and not p("emissive"):
            hero_outline.draw(scene, hero, px, py, alpha=int(p("alpha")))
        scene.blit(hero, hero.get_rect(center=(int(px), int(py))))

        if p("lightmap"):
            lightmap.clear()
            lantern.render(lightmap, px, py)
            lightmap.reveal(px, py, 95)
            lightmap.apply(scene)

        if p("outlines") and p("emissive"):
            for gem, gx, gy in gems:
                gem_outline.draw(scene, gem, gx, gy)
            hero_outline.draw(scene, hero, px, py, alpha=int(p("alpha")))

        screen.blit(scene, (0, 0))
        pygame.display.flip()
        await asyncio.sleep(0)
`,
  },
  {
    id: "ui",
    title: "HUD Bars & Cooldowns",
    subtitle: "Interactive ProgressBarUI, CooldownOverlay, HBox, and AnchorLayout.",
    extra: "ui",
    guideTo: "/ui",
    staticImage: "/images/ui.png",
    canvasSize: [640, 380],
    defaults: {
      hp: 0.75,
      mana: 0.45,
      disabled: false,
    },
    controls: [
      { type: "slider", key: "hp", label: "HP progress", min: 0.0, max: 1.0, step: 0.05 },
      { type: "slider", key: "mana", label: "Mana progress", min: 0.0, max: 1.0, step: 0.05 },
      { type: "toggle", key: "disabled", label: "Disable skill overlays" },
      { type: "action", action: "dash", label: "Trigger Dash (3s)" },
      { type: "action", action: "shield", label: "Trigger Shield (5s)" },
    ],
    buildCode: (v) => `import asyncio
import pygame
from pygkit.ui import AnchorLayout, CooldownOverlay, HBox, ProgressBarUI
from pygkit.utils import Timer

W, H = 640, 380
DEFAULTS = {
    "hp": ${pyVal(v.hp)},
    "mana": ${pyVal(v.mana)},
    "disabled": ${pyVal(v.disabled)},
}

def p(key):
    return PLAYGROUND_PARAMS.get(key, DEFAULTS[key])

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))

    hp_bar = ProgressBarUI(width=300, height=20, style={"fg": (220, 60, 60), "bg": (60, 20, 20)})
    mana_bar = ProgressBarUI(width=300, height=14, style={"fg": (60, 120, 220), "bg": (15, 30, 60)})

    dash_timer = Timer(3.0)
    shield_timer = Timer(5.0)
    ult_timer = Timer(8.0, start_finished=True)

    dash_cd = CooldownOverlay(dash_timer, 56, style={"border": (100, 200, 255), "radius": 6}, border_width=2)
    shield_cd = CooldownOverlay(shield_timer, 56, style={"border": (255, 220, 60), "radius": 6}, border_width=2)
    ult_cd = CooldownOverlay(ult_timer, 56, style={"border": (255, 80, 120), "radius": 6}, border_width=2)

    skills = HBox(gap=14)
    skills.add(dash_cd)
    skills.add(shield_cd)
    skills.add(ult_cd)
    hud = AnchorLayout(pygame.Rect(0, 0, W, H))
    hud.add(skills, anchor="bottomleft", offset=(24, -40))

    dt = 1.0 / 60.0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        while PLAYGROUND_ACTIONS:
            act = PLAYGROUND_ACTIONS.pop(0)
            if act == "dash":
                dash_timer.reset()
            elif act == "shield":
                shield_timer.reset()

        hp_bar.set_progress(float(p("hp")))
        mana_bar.set_progress(float(p("mana")))
        dis = bool(p("disabled"))
        dash_cd.disabled = dis
        shield_cd.disabled = dis
        ult_cd.disabled = dis

        hp_bar.update(dt)
        mana_bar.update(dt)
        dash_timer.update(dt)
        shield_timer.update(dt)
        ult_timer.update(dt)
        hud.update(dt)

        screen.fill((22, 26, 36))
        hp_bar.render(screen, (24, 24))
        mana_bar.render(screen, (24, 54))
        hud.render(screen)
        pygame.display.flip()
        await asyncio.sleep(0)
`,
  },
  {
    id: "animation",
    title: "Mixed-Size Spritesheets",
    subtitle: "Switch between 32px idle and 48px run sheets in one AnimationPlayer.",
    extra: "animation",
    guideTo: "/animation",
    staticImage: "/images/animation.png",
    canvasSize: [520, 340],
    defaults: {
      state: "run",
      fps: 10,
      paused: false,
    },
    controls: [
      {
        type: "select",
        key: "state",
        label: "State",
        options: [
          { value: "idle", label: "idle (32x32)" },
          { value: "run", label: "run (48x48)" },
        ],
      },
      { type: "slider", key: "fps", label: "FPS", min: 2, max: 24, step: 1 },
      { type: "toggle", key: "paused", label: "Paused" },
      { type: "action", action: "reset", label: "Reset Frame" },
    ],
    buildCode: (v) => `import asyncio
import math
import pygame
from pygkit.animation import AnimationPlayer, AnimationSheet

W, H, GROUND_Y = 520, 340, 270
DEFAULTS = {
    "state": ${pyVal(v.state)},
    "fps": ${pyVal(v.fps)},
    "paused": ${pyVal(v.paused)},
}

def p(key):
    return PLAYGROUND_PARAMS.get(key, DEFAULTS[key])

def build_idle():
    cell = 32
    surf = pygame.Surface((cell * 4, cell), pygame.SRCALPHA)
    for i in range(4):
        cx = i * cell + cell // 2
        r = 8 + (i % 2) * 2
        pygame.draw.circle(surf, (90, 210, 130), (cx, cell - r - 5), r)
        pygame.draw.circle(surf, (20, 40, 30), (cx - 3, cell - r - 7), 2)
        pygame.draw.circle(surf, (20, 40, 30), (cx + 3, cell - r - 7), 2)
    return AnimationSheet(surf, rows=1, cols=4)

def build_run():
    cell = 48
    surf = pygame.Surface((cell * 6, cell), pygame.SRCALPHA)
    for i in range(6):
        cx = i * cell + cell // 2
        bob = int(math.sin(i / 6 * math.tau) * 5)
        cy = cell - 16 + bob
        pygame.draw.circle(surf, (245, 150, 75), (cx, cy), 12)
        lean = 6 if i < 3 else -6
        pygame.draw.line(surf, (245, 150, 75), (cx, cy + 10), (cx + lean, cy + 22), 3)
    return AnimationSheet(surf, rows=1, cols=6)

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    idle_sheet = build_idle()
    run_sheet = build_run()

    def make_player(fps):
        pl = AnimationPlayer(fps=fps, loop=True)
        pl.play("idle", idle_sheet)
        pl.play("run", run_sheet)
        pl.play(str(p("state")))
        return pl

    cur_fps = float(p("fps"))
    player = make_player(cur_fps)
    dt = 1.0 / 60.0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        if abs(float(p("fps")) - cur_fps) > 1e-6:
            cur_fps = float(p("fps"))
            player = make_player(cur_fps)

        if str(p("state")) != player.state:
            player.play(str(p("state")))

        while PLAYGROUND_ACTIONS:
            if PLAYGROUND_ACTIONS.pop(0) == "reset":
                player.reset()

        if bool(p("paused")) and not player.paused:
            player.pause()
        elif not bool(p("paused")) and player.paused:
            player.resume()

        player.update(dt)
        screen.fill((22, 26, 36))
        pygame.draw.rect(screen, (44, 52, 68), (0, GROUND_Y, W, H - GROUND_Y))
        img = player.image
        if img is not None:
            screen.blit(img, img.get_rect(midbottom=(W // 2, GROUND_Y)))
        pygame.display.flip()
        await asyncio.sleep(0)
`,
  },
  {
    id: "parallax",
    title: "Parallax Factor Lab",
    subtitle: "Compare zero, overdrive (>1.0), and reverse (<0) layer factors and anchors.",
    extra: "parallax",
    guideTo: "/parallax",
    staticImage: "/images/parallax-factors.png",
    canvasSize: [640, 360],
    defaults: {
      preset: "cruise",
      anchor: "bottom",
      speed: 120,
    },
    controls: [
      {
        type: "select",
        key: "preset",
        label: "Factor set",
        options: [
          { value: "cruise", label: "Cruise (0.0 / 0.5 / 1.0)" },
          { value: "overdrive", label: "Overdrive + reverse (1.6 / 0.5 / -0.4)" },
          { value: "vertical", label: "Vertical drift (0.2,0.3 / 0.5,0 / 1.0,0.6)" },
        ],
      },
      {
        type: "select",
        key: "anchor",
        label: "Anchor",
        options: [
          { value: "top", label: "top" },
          { value: "center", label: "center" },
          { value: "bottom", label: "bottom" },
        ],
      },
      { type: "slider", key: "speed", label: "Camera speed", min: 0, max: 240, step: 15, unit: "px/s" },
    ],
    buildCode: (v) => `import asyncio
import pygame
from pygkit.parallax import ParallaxBackground, ParallaxLayer

W, H = 640, 360
DEFAULTS = {
    "preset": ${pyVal(v.preset)},
    "anchor": ${pyVal(v.anchor)},
    "speed": ${pyVal(v.speed)},
}

def p(key):
    return PLAYGROUND_PARAMS.get(key, DEFAULTS[key])

def band(w, h, base, mark):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill(base)
    for x in range(0, w, 32):
        pygame.draw.rect(s, mark, (x, h // 2 - 6, 16, 12))
    return s

SETS = {
    "cruise": [(0.0, 0.0), (0.5, 0.0), (1.0, 0.0)],
    "overdrive": [(1.6, 0.0), (0.5, 0.0), (-0.4, 0.0)],
    "vertical": [(0.2, 0.3), (0.5, 0.0), (1.0, 0.6)],
}

def make_bg(preset, anchor):
    factors = SETS[preset]
    art = [
        band(220, 120, (32, 26, 68, 255), (96, 86, 168, 255)),
        band(300, 150, (30, 74, 94, 255), (82, 156, 178, 255)),
        band(360, 96, (112, 82, 52, 255), (176, 136, 84, 255)),
    ]
    return ParallaxBackground([
        ParallaxLayer(img, factor=f, y_mode="tile", anchor=anchor)
        for img, f in zip(art, factors)
    ])

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    cur_preset = str(p("preset"))
    cur_anchor = str(p("anchor"))
    bg = make_bg(cur_preset, cur_anchor)

    cam_x, cam_y, t = 0.0, 0.0, 0.0
    dt = 1.0 / 60.0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        if str(p("preset")) != cur_preset or str(p("anchor")) != cur_anchor:
            cur_preset = str(p("preset"))
            cur_anchor = str(p("anchor"))
            bg = make_bg(cur_preset, cur_anchor)

        t += dt
        cam_x += float(p("speed")) * dt
        cam_y = 60 + (40 * t) % 120
        screen.fill((12, 14, 24))
        bg.render(screen, cam_x, cam_y)
        pygame.display.flip()
        await asyncio.sleep(0)
`,
  },
  {
    id: "transitions",
    title: "Scene Transitions",
    subtitle: "Pick a transition type and duration, then trigger it between Scene A and Scene B.",
    extra: "transitions",
    guideTo: "/transitions",
    staticImage: "/images/transitions.png",
    canvasSize: [640, 400],
    defaults: {
      kind: "iris",
      duration: 0.6,
    },
    controls: [
      {
        type: "select",
        key: "kind",
        label: "Transition",
        options: [
          { value: "fade", label: "FadeToBlack + FadeFromBlack" },
          { value: "crossfade", label: "Crossfade" },
          { value: "flash", label: "Flash" },
          { value: "iris", label: "IrisIn + IrisOut" },
          { value: "slide", label: "Slide (left)" },
          { value: "dissolve", label: "PixelDissolve" },
          { value: "shake", label: "Shake + Crossfade" },
        ],
      },
      { type: "slider", key: "duration", label: "Duration", min: 0.2, max: 1.5, step: 0.1, unit: "s" },
      { type: "action", action: "trigger", label: "Trigger Transition" },
    ],
    buildCode: (v) => `import asyncio
import pygame
from pygkit.transitions import (
    Crossfade,
    FadeFromBlack,
    FadeToBlack,
    Flash,
    IrisIn,
    IrisOut,
    PixelDissolve,
    Shake,
    Slide,
    TransitionRunner,
)

W, H = 640, 400
DEFAULTS = {
    "kind": ${pyVal(v.kind)},
    "duration": ${pyVal(v.duration)},
}

def p(key):
    return PLAYGROUND_PARAMS.get(key, DEFAULTS[key])

def make_scene(bg_color, grid_color):
    surf = pygame.Surface((W, H))
    surf.fill(bg_color)
    for y in range(0, H, 40):
        for x in range(0, W, 40):
            pygame.draw.rect(surf, grid_color, (x, y, 40, 40), 1)
    pygame.draw.circle(surf, grid_color, (W // 2, H // 2), 68, 4)
    return surf

def make_runner(kind):
    return {
        "fade": TransitionRunner(FadeToBlack(), FadeFromBlack()),
        "crossfade": TransitionRunner(Crossfade(), None),
        "flash": TransitionRunner(Flash(), None),
        "iris": TransitionRunner(IrisIn(), IrisOut()),
        "slide": TransitionRunner(Slide("left"), None),
        "dissolve": TransitionRunner(PixelDissolve(16), None),
        "shake": TransitionRunner(Shake(intensity=12), Crossfade()),
    }[kind]

async def main():
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    current = make_scene((36, 48, 72), (140, 175, 235))
    nxt = make_scene((72, 38, 52), (235, 145, 175))

    cur_kind = str(p("kind"))
    runner = make_runner(cur_kind)
    runner.start_out(float(p("duration")))
    triggered = True

    dt = 1.0 / 60.0
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                return

        if str(p("kind")) != cur_kind:
            cur_kind = str(p("kind"))
            runner = make_runner(cur_kind)
            runner.start_out(float(p("duration")))
            triggered = True

        while PLAYGROUND_ACTIONS:
            if PLAYGROUND_ACTIONS.pop(0) == "trigger":
                runner.reset()
                runner.start_out(float(p("duration")))
                triggered = True

        if triggered:
            runner.update(dt)
            if runner.done_out:
                current, nxt = nxt, current
                runner.start_in(float(p("duration")))
            runner.render(screen, current, nxt)
            if runner.done:
                triggered = False
                runner.reset()
        else:
            screen.blit(current, (0, 0))

        pygame.display.flip()
        await asyncio.sleep(0)
`,
  },
];

export const PRESET_BY_ID = new Map(PLAYGROUND_PRESETS.map((p) => [p.id, p]));
