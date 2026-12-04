# pygkit Web Docs Brief for Gemini

You are building the first real documentation site for `pygkit`.

`pygkit` is a general-purpose Pygame CE runtime kit made of independent,
composable subsystems (lighting, sprite outlines, UI, animation, parallax,
transitions, audio, inventory, debug, plus core signals/timers/easing/text). Most
of its value is in **stateful visual pipelines**: configure something, handle
events, update it with `dt`, and render it in the right order. A wrong draw
order or a silently inert option produces "nothing happens", and that is the
main documentation problem to solve.

Read this entire brief before writing. Then read the source files listed in
section 2. Do not infer APIs from the README alone.

---

## 0. What you are building

Create a user-facing web docs site for `pygkit` that is fast to scan, easy to
navigate, and practical to copy from.

The site must answer, quickly:

1. What can I build with this package?
2. Which subsystem do I need (and how do two subsystems combine when needed)?
3. What is the smallest correct example?
4. What does each config knob change visually?
5. What is the exact configure -> event -> update -> render order?
6. If I see nothing, what did I configure wrong?
7. Where is the full runnable demo?

This is not an API dump. It is a recipe-first visual manual.

**Recommended deliverable:** a `webdocs/` directory using Vite + React +
TypeScript + Tailwind, deployed on Vercel. The sibling
`/Users/upstem/Desktop/tilemap-packages/tilemap-parser/webdocs` site is a good
technical reference for the app shell and build tooling (`Layout`, `Callout`,
`CodeBlock`, `Toc`, `PageMeta`, `SearchModal`, `FooterNav`, prerender) and for
its natural, zero-fluff developer writing voice.

**Do not clone `tilemap-parser/webdocs` 1:1.** Refactor both the **visual
design** and the **information architecture** for a general-purpose game kit:

- **Variation in design:** Give `pygkit` its own visual identity rather than
  reusing `tilemap-parser`'s exact purple-ink + pixel-border palette and
  all-monospace body text. Keep a crisp, high-contrast dark theme with strong
  visual hierarchy, readable body typography paired with clean monospace code
  blocks, distinct subsystem accent colors/badges, and clear visual contrast
  between lifecycle steps, recipe cards, and troubleshooting tables.
- **Refactored for a general toolkit:** `tilemap-parser` docs naturally follow a
  connected map -> physics -> runner/navigation pipeline where users combine
  parts with map/parser knowledge. `pygkit` users often grab one or two
  subsystems independently (for example lighting + outlines, or UI + audio) and
  only combine them at specific handoff points. Organize around standalone
  outcomes first, and call out composition points explicitly (for example
  `LightMap` + `SpriteOutline`, `Camera2D` + `Debug.set_camera`, `Flash` +
  `LightMap`).
- **Ease of use & content navigation:**
  - Keep the left sidebar grouped and scannable with clear active-route state
    and mobile drawer support.
  - Keep `Cmd/Ctrl+K` instant search indexing page titles, section headings,
    symbols, and "Nothing happened?" symptoms.
  - Include a sticky right-hand "On this page" `Toc` on long pages (like
    `/lighting`, `/effects`, `/ui`), plus compact **section-jump pills** near
    the top of subsystem pages (`Setup` / `Events` / `Update` / `Render` /
    `Recipes` / `Nothing happened?` / `Demo`).
  - Include `FooterNav` (Previous / Next) at the bottom of every page and
    clear breadcrumbs or group labels so users never feel lost.

If the owner explicitly prefers Markdown-only docs, keep the same content
structure, navigation links, and page contracts; only the delivery changes.

---

## 1. Repo state and version rules

- Current released version in `pyproject.toml`, `CHANGELOG.md`, `dist/`, and
  git tag `v2.3.0`: **`2.3.0`** (2026-12-04).
- `pygkit.effects` (`SpriteOutline`, `outline_surface`, `outline_points`),
  lighting occlusion/fog-of-war/wall-reveal, and `pygkit.debug` are all part of
  `2.3.0` per `CHANGELOG.md`. Document `2.3.0` as the current version unless
  the owner explicitly says PyPI still sits on an older release.
- Check `pyproject.toml`: if `authors = [{ name = "pygkit contributors" }]` is
  still present, do not copy that wording into docs—flag it to the owner
  separately.
- Do not add team, contributors, maintainers, or community language. This is a
  single-author project.
- Do not change the library version or source behavior without explicit owner
  approval.
- The README has a personal YouTube "lightning idea" note at the bottom. Do not
  put that on the docs home page; move it to a short credits/notes area or omit
  it.

---

