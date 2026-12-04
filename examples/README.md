# pygkit Examples

Runnable demos for each `pygkit` subsystem. Run from the repository root:

```bash
python examples/lighting_demo.py
```

## Gallery & Demo Index

| Demo | Shows | Extra | Capture / Mode | Run Command |
|---|---|---|---|---|
| `lighting_demo.py` | torch, campfire, spotlight, fog, walls | `lighting` | static | `python examples/lighting_demo.py` |
| `lighting_fog_demo.py` | fog of war, clearance | `lighting` | static | `python examples/lighting_fog_demo.py` |
| `lighting_walls_demo.py` | wall reveal comparison | `lighting` | static | `python examples/lighting_walls_demo.py` |
| `effects_outline_demo.py` | outlines/glow, lit vs emissive | `effects` | static | `python examples/effects_outline_demo.py` |
| `ui_demo.py` | HUD, bars, cooldowns | `ui` | static | `python examples/ui_demo.py` |
| `menubar_demo.py` | menubar + nested layout dispatch | `ui` | — | `python examples/menubar_demo.py` |
| `style_demo.py` | `UIStyle` dict styling | `ui` | — | `python examples/style_demo.py` |
| `dialog_demo.py` | typewriter `DialogBox` | `ui` | — | `python examples/dialog_demo.py` |
| `animation_demo.py` | mixed-size spritesheets | `animation` | static | `python examples/animation_demo.py` |
| `inventory_demo.py` | inventory widget + chest | `inventory` | static | `python examples/inventory_demo.py` |
| `parallax/grotto_runner.py` | parallax layers + `Camera2D` | `parallax` | static | `python examples/parallax/grotto_runner.py` |
| `parallax/factor_lab.py` | zero, overdrive, reverse factors | `parallax` | static | `python examples/parallax/factor_lab.py` |
| `transitions_demo.py` | fades, iris, slide, dissolve, shake | `transitions` | static | `python examples/transitions_demo.py` |
| `debug_demo.py` | `Debug` HUD, watches, world shapes | `debug` | — | `python examples/debug_demo.py` |
| `signals_demo.py` | `Signal` & `SignalBus` | `core` | — | `python examples/signals_demo.py` |
| `timer_demo.py` | `Timer` loop & pause | `core` | — | `python examples/timer_demo.py` |
| `easing_demo.py` | easing curves & `SimpleInterpolation` | `core` | — | `python examples/easing_demo.py` |
| `demo.py` | all-in-one showcase | `all` | static | `python examples/demo.py` |
| `audio_demo.py` | `SoundManager` buses & fades | `audio` | docs only | `python examples/audio_demo.py` |

## Headless Smoke & Frame Capture

Demos that accept `--frames` and `--save` can run without a display:

```bash
SDL_VIDEODRIVER=dummy python examples/lighting_demo.py --frames 240 --save webdocs/public/images/lighting.png
SDL_VIDEODRIVER=dummy python examples/lighting_fog_demo.py --frames 240 --save webdocs/public/images/lighting-fog.png
SDL_VIDEODRIVER=dummy python examples/lighting_walls_demo.py --frames 240 --save webdocs/public/images/lighting-walls.png
SDL_VIDEODRIVER=dummy python examples/effects_outline_demo.py --frames 240 --save webdocs/public/images/effects-outlines.png
```
