# pygkit

General-purpose Pygame CE runtime kit: UI widgets, audio management, timers, interpolation, and utilities.

## Quick Start

```python
import pygkit
```

## Features

- **UI**: Box-model widgets with plugin compositing — progress bars, cooldown overlays, containers, dialog system, buttons, menubar container, anchor/row/grid placement helpers
- **Events**: Menubar/Container route mouse events to nested layouts; hit-testing is active from the first rendered frame
- **Animation**: Multi-state `AnimationPlayer` where every state owns its own spritesheet — mixed image sizes and grids (e.g. `idle_spritesheet.png` vs `run_spritesheet.png`) in one player; pure image API, no JSON
- **Dialog**: Typewriter effect with customizable speeds, speaker names, and progress indicators
- **Inventory**: Grid-based item management with stacking, weight tracking, events, and serialization
- **Audio**: SoundManager with channel pools, kind/key addressing, volume buses, fades
- **Lighting**: low-resolution light map pipeline (`LightMap`), point lights
  with flicker, wind-reactive `DynamicLight` flames, and cone `Spotlight` —
  rect occlusion, wall-surface reveal, persistent fog-of-war memory,
  fades/wobble/light groups, full RGB/RGBA blend modes, and reusable
  scratch surfaces
- **Effects**: cached sprite silhouette outlines with optional glow —
  follows holes and disconnected parts, and works with or without the
  light map
- **Transitions**: Screen transitions with fade, wipe, and custom effects
- **Debug**: lazily loaded `Debug` session with coalesced logfmt/JSONL
  logs, lazy HUD watches, and an immediate-mode overlay whose draw calls
  are queued and flushed by one `debug.render(screen)` call before
  `display.flip()`
- **Utils**: Timer, interpolation/easing functions, lazy debug values

## Debug overlay

```python
from pygkit import Debug

debug = Debug(file="debug.log", coalesce="session")
debug.set_camera(camera)          # enables space="world"
debug.watch("player/pos", lambda: (hero.x, hero.y))

while running:
    ...
    debug.rect(hero.hitbox, color="red", space="world")
    debug.render(screen)          # last call before display.flip()
    pygame.display.flip()
```

Call `render` on the final presentation surface (after any scaling or
letterboxing), so the overlay is not scaled with the scene and stays on top.
Call `debug.handle_event(event)` in your event loop to enable F3/F4/F5.
`debug.log(...)`, `debug.event(...)`, `debug.watch(...)`, and the draw
helpers are cheap when disabled. Repeated entries are grouped with counts
in the file and in the on-screen log panel; events group by event name and
call site by default, and `key=` groups the same event across call sites.
`Debug` reads lazy values only when logging is enabled (or the HUD is
visible). Use `file_format="jsonl"` for one JSON object per line. Toggle
HUD, log panel, and shapes with F3/F4/F5.

## Lighting

```python
from pygkit.lighting import LightMap, PointLight, tile_rects

lightmap = LightMap((800, 600), scale=0.5, explored_dim=0.35)
lightmap.set_ambient((20, 25, 40), 0.15)
lightmap.set_occluders(tile_rects((32, 32), solid_cells))

torch = PointLight(radius=140, color=(255, 190, 120))
torch.set_flicker(frequency=8.0, amplitude=0.2, seed=1.0)

while running:
    lightmap.clear()
    torch.render(lightmap, player.x, player.y)
    lightmap.reveal(player.x, player.y, 96)
    lightmap.apply(scene)
```

`tile_rects` turns solid `(column, row)` cells into scene-space rectangles;
any collision system can pass its own `pygame.Rect` list to
`set_occluders` instead. Lights cast hard shadows by default; set
`light.cast_shadows = False` for moonlight or ambient-style lights, or
`lightmap.shadows = False` to disable all light shadows.

Walls touched by light are drawn on their visible face by default
(`wall_reveal=True`), while the space behind each wall stays shadowed.
Set `lightmap.wall_reveal = False` for the original fully dark wall
footprint, or pass `wall_reveal=False` to one `reveal()` call. Use
per-tile occluders (`tile_rects(..., merge=False)`) when a thick wall
should reveal only its front row instead of the whole merged block.

`explored_dim` enables persistent fog-of-war memory: areas stay dimly
visible after a light leaves, while unexplored areas stay dark. Current
lights are remembered separately from ambient, so ambient light does not
reveal the map. Call `lightmap.reset_explored()` when loading a new level.
For pitch-black unexplored areas, keep ambient at `0`.

`reveal()` adds a persistent clearance brush that is independent of
lights. Call it each frame for the player, or once for a discovered room.
Clearance is stored separately from light-derived memory, so the original
tiles show at the brush color instead of being dimmed by `explored_dim`
(white = full brightness; pass a darker color for a dimmer reveal).
Occluders block it by default (`walls=False` ignores them), and
`current=True` also adds it to the current light layer. Call
`lightmap.clear_clearance()` to forget reveals while keeping light memory.

For an interactive example, run `python examples/lighting_fog_demo.py`:
move the mouse to explore, `F` toggles clearance, `L` toggles the lantern,
and `X` resets explored memory.

For a wall-reveal comparison, run `python examples/lighting_walls_demo.py`:
move the mouse to guide the lantern and press `W` to switch between lit
wall faces and the fully dark wall footprint.

Lights also support smooth property changes and organic motion:

```python
torch.fade_to(0.0, duration=0.4)
torch.radius_to(220, duration=0.8)
torch.color_to((255, 120, 80), duration=0.6)
torch.set_wobble(amplitude=2.5, frequency=1.1)
torch.advance(dt)  # drives flicker, wobble, and tweens
```

`LightGroup` pairs lights with static positions or position callables and
updates/renders them together:

```python
group = LightGroup()
group.add(torch, 120, 300)
group.add(player_light, lambda: (player.x, player.y))
group.update(dt)
group.render(lightmap)
```

## Sprite outlines

`SpriteOutline` builds a silhouette rim from the sprite's alpha mask and
caches it per sprite. Drawing a stable sprite costs one rim blit and,
optionally, one additive glow blit:

```python
from pygkit.effects import SpriteOutline

outline = SpriteOutline(
    (120, 220, 255),
    thickness=2,
    glow=4,
    glow_color=(50, 150, 255),
)

# Emissive: draw after the light map, so it stays readable in darkness.
lightmap.apply(scene)
outline.draw(scene, player_sprite, player.x, player.y)

# Lit: draw before the light map, so lighting dims it.
# outline.draw(scene, player_sprite, player.x, player.y)
# lightmap.apply(scene)
```

The rim includes holes and disconnected parts. Use `key=` when one surface
is reused for different animation frames, or call `clear_cache()` after
mutating a sprite in place. `outline_surface()` returns a one-shot padded
surface, and `outline_points()` wraps `Mask.outline()` for effects that
need a single contour point list.

For an interactive example, run `python examples/effects_outline_demo.py`:
move the mouse, `O` toggles outlines, `L` toggles the light map, and `E`
switches between emissive and lit outlines.

## Installation

```bash
pip install pygkit            # core: signals, utils, protocols
pip install "pygkit[ui]"      # widgets, dialog, cooldowns
pip install "pygkit[all]"     # everything
```

Available extras: `ui`, `audio`, `animation`, `lighting`,
`transitions`, `inventory`, `parallax`, `debug`, `effects`, `all`.
`import pygkit` alone loads core only; subsystems load lazily on first use.

> Extra: lightning idea was extended version of [https://www.youtube.com/watch?v=LN7u20H7zK4](https://www.youtube.com/watch?v=LN7u20H7zK4) which was my first attempt of making lightning after learning blend modes.