## 2. Source of truth: read these first

Use this precedence:

1. `src/pygkit/...` for behavior.
2. `tests/...` for edge cases and exact contracts.
3. `examples/...` for real wiring and draw order.
4. `README.md` for existing wording, not for truth.
5. `CHANGELOG.md` for “what is new / unreleased”.

Read at least:

```text
src/pygkit/__init__.py
src/pygkit/protocols.py
src/pygkit/signals/core.py
src/pygkit/utils/interpolation.py
src/pygkit/utils/timer.py
src/pygkit/utils/text.py
src/pygkit/utils/diagnostics.py
src/pygkit/lighting/__init__.py
src/pygkit/lighting/blend.py
src/pygkit/lighting/lightmap.py
src/pygkit/lighting/lights.py
src/pygkit/lighting/group.py
src/pygkit/lighting/occlusion.py
src/pygkit/lighting/sprites.py
src/pygkit/effects/__init__.py
src/pygkit/effects/outline.py
src/pygkit/ui/__init__.py
src/pygkit/ui/base.py
src/pygkit/ui/button.py
src/pygkit/ui/progressbar.py
src/pygkit/ui/cooldown.py
src/pygkit/ui/container.py
src/pygkit/ui/menubar.py
src/pygkit/ui/panel.py
src/pygkit/ui/layout.py
src/pygkit/ui/anchors.py
src/pygkit/ui/theming.py
src/pygkit/ui/dialog.py
src/pygkit/animation/player.py
src/pygkit/animation/sheet.py
src/pygkit/audio/soundmanager.py
src/pygkit/inventory/data.py
src/pygkit/inventory/core.py
src/pygkit/inventory/ui.py
src/pygkit/parallax/__init__.py
src/pygkit/parallax/background.py
src/pygkit/parallax/camera.py
src/pygkit/transitions/__init__.py
src/pygkit/transitions/base.py
src/pygkit/transitions/fades.py
src/pygkit/transitions/wipes.py
src/pygkit/transitions/effects.py
src/pygkit/debug/__init__.py
src/pygkit/debug/config.py
src/pygkit/debug/core.py
src/pygkit/debug/overlay.py
src/pygkit/debug/sinks.py
src/pygkit/debug/types.py
examples/lighting_demo.py
examples/lighting_fog_demo.py
examples/lighting_walls_demo.py
examples/effects_outline_demo.py
examples/ui_demo.py
examples/menubar_demo.py
examples/dialog_demo.py
examples/style_demo.py
examples/animation_demo.py
examples/audio_demo.py
examples/inventory_demo.py
examples/transitions_demo.py
examples/debug_demo.py
examples/signals_demo.py
examples/timer_demo.py
examples/easing_demo.py
examples/parallax/grotto_runner.py
examples/parallax/side_runner.py
examples/parallax/factor_lab.py
tests/test_lighting.py
tests/test_effects.py
tests/test_button.py
tests/test_container.py
tests/test_dialog.py
tests/test_menubar.py
tests/test_panel.py
tests/test_cooldown.py
tests/test_layout.py
tests/test_anchors.py
tests/test_theming.py
tests/test_animation.py
tests/test_audio.py
tests/test_inventory.py
tests/test_parallax.py
tests/test_transitions.py
tests/test_debug.py
tests/test_signals.py
tests/test_timer.py
tests/test_interpolation.py
CHANGELOG.md
pyproject.toml
```

Also inspect `src/pygkit/__init__.py` to see which names are eagerly imported and
which are lazy. `import pygkit` loads core only; subsystem imports are the
expected pattern.

---

## 3. Non-negotiable truth rules

1. **Do not invent APIs or parameters.** If a name is not in source, it does not
   exist.
2. **Do not copy examples blindly.** Verify signatures and draw order against
   the current source.
3. **Every code block must be runnable or explicitly labeled as a fragment.**
4. **Every lifecycle page must state the order.** “Configure / handle events /
   update / render” is required whenever order matters.
5. **Do not hide critical behavior in collapsed sections.** Performance details
   can collapse; draw order and failure causes cannot.
6. **No marketing fluff or AI filler.** Write like a helpful game-dev peer:
   short, concrete, natural, symptom-oriented. Ban robotic filler words like
   "robust", "seamless", "leverage", "unlock", "empower", "delve",
   "comprehensive", "effortless", "out-of-the-box", "under the hood".
7. **No "simply", "just", "obviously", or "easy".** These make failures feel
   like user error.
