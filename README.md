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
  full RGB/RGBA blend modes, allocation-free per frame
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

## Installation

```bash
pip install pygkit            # core: signals, utils, protocols
pip install "pygkit[ui]"      # widgets, dialog, cooldowns
pip install "pygkit[all]"     # everything
```

Available extras: `ui`, `audio`, `animation`, `lighting`,
`transitions`, `inventory`, `parallax`, `debug`, `all`. `import pygkit`
alone loads core only; subsystems load lazily on first use.

> Extra: lightning idea was extended version of [https://www.youtube.com/watch?v=LN7u20H7zK4](https://www.youtube.com/watch?v=LN7u20H7zK4) which was my first attempt of making lightning after learning blend modes.