8. **No team/contributor/maintainer language.**
9. **Do not claim "tested"** unless you ran the snippet or the test.
10. **Match `pyproject.toml` and `CHANGELOG.md` for release status.** Document
    features in `2.3.0` as `2.3.0`; only mark something unreleased if it is
    genuinely post-`2.3.0`.

---

## 4. Audience and docs model

Primary audience: a Pygame CE user who wants a result quickly, not a systems
programmer studying the implementation.

Use this page model for every subsystem:

```text
H1: outcome-oriented title
One-sentence promise.
[REQUIRES: pygkit[...] / since version]
[KIND: Guide / Recipe / Reference]
[Quick jump: Setup | Events | Update | Render | Recipes | Nothing happened? | Demo]

"What you get" — screenshot or GIF, or a precise description.
"Smallest working setup" — one runnable snippet.
"Configure" — constructor and parameter table.
"Events" — what the game loop should call and when.
"Update" — per-frame `dt` behavior.
"Render" — exact order, including lightmap/outline ordering.
"Recipes" — 2–6 named setups with visuals.
"Nothing happened?" — failure -> cause -> fix table.
"Performance / caching" — practical notes.
"API summary" — public names only, link to reference.
"Full demo" — path + run command + controls.
```

Adapt the layout and navigation for a general-purpose Pygame CE kit rather
than copying `tilemap-parser`'s exact visual skin or migration-heavy structure:
keep `pygkit` docs task- and subsystem-first, with short, scannable sections and
clear links where subsystems work together.

---

## 5. Site structure

Use these routes unless the owner says otherwise:

```text
/                 Home: "What do you want to build?"
/install          Install + extras + lazy imports
/quick-start      One real runnable loop
/lighting         Flagship: LightMap + lights + fog + recipes
/effects          Sprite outlines and outer glow
/ui               Widgets, styles, layout, events
/animation        Multi-sheet AnimationPlayer
/audio            SoundManager, buses, fades
/inventory        Config + item data + widget
/parallax         Layers + Camera2D
/transitions      Fade/Flash/Wipe/Shake
/core             Signals, Timer, easing/interpolation, text helpers, protocols
/debug            Debug overlay and logging
/examples         Demo gallery with run commands and controls
/api              Concise public API index, grouped by subsystem
```

Navigation groups:

```text
START       Home, Install, Quick Start
VISUAL      Lighting, Effects, UI, Animation, Parallax, Transitions
SYSTEMS     Audio, Inventory, Core (Signals & Utils), Debug
REFERENCE   Examples, API
```

On `/install`, note accurately from `pyproject.toml`: every subsystem currently
runs on `pygame-ce` + stdlib (`pip install pygkit` works for everything today),
and the per-subsystem extras (`ui`, `audio`, `animation`, `lighting`,
`transitions`, `inventory`, `parallax`, `debug`, `effects`, `all`) exist as
future-proofing slots for optional speedups.

Home page should be a crisp, clickable **outcome-first grid** (plus quick links
for `Install` and `Quick Start`) so a new user picks what they want to build in
one click:

- “Light a dark room” -> `/lighting`
- “Add a fog of war” -> `/lighting#fog-of-war`
- “Glow or outline a sprite” -> `/effects`
- “Build a HUD & menus” -> `/ui`
- “Animate a character” -> `/animation`
- “Play sound effects” -> `/audio`
- “Make an inventory” -> `/inventory`
- “Scroll a parallax background” -> `/parallax`
- “Fade or shake the screen” -> `/transitions`
- “Wire events, timers & easing” -> `/core`
- “Inspect hitboxes & logs” -> `/debug`

Each card links straight to the page/anchor, shows the relevant extra or `core`
tag, and states a one-line outcome.

---

## 6. Required truth for the lighting page

Lighting is the flagship. The current README is a good raw draft, but it is one
long reference. Rewrite it as a lifecycle guide plus recipes.

### 6.1 Minimal pipeline

```python
from pygkit.lighting import LightMap, PointLight, tile_rects

lightmap = LightMap((800, 600), scale=0.5, explored_dim=0.35)
lightmap.set_ambient((20, 25, 40), 0.15)
lightmap.set_occluders(tile_rects(32, solid_cells))

torch = PointLight(radius=160, color=(255, 190, 120), intensity=1.1)
torch.set_flicker(frequency=8.0, amplitude=0.15, jitter=0.05)
torch.set_wobble(amplitude=2.5, frequency=1.1)

# Per frame
lightmap.clear()
torch.advance(dt)
torch.render(lightmap, torch_x, torch_y)
lightmap.reveal(player.x, player.y, 96)
lightmap.apply(scene)
```

State the exact order:

1. Draw the scene.
2. `lightmap.clear()`.
3. Advance lights (`advance(dt)`), then render lights.
4. `reveal(...)` if fog memory is enabled.
5. `lightmap.apply(scene)`.
6. Draw emissive outlines/sprites after `apply`, if desired.
7. Draw UI last.

### 6.2 Config surfaces

Document these public entry points:

- `LightMap(size, scale=0.5, pixelated=False, explored_dim=None, explored_tint=None, wall_reveal=True)`
- `set_ambient(color=(0,0,0), intensity=0.0)`
- `set_explored(dim, tint=None)` / `reset_explored()` / `clear_clearance()`
- `set_occluders(rects)` / `add_occluder(rect)` / `remove_occluder(rect)` / `clear_occluders()`
- `clear()` / `remember()` / `reveal(...)` / `apply(surface, blend=SCENE_MULT, remember=True)`
- `PointLight(radius=100, color=(255,255,255), intensity=1.0, falloff="exp", exponent=4.0, cast_shadows=True)`
- `Spotlight(radius=200, color=(255,255,255), intensity=1.0, cone=math.pi/4, softness=0.15, falloff="exp", exponent=4.0, rotation_step=4.0, max_rotations=12, cast_shadows=True)`
- `DynamicLight(radius=120, color=(255,170,90), intensity=1.0, exponent=4.0, stretch=1.8, core_shift=0.35, seed=0, direction=(0.0, 0.0), cast_shadows=True)`
- `LightGroup` with `add`, `add_provider`, `set_position`, `set_provider`, `remove`, `clear`, `update(dt)`, `render(lightmap)`
- `tile_rects(tile_size, cells, origin=(0,0), merge=True)`
- Blend constants: `RGB_ADD`, `RGB_SUB`, `RGB_MULT`, `RGB_MIN`, `RGB_MAX`, `LIGHT_ADD`, `LIGHT_REMEMBER`, `FOG_DIM`, `SCENE_MULT`

Do not expose private attributes or internal cache names.

### 6.3 Combination matrix

This is mandatory. Show what configurations produce:

| Ambient | `explored_dim` | Result |
|---|---|---|
| `0` | `None` | Pitch black; no fog memory |
| low blue | `None` | Moonlit scene; no fog |
| `0` | `0.35` | Black unexplored; dim remembered light |
| low blue | `0.35` | Moonlit fog-of-war |
| high ambient | any | Fog memory becomes hard to see |
| any | `None` + `reveal()` | `reveal()` does nothing |
| any | `0.35` + `reveal()` | Persistent clearance trail |
| `wall_reveal=True` | any | Lit wall faces; space behind remains dark |

Also table the knobs:

| Want | Change |
|---|---|
| Darker world | Darker/stronger ambient |
| Softer light | `falloff="exp"`/`"smooth"`, lower exponent |
| Tighter hot core | higher `exponent` |
| Hard-edged glow | `falloff="sharp"` |
| Moonlight without shadows | `cast_shadows=False` |
| Disable all shadows | `lightmap.shadows = False` |
| Thick wall front row only | `tile_rects(..., merge=False)` |
| Chunky pixel lights | `pixelated=True` |
| Faster lighting | `scale=0.25–0.5` |
| Persistent memory | `explored_dim=...` + `reveal()` |
| New level | `reset_explored()` |

### 6.4 Recipe gallery

Write these as named recipes with a screenshot/GIF, a short code block, and a
tuning table:

**Torch**

```python
torch = PointLight(radius=160, color=(255, 190, 120), intensity=1.1)
torch.set_flicker(frequency=8.0, amplitude=0.15, jitter=0.05, seed=1.0)
torch.set_wobble(amplitude=2.5, frequency=1.1, seed=0.4)
```

**Campfire / windy flame**

```python
fire = DynamicLight(radius=160, color=(255, 170, 90), intensity=1.15, seed=3)
fire.set_direction(270, 0.6)  # compass degrees: 270 = up
fire.set_flicker(frequency=7.0, amplitude=0.25, jitter=0.09)
fire.set_wobble(amplitude=3.0, frequency=0.9)
# Optional: fire.set_regen_interval(3)
```

**Moonlight / ambient**

```python
moon = PointLight(
    radius=250,
    color=(200, 215, 255),
    intensity=0.55,
    cast_shadows=False,
)
```

**Flashlight / cone**

```python
spot = Spotlight(
    radius=300,
    cone=0.6,       # half-angle, radians
    softness=0.18,
    color=(255, 240, 200),
    intensity=1.0,
)
spot.set_direction(math.atan2(target_y - player.y, target_x - player.x))
```

**Fog of war**

```python
lightmap = LightMap(size, scale=0.5, explored_dim=0.35)
lightmap.set_ambient((20, 24, 44), 0.12)
# Per frame:
lightmap.reveal(player.x, player.y, 110)
```

**Lightning flash**

There is no dedicated lightning class. Use the `Flash` transition for a
full-screen strike and/or a short-lived `PointLight` pulse:

```python
from pygkit.transitions import Flash

flash = Flash((235, 245, 255))
flash.start(0.18)
# Per frame:
flash.update(dt)
flash.render(screen, scene)
```

**Negative light / shadow**

```python
shadow.render(lightmap, x, y, blend=RGB_SUB)
```

**Grouped lights**

```python
group = LightGroup()
group.add(torch, 120, 300)
group.add(player_light, lambda: (player.x, player.y))
group.update(dt)
group.render(lightmap)
```

### 6.5 “Nothing happened?” lighting table

Mandatory, near the top or end of the lighting page:

| Symptom | Likely cause |
|---|---|
| Screen is black | `apply` before scene draw; no lights; ambient too low; wrong surface |
| Lights do nothing | Rendered after `apply`; wrong scene coordinates; light outside visible bounds |
| Fog never appears | `explored_dim=None` |
| `reveal()` does nothing | Fog memory disabled; `explored_dim=None` |
| Fog never clears | `reset_explored()` not called on new level |
| Shadows missing | No occluders; `cast_shadows=False`; `lightmap.shadows=False`; occluders in wrong space |
| Wall faces stay dark | `wall_reveal=False`; merged occluders; light does not touch wall |
| Spotlight points wrong | Passed degrees instead of radians; assumed `cone` is a full angle |
| Glow is blocky | `pixelated=True` or low `scale` |
| Ambient washes out fog | Ambient too high |
| Light is too dim | `intensity`, `radius`, `falloff`, or ambient |
| Everything is too dark | `apply` used twice, or scene alpha/multiply issue |

### 6.6 Important API inconsistency to document

- `Spotlight.set_direction(angle)` takes **radians**.
- `DynamicLight.set_direction(direction, strength)` takes **compass degrees**
  (`0` right, `90` down, `180` left, `270` up).
- `Spotlight.cone` is a **half-angle** in radians.

Call this out in a warning callout. Do not hide it. If the owner later unifies
the API, update the callout.

---

## 7. Required truth for effects / outlines

`pygkit.effects` shipped in `2.3.0`. Mark the page:

```text
STATUS: Available since 2.3.0 (pygkit[effects])
```

### 7.1 Minimal usage

```python
from pygkit.effects import SpriteOutline

outline = SpriteOutline(
    (120, 220, 255),
    thickness=2,
    glow=4,
    glow_color=(50, 150, 255),
)

# Lit: lighting dims the outline.
outline.draw(scene, player_sprite, player.x, player.y)
lightmap.apply(scene)

# Emissive: outline stays readable in darkness.
lightmap.apply(scene)
outline.draw(scene, player_sprite, player.x, player.y)
```

### 7.2 API facts

- `SpriteOutline(color=(255,255,255), thickness=1, *, glow=0, glow_color=None, alpha=None, max_cache=16)`
- `draw(target, sprite, x, y, *, center=True, key=None, blend=0, glow_blend=pygame.BLEND_RGBA_ADD, alpha=None) -> pygame.Rect`
- `surface(sprite, *, key=None) -> Surface`
- `glow_surface(sprite, *, key=None) -> Surface | None`
- `clear_cache()`
- `outline_surface(surface, color=(255,255,255), thickness=1, *, glow=0, glow_color=None, alpha=None) -> Surface`
- `outline_points(surface_or_mask, every=1) -> list[tuple[int, int]]`

Explain:

- Outlines are generated from the alpha mask, so holes and disconnected parts
  are included.
- `outline_points()` wraps `Mask.outline()` and returns one contour only; it is
  not the full silhouette. Use it only when you need a point list.
- `draw()` defaults to **center coordinates** (`center=True`). If x/y are
  top-left coordinates, pass `center=False`.
- The cached surface is padded by `thickness + glow + 2` pixels.
- `glow=0` disables the glow layer.
- `glow_color=None` reuses the rim color.
- `alpha` can be set at construction or per draw.
- Cache key is based on sprite identity, optional `key`, and size.
- If one surface is reused for different animation frames, pass a stable `key`.
- If a sprite is mutated in place, call `clear_cache()` or use a new surface.
- `max_cache` limits cached sprites; default 16.

### 7.3 “Nothing happened?” outline table

| Symptom | Likely cause |
|---|---|
| Outline is offset | x/y are center coordinates by default; use `center=False` for top-left |
| Outline is stale after frame change | Same surface mutated in place; pass `key=` or `clear_cache()` |
| Outline not visible in dark | Lit order used; draw after `apply` for emissive |
| Outline too bright | Lower alpha, glow, or choose darker color |
| Glow clipped | Draw near screen edge; padded outline is clipped |
| Glow missing | `glow=0`, glow color too close to rim, alpha too low |
| `outline_points()` misses holes | It is a single-contour wrapper, not full silhouette |
| Cache keeps growing | Reduce `max_cache`; use `key` correctly |
| Outline behind sprite | Draw order; outline must be drawn after or before the sprite intentionally |

### 7.4 Draw-order diagram

Include a small pipeline diagram:

```text
scene draw
  -> lit outlines (optional)
  -> lightmap.clear / lights / reveal / apply
  -> emissive outlines (optional)
  -> UI
```

---

## 8. Other subsystem pages: required coverage

Keep these pages short. One screen of setup, one recipe, one failure table.

### UI

Cover:

- `ProgressBarUI`, `CooldownOverlay`, `Button`, `Panel`, `Container`, `Menubar`,
  `AnchorLayout`, `HBox`, `VBox`, `GridBox`, `DialogBox`.
- `UIOptions` (geometry-only since 2.2.0) and `UIStyle` / `Skin` styling basics
  (note `ButtonStyle` was removed in 2.2.0).
- Event flow: `handle_events`, `update(dt)`, `render(screen)`.
- One full HUD recipe and one button/menubar style recipe.
- “Nothing happened?”: widget not added to container, wrong event routing,
  style key misspelled, zero width/height, disabled state.

### Animation

Cover:

- `AnimationPlayer(fps=..., loop=..., on_finish=...)`.
- `AnimationSheet` from spritesheet or directory; mixed cell sizes.
- `play(name, sheet, fps=..., loop=..., restart=...)`.
- `update(dt)` seconds, `image`, `frame_index`, `finished`, `pause/resume`.
- One “idle/run/attack” state recipe.
- Failure table: sheet missing, wrong rows/cols, `play` not called, `dt` in ms,
  state not restarted.

### Audio

Docs only. Do not add an audio demo to the gallery; the API is short and a
live demo adds nothing. Cover:

- `SoundManager.add_sound(path, key, kind, volume)`.
- `play(key, kind, loops, volume, fade_ms)`.
- `set_volume`, `fadeout`, `stop`, `stop_all`.
- `main` vs `sfx` buses.
- Failure table: mixer not initialized, missing key, wrong kind, channel pool
  exhausted.

### Inventory

Cover:

- `InventoryConfig` dict: rows, cols, slot size, stacking, weight, colors.
- `ItemData` required `id`/`name`, optional icon shape/color, stack size,
  rarity, tags.
- `Inventory.add_item`, `remove_item`, `InventoryWidget`, events.
- One full example with a potion and a sword.
- Failure table: missing id, item too large, stack size, weight limit,
  widget not receiving events.

### Parallax

Cover:

- `ParallaxBackground`, `ParallaxLayer`, `Camera2D`.
- Layer factor meaning and one visual example.
- Update/render order.
- Failure table: layer factor zero, wrong surface size, camera not updated,
  scroll speed mismatch.

### Transitions

Cover:

- `TransitionRunner`, `FadeToBlack`, `FadeFromBlack`, `Crossfade`, `Flash`,
  `IrisIn`, `IrisOut`, `Slide`, `PixelDissolve`, `Shake`.
- `start_out`, `start_in`, `update`, `render`, `done`.
- One full scene-change recipe.
- Failure table: transition never updated, wrong source/target surfaces,
  rendering before update, duplicate start calls.

### Core (Signals, Timers, Easing, Text)

Cover the eagerly loaded `pygkit` core utilities (`import pygkit`):

- `Signal`, `SignalBus`, `signal` descriptor (`connect`, `emit`, `emit_strict`).
- `Timer(duration, ...)` (`update(dt)` seconds, `reached`, `ratio`, `reset`,
  `pause`/`resume`).
- `SimpleInterpolation`, `lerp`, `smoothstep`, `ease_in`, `ease_out`,
  `ease_in_out`.
- Text helpers: `load_font`, `outline`, `shadow`, `wrap`, `render_multiline`,
  `fit`.
- `protocols`: `Renderable`, `UIElement`, `Drawable`, `Updateable`,
  `Clickable`, `Widget`.
- One small recipe (e.g. signal-driven timer or eased UI/camera motion) and a
  short failure table (`dt` in ms instead of seconds, `update(dt)` not called,
  signal signature mismatch with `emit_strict`).

### Debug

The README already covers this well. Reuse it, but structure it as:

- Setup
- Watches
- Shapes/rects
- Logging/events
- F3/F4/F5 controls
- Final `debug.render(screen)` before `display.flip()`
- Failure table: HUD not visible, overlay scaled with scene, `handle_event`
  missing, render before UI.

---

## 9. Examples gallery

Goal: show the visual subsystems actually running, with lighting first. The
gallery is a visual aid, not a second API reference.

### 9.1 Delivery policy

- **Static captures are the baseline.** Every gallery entry must have a real
  captured image, even if a live version also exists.
- **Live in-browser demos are optional and use Pyodide.** Pyodide runs the real
  `pygame-ce` and the real `pygkit` code, so it cannot drift from the library.
- **Do not use pygbag.** It was evaluated and rejected.
- **Do not reimplement demos in JavaScript/canvas.** A hand-written canvas
  mirror will not match the library's blend modes, falloff math, occlusion, or
  mask outlines, and the docs will silently become wrong.
- If a demo cannot run live, ship the static capture and the run command. Do
  not fake interactivity.

### 9.2 Priority

1. **Lighting** — `lighting_demo`, `lighting_fog_demo`, `lighting_walls_demo`.
   This is the primary gallery content.
2. **Effects** — `effects_outline_demo` (outlines/glow, lit vs emissive).
3. **Other visual demos as feasible** — `ui_demo`, `animation_demo`,
   `inventory_demo`, `transitions_demo`, `parallax` examples.
4. **Audio is docs-only.** No gallery entry; the API is straightforward and a
   demo adds no value.

### 9.3 Capturing stills

Only four demos can save a frame today: `effects_outline_demo.py`,
`lighting_fog_demo.py`, `lighting_walls_demo.py` (`--save`), and `style_demo.py`
(`--shot`). `lighting_demo.py`, `animation_demo.py`, and `menubar_demo.py`
already accept `--frames`. Add a small `--save PATH` flag (plus `--frames` where
missing) to the demos that need a gallery image, under the dummy video driver:

```python
if args.save:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    ...
    pygame.image.save(screen, args.save)
```

Then capture real frames:

```bash
SDL_VIDEODRIVER=dummy python examples/lighting_demo.py --frames 240 --save webdocs/public/images/lighting.png
SDL_VIDEODRIVER=dummy python examples/lighting_fog_demo.py --frames 240 --save webdocs/public/images/fog.png
SDL_VIDEODRIVER=dummy python examples/effects_outline_demo.py --frames 240 --save webdocs/public/images/outlines.png
```

Commit the images under `webdocs/public/images/`. Do not fake screenshots. If a
demo cannot be run, say so and omit the image.

### 9.4 Live demos via Pyodide (optional)

Only attempt this for the lighting demos and, if cheap, the effects demo.

Constraints to state in the page and to honor in code:

- Run the **real** demo code. Do not rewrite the library in JavaScript.
- The loop must yield each frame: `await asyncio.sleep(0)` inside an async
  `main()`.
- Set the canvas before importing pygame: `pyodide.canvas.setCanvas2D(canvas)`
  and provide `<canvas id="canvas">`.
- Assets (for example `walls.png` used by `effects_outline_demo`) must be loaded
  through Pyodide's virtual file system, not `Path(...)`.
- Audio needs a user gesture; this is another reason to skip audio demos.
- Pin a Pyodide version whose package set includes `pygame-ce`; it was removed
  in 0.28.0 and restored later. State the pinned version on the page.
- Pyodide support is experimental. If a demo cannot run, keep the static
  capture instead of shipping a broken live frame.

### 9.5 Gallery table

Create an `examples/README.md` and an `/examples` page with a table. Add a
"Live" column that says `static`, `Pyodide`, or `docs only`:

| Demo | Shows | Extra | Live |
|---|---|---|---|
| `lighting_demo.py` | torch, campfire, spotlight, fog, walls | lighting | Pyodide (preferred) |
| `lighting_fog_demo.py` | fog of war, clearance | lighting | Pyodide |
| `lighting_walls_demo.py` | wall reveal comparison | lighting | Pyodide |
| `effects_outline_demo.py` | outlines/glow, lit vs emissive | effects | Pyodide (if cheap) |
| `ui_demo.py` | HUD, bars, cooldowns | ui | static |
| `animation_demo.py` | mixed sheets | animation | static |
| `inventory_demo.py` | inventory widget | inventory | static |
| `parallax/grotto_runner.py` | parallax layers + `Camera2D` | parallax | static |
| `parallax/factor_lab.py` | layer factors and anchors | parallax | static |
| `transitions_demo.py` | fades/wipes | transitions | static |
| `demo.py` | all-in-one showcase | all | static |
| `audio_demo.py` | SoundManager | audio | docs only |

Every row still lists its run command and controls. The live column is a bonus,
not a requirement.

---

## 10. Visual and writing rules

- One idea per paragraph.
- One runnable snippet per concept.
- Tables for parameter mappings and failure causes.
- Callouts only for warnings, gotchas, and “do this before that”.
- Code comments in plain, formal language. No jokes, no slang.
- Prefer `dt` seconds in pygkit examples; explicitly say animation update is
  seconds (unlike some other libraries that use milliseconds).
- Use “you”, not “we”.
- Do not write “simply”, “just”, “obviously”, “easy”, “magic”.
- Use consistent headings: “What you get”, “Configure”, “Events”, “Update”,
  “Render”, “Recipes”, “Nothing happened?”, “Performance”, “Full demo”.
- Make headings searchable; avoid generic repeated labels like “Usage” alone.
- Every page links to its full demo and its install extra (or `core`).
- Every page states the minimum version (e.g. `2.3.0`) or release status.
- Keep prose natural and direct like `tilemap-parser`: no AI buzzwords or padded
  intros.

---

## 11. Verification

Before declaring done:

- [ ] Every snippet uses real names/signatures from current source.
- [ ] Every page has configure/events/update/render sections where relevant.
- [ ] Lighting, effects, and core/subsystem pages have “Nothing happened?” tables.
- [ ] Version labels match `pyproject.toml` / `CHANGELOG.md` (`2.3.0`).
- [ ] No team/contributor/maintainer wording.
- [ ] No AI filler words or padded intros; prose reads naturally.
- [ ] Design is distinct from `tilemap-parser/webdocs` while keeping clean
      navigation (`Toc`, section-jump pills, `SearchModal`, `FooterNav`).
- [ ] No fake screenshots; every gallery image came from a real demo run.
- [ ] No pygbag usage; any live demo runs the real code through Pyodide.
- [ ] No JavaScript/canvas reimplementation of a pygame demo.
- [ ] Audio is docs-only and has no gallery entry.
- [ ] Any live demo is marked experimental and names its pinned Pyodide version.
- [ ] `webdocs` builds (`npm run build` or the chosen stack’s build).
- [ ] Prerender/search index includes all routes (`/core` included).
- [ ] Internal links resolve; no `/api#missing` anchors.
- [ ] All demo run commands are correct.
- [ ] `python examples/<demo>.py --frames 120` works for the demos that support
      it.
- [ ] `pytest` passes or at least the relevant subsystem tests do.
- [ ] The home page lets a new user choose a subsystem or outcome in one click.

---

## 12. Execution order

### Batch 1 — skeleton and truth

1. Create the site skeleton and shared components (`Layout`, `Toc`,
   `SearchModal`, `FooterNav`, `Callout`, `CodeBlock`, `PageMeta`, section-jump
   pills) with a distinct `pygkit` visual theme.
2. Add Home (outcome-first cards), Install (noting `2.3.0` + empty extra slots),
   and Quick Start.
3. Write the Lighting page from section 6.
4. Write the Effects page from section 7.

### Batch 2 — systems

5. UI page (including `Menubar`, `UIStyle`/`Skin`, `UIOptions`).
6. Animation page.
7. Audio page.
8. Inventory page.
9. Parallax page.
10. Transitions page.
11. Core page (`/core`: signals, `Timer`, easing, text helpers, protocols).
12. Debug page.

### Batch 3 — polish

13. Examples gallery: capture real stills first, then add Pyodide live frames
    for the lighting demos if feasible. Audio stays docs-only.
14. API index.
15. Search/prerender.
16. Link check and snippet verification.

---

## 13. Final note

The user’s concern is not “write more prose”. It is:

> A wrong combination of config, missing event, wrong update, or wrong render
> order produces no visible effect and is hard to debug.

Therefore every visual subsystem page must make the lifecycle explicit and must
include a symptom table. When in doubt, prefer a recipe, a parameter table, and a
failure cause over an explanation of internals.

If something cannot be verified from source, label it unverified and leave it
out. Do not guess.
