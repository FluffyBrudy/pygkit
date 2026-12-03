"""
Light objects - game-agnostic, position is set by the caller each frame.

Nothing here knows about colliders, cameras or the game world. A light
renders itself onto a LightMap in a single small blit::

    torch = PointLight(radius=140, color=(255, 190, 120))
    torch.set_flicker(frequency=8.0, amplitude=0.2)
    torch.set_wobble(amplitude=2.0)
    torch.advance(dt)
    torch.render(lightmap, player.x, player.y)

``advance(dt)`` also drives property tweens created with ``fade_to``,
``radius_to``, and ``color_to``. Intensity updates every frame; radius and
color are applied at up to 10 Hz because they rebuild the cached sprite.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import pygame
from pygame import Surface

from ..utils.interpolation import ease_in_out
from .blend import LIGHT_ADD
from .lightmap import LightMap
from .sprites import dynamic_glow_sprite, glow_sprite, spotlight_sprite

__all__ = ["PointLight", "Spotlight", "DynamicLight"]

_TRANSITION_HZ = 10.0
_TRANSITION_STEP = 1.0 / _TRANSITION_HZ
_MAX_ROTATION_BYTES = 8_000_000


class _Tween:
    """Interpolate a float or RGB tuple over a duration."""

    __slots__ = ("start", "end", "elapsed", "duration", "easing")

    def __init__(
        self,
        start: float | tuple[int, int, int],
        end: float | tuple[int, int, int],
        duration: float,
        easing: Callable[[float], float],
    ) -> None:
        if not math.isfinite(duration) or duration < 0:
            raise ValueError(f"duration must be finite and >= 0, got {duration!r}")
        if not callable(easing):
            raise TypeError("easing must be callable")
        self.start = start
        self.end = end
        self.elapsed = 0.0
        self.duration = float(duration)
        self.easing = easing

    @property
    def done(self) -> bool:
        return self.elapsed >= self.duration

    def update(self, dt: float) -> None:
        self.elapsed = min(self.duration, self.elapsed + max(0.0, dt))

    def value(self) -> float | tuple[float, float, float]:
        if self.duration <= 0:
            return self.end
        t = self.easing(min(1.0, self.elapsed / self.duration))
        if isinstance(self.start, tuple):
            return tuple(
                a + (b - a) * t for a, b in zip(self.start, self.end)
            )
        return self.start + (self.end - self.start) * t


class _AnimatedLight:
    """Shared flicker time, property tweens, and positional wobble."""

    __slots__ = (
        "_time",
        "_tweens",
        "_transition_clock",
        "_wobble_amp",
        "_wobble_freq",
        "_wobble_seed",
    )

    def _init_animation(self) -> None:
        self._time = 0.0
        self._tweens: dict[str, _Tween] = {}
        self._transition_clock = _TRANSITION_STEP
        self._wobble_amp = 0.0
        self._wobble_freq = 0.0
        self._wobble_seed = 0.0

    def fade_to(
        self,
        intensity: float,
        duration: float = 0.5,
        easing: Callable[[float], float] = ease_in_out,
    ) -> None:
        """Tween ``intensity`` over ``duration`` seconds."""
        self._transition_clock = _TRANSITION_STEP
        if duration <= 0:
            self.intensity = float(intensity)
            self._tweens.pop("intensity", None)
            return
        self._tweens["intensity"] = _Tween(
            float(self.intensity), float(intensity), duration, easing
        )

    def radius_to(
        self,
        radius: int,
        duration: float = 0.5,
        easing: Callable[[float], float] = ease_in_out,
    ) -> None:
        """Tween ``radius`` over ``duration`` seconds."""
        if not isinstance(radius, int) or isinstance(radius, bool) or radius < 1:
            raise ValueError(f"radius must be an int >= 1, got {radius!r}")
        self._transition_clock = _TRANSITION_STEP
        if duration <= 0:
            self.radius = radius
            self._tweens.pop("radius", None)
            return
        self._tweens["radius"] = _Tween(
            float(self.radius), float(radius), duration, easing
        )

    def color_to(
        self,
        color: tuple[int, int, int],
        duration: float = 0.5,
        easing: Callable[[float], float] = ease_in_out,
    ) -> None:
        """Tween ``color`` over ``duration`` seconds."""
        if len(color) != 3:
            raise ValueError(f"color must have 3 channels, got {color!r}")
        target = tuple(max(0, min(255, int(c))) for c in color)
        self._transition_clock = _TRANSITION_STEP
        if duration <= 0:
            self.color = target
            self._tweens.pop("color", None)
            return
        self._tweens["color"] = _Tween(
            tuple(self.color), target, duration, easing
        )

    def set_wobble(
        self,
        amplitude: float = 2.0,
        frequency: float = 1.5,
        seed: float = 0.0,
    ) -> None:
        """Enable deterministic positional sway (``amplitude <= 0`` off)."""
        self._wobble_amp = max(0.0, float(amplitude))
        self._wobble_freq = max(0.0, float(frequency))
        self._wobble_seed = float(seed)

    def wobble_offset(self) -> tuple[float, float]:
        """Current positional wobble offset in scene pixels."""
        if self._wobble_amp <= 0 or self._wobble_freq <= 0:
            return 0.0, 0.0
        t = self._time
        f = self._wobble_freq
        s = self._wobble_seed
        ox = self._wobble_amp * (
            0.6 * math.sin(2 * math.pi * f * t + s)
            + 0.4 * math.sin(2 * math.pi * f * 1.7 * t + 1.3 + s)
        )
        oy = self._wobble_amp * (
            0.6 * math.sin(2 * math.pi * f * 0.8 * t + 2.1 + s)
            + 0.4 * math.sin(2 * math.pi * f * 1.3 * t + 0.7 + s)
        )
        return ox, oy

    def _advance_tweens(self, dt: float) -> None:
        if not self._tweens:
            return
        self._transition_clock += dt
        due = self._transition_clock >= _TRANSITION_STEP
        if due:
            self._transition_clock = 0.0
        for name in list(self._tweens):
            tween = self._tweens[name]
            tween.update(dt)
            if name == "intensity" or due or tween.done:
                value = tween.value()
                if name == "intensity":
                    self.intensity = float(value)
                elif name == "radius":
                    self.radius = max(1, round(float(value)))
                elif name == "color":
                    self.color = tuple(
                        max(0, min(255, int(channel))) for channel in value
                    )
            if tween.done:
                del self._tweens[name]

    def advance(self, dt: float) -> None:
        """Advance flicker, wobble, and property tweens by ``dt`` seconds."""
        if dt < 0 or not math.isfinite(dt):
            return
        self._time = (self._time + dt) % 3600.0
        self._advance_tweens(dt)


def _dimmed_into(
    sprite: Surface,
    factor: int,
    scratch: Surface | None,
) -> tuple[Surface, Surface | None]:
    """
    Return ``sprite`` scaled by ``factor`` / 255 and a reusable scratch
    surface. ``factor == 255`` returns the sprite unchanged.

    Special-flag blits (RGBA_ADD etc.) ignore per-surface alpha, so
    brightness/intensity has to be baked into the pixel colors instead.
    Never mutates the input - callers may pass cached/shared sprites.
    """
    if factor >= 255:
        return sprite, scratch
    size = sprite.get_size()
    if scratch is None or scratch.get_size() != size:
        scratch = pygame.Surface(size, pygame.SRCALPHA)
    scratch.fill((0, 0, 0, 0))
    scratch.blit(sprite, (0, 0))
    scratch.fill((factor, factor, factor), special_flags=pygame.BLEND_RGB_MULT)
    return scratch, scratch


def flicker_value(
    frequency: float,
    amplitude: float,
    jitter: float,
    t: float,
    seed: float = 0.0,
) -> float:
    """
    Flame-like modulation in [0, 1]: two detuned sines plus deterministic
    high-frequency jitter. ``frequency <= 0`` (or ``amplitude <= 0``)
    returns 1.0. The same inputs always produce the same value, so a
    light's render and its visual flame stay in sync.
    """
    if frequency <= 0 or amplitude <= 0:
        return 1.0
    f = frequency
    v = (
        1.0
        - amplitude
        + amplitude * 0.6 * math.sin(2 * math.pi * f * t)
        + amplitude * 0.4 * math.sin(2 * math.pi * f * 2.4 * t + 1.3)
    )
    if jitter > 0:
        v += jitter * (
            0.6 * math.sin(2 * math.pi * f * 7.1 * t + 1.7 + seed)
            + 0.4 * math.sin(2 * math.pi * f * 11.3 * t + 0.4 + seed * 1.7)
        )
    return max(0.0, min(1.0, v))


class PointLight(_AnimatedLight):
    """
    Radial light with a cached glow sprite and optional organic flicker.

    The sprite is generated once and cached; per frame the cost is one
    small blit. Changing ``radius``, ``color``, ``falloff`` or
    ``exponent`` drops the cache so the next render rebuilds it.
    """

    __slots__ = (
        "_radius",
        "_color",
        "intensity",
        "_falloff",
        "_exponent",
        "_freq",
        "_amp",
        "_jitter",
        "_sprite",
        "_sprite_scale",
        "_scratch",
        "_flicker_seed",
        "cast_shadows",
    )

    def __init__(
        self,
        radius: int = 100,
        color: tuple[int, int, int] = (255, 255, 255),
        intensity: float = 1.0,
        falloff: str = "exp",
        exponent: float = 4.0,
        cast_shadows: bool = True,
    ) -> None:
        self.radius = radius
        self.color = color
        self.intensity = intensity
        self.falloff = falloff
        self.exponent = exponent
        self._freq = 0.0
        self._amp = 0.0
        self._jitter = 0.0
        self._sprite: Surface | None = None
        self._sprite_scale = 0.0
        self._scratch: Surface | None = None
        self._flicker_seed = 0.0
        self._init_animation()
        self.cast_shadows = bool(cast_shadows)

    @property
    def radius(self) -> int:
        return self._radius

    @radius.setter
    def radius(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"radius must be an int >= 1, got {value!r}")
        self._radius = value
        self._sprite = None

    @property
    def color(self) -> tuple[int, int, int]:
        return self._color

    @color.setter
    def color(self, value: tuple[int, int, int]) -> None:
        self._color = value
        self._sprite = None

    @property
    def falloff(self) -> str:
        return self._falloff

    @falloff.setter
    def falloff(self, value: str) -> None:
        self._falloff = value
        self._sprite = None

    @property
    def exponent(self) -> float:
        return self._exponent

    @exponent.setter
    def exponent(self, value: float) -> None:
        self._exponent = float(value)
        self._sprite = None

    def set_flicker(
        self,
        frequency: float = 8.0,
        amplitude: float = 0.15,
        jitter: float = 0.05,
        seed: float = 0.0,
    ) -> None:
        """
        Enable a flame-like flicker. ``frequency <= 0`` disables it.

        The modulation is two detuned sine waves (irregular, organic) plus
        deterministic high-frequency jitter; advance time with
        :meth:`advance`. ``seed`` varies the jitter pattern between lights.
        """
        self._freq = frequency
        self._amp = max(0.0, min(0.9, amplitude))
        self._jitter = max(0.0, jitter)
        self._flicker_seed = float(seed)

    def sprite(self, lightmap: LightMap | None = None) -> Surface:
        """
        The light's private glow sprite (do not mutate externally).

        When a light map is given, the sprite is generated at light map
        resolution so the light's radius is independent of
        ``lightmap.scale``. Without a light map it uses full resolution.
        """
        scale = lightmap.scale if lightmap is not None else 1.0
        if self._sprite is None or abs(scale - self._sprite_scale) > 1e-9:
            radius = max(2, round(self._radius * scale))
            self._sprite = glow_sprite(
                radius, self._color, self._falloff, self._exponent
            ).copy()
            self._sprite_scale = scale
        return self._sprite

    def modulation(self) -> float:
        """Current flicker multiplier in [0, 1]."""
        return flicker_value(
            self._freq, self._amp, self._jitter, self._time, self._flicker_seed
        )

    def render(
        self, lightmap: LightMap, x: float, y: float, blend: int = LIGHT_ADD
    ) -> None:
        """Blit the light centered at scene coordinates ``(x, y)``."""
        ox, oy = self.wobble_offset()
        x += ox
        y += oy
        if not lightmap.visible(x, y, self._radius):
            return
        alpha = int(255 * max(0.0, self.intensity) * self.modulation())
        if alpha <= 0:
            return
        sprite, self._scratch = _dimmed_into(
            self.sprite(lightmap), alpha, self._scratch
        )
        scale = lightmap.scale
        lightmap.add_sprite(
            sprite,
            x * scale,
            y * scale,
            blend,
            lightmap_coords=True,
            shadows=self.cast_shadows,
        )


class Spotlight(_AnimatedLight):
    """
    Cone light with configurable spread and soft edge.

    The base cone sprite points right (+x); :meth:`set_direction` rotates
    it. Rotation results are cached in small angle buckets (default 4
    degrees), so following the mouse only costs a cached lookup.
    """

    __slots__ = (
        "_radius",
        "_color",
        "intensity",
        "_cone",
        "_softness",
        "_falloff",
        "_exponent",
        "direction",
        "_rotation_step",
        "_freq",
        "_amp",
        "_jitter",
        "_base",
        "_base_scale",
        "_rotations",
        "_max_rotations",
        "_scratch",
        "_flicker_seed",
        "cast_shadows",
    )

    def __init__(
        self,
        radius: int = 200,
        color: tuple[int, int, int] = (255, 255, 255),
        intensity: float = 1.0,
        cone: float = math.pi / 4,
        softness: float = 0.15,
        falloff: str = "exp",
        exponent: float = 4.0,
        rotation_step: float = 4.0,
        max_rotations: int = 12,
        cast_shadows: bool = True,
    ) -> None:
        self.radius = radius
        self.color = color
        self.intensity = intensity
        self.cone = cone
        self.softness = softness
        self.falloff = falloff
        self.exponent = exponent
        self.direction = 0.0
        self._rotations: dict[float, Surface] = {}
        self.rotation_step = rotation_step
        self.max_rotations = max_rotations
        self._freq = 0.0
        self._amp = 0.0
        self._jitter = 0.0
        self._base: Surface | None = None
        self._base_scale = 0.0
        self._scratch: Surface | None = None
        self._flicker_seed = 0.0
        self._init_animation()
        self.cast_shadows = bool(cast_shadows)

    def _drop_cache(self) -> None:
        self._base = None
        self._base_scale = 0.0
        self._rotations = {}

    @property
    def radius(self) -> int:
        return self._radius

    @radius.setter
    def radius(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"radius must be an int >= 1, got {value!r}")
        self._radius = value
        self._drop_cache()

    @property
    def color(self) -> tuple[int, int, int]:
        return self._color

    @color.setter
    def color(self, value: tuple[int, int, int]) -> None:
        self._color = value
        self._drop_cache()

    @property
    def cone(self) -> float:
        return self._cone

    @cone.setter
    def cone(self, value: float) -> None:
        self._cone = float(value)
        self._drop_cache()

    @property
    def softness(self) -> float:
        return self._softness

    @softness.setter
    def softness(self, value: float) -> None:
        self._softness = float(value)
        self._drop_cache()

    @property
    def falloff(self) -> str:
        return self._falloff

    @falloff.setter
    def falloff(self, value: str) -> None:
        self._falloff = value
        self._drop_cache()

    @property
    def exponent(self) -> float:
        return self._exponent

    @exponent.setter
    def exponent(self, value: float) -> None:
        self._exponent = float(value)
        self._drop_cache()

    @property
    def rotation_step(self) -> float:
        return self._rotation_step

    @rotation_step.setter
    def rotation_step(self, value: float) -> None:
        self._rotation_step = float(value)
        self._rotations = {}

    @property
    def max_rotations(self) -> int:
        return self._max_rotations

    @max_rotations.setter
    def max_rotations(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"max_rotations must be an int >= 1, got {value!r}")
        self._max_rotations = value
        while len(self._rotations) > value:
            self._rotations.pop(next(iter(self._rotations)))

    def set_direction(self, angle: float) -> None:
        """
        Aim the cone at ``angle`` radians (pygame convention: 0 = right,
        pi/2 = down, matching ``math.atan2(dy, dx)`` for screen coords).
        """
        self.direction = angle

    def set_flicker(
        self,
        frequency: float = 8.0,
        amplitude: float = 0.15,
        jitter: float = 0.05,
        seed: float = 0.0,
    ) -> None:
        """Enable flame-like brightness flicker (``frequency <= 0`` off)."""
        self._freq = frequency
        self._amp = max(0.0, min(0.9, amplitude))
        self._jitter = max(0.0, jitter)
        self._flicker_seed = float(seed)

    def modulation(self) -> float:
        """Current flicker multiplier in [0, 1]."""
        return flicker_value(
            self._freq, self._amp, self._jitter, self._time, self._flicker_seed
        )

    def _base_sprite(self, lightmap: LightMap | None = None) -> Surface:
        scale = lightmap.scale if lightmap is not None else 1.0
        if self._base is None or abs(scale - self._base_scale) > 1e-9:
            radius = max(2, round(self._radius * scale))
            self._base = spotlight_sprite(
                radius,
                self._color,
                self._cone,
                self._softness,
                self._falloff,
                self._exponent,
            ).copy()
            self._base_scale = scale
            self._rotations = {}
        return self._base

    def sprite(self, lightmap: LightMap | None = None) -> Surface:
        """Rotated sprite for the current direction (cached by angle bucket)."""
        base = self._base_sprite(lightmap)
        if self._rotation_step <= 0:
            return pygame.transform.rotate(base, -math.degrees(self.direction))

        step = math.radians(self._rotation_step)
        key = round((self.direction % (2 * math.pi)) / step) * step
        key %= 2 * math.pi

        cached = self._rotations.get(key)
        if cached is not None:
            return cached

        rotated = pygame.transform.rotate(base, -math.degrees(key))
        bytes_per_sprite = max(1, base.get_width() * base.get_height() * 4)
        limit = max(
            1,
            min(
                self._max_rotations,
                _MAX_ROTATION_BYTES // bytes_per_sprite,
            ),
        )
        if len(self._rotations) >= limit:
            self._rotations.pop(next(iter(self._rotations)))
        self._rotations[key] = rotated
        return rotated

    def render(
        self, lightmap: LightMap, x: float, y: float, blend: int = LIGHT_ADD
    ) -> None:
        """Blit the cone centered at scene coordinates ``(x, y)``."""
        ox, oy = self.wobble_offset()
        x += ox
        y += oy
        if not lightmap.visible(x, y, self._radius * 1.5):
            return
        alpha = int(255 * max(0.0, self.intensity) * self.modulation())
        if alpha <= 0:
            return
        sprite, self._scratch = _dimmed_into(
            self.sprite(lightmap), alpha, self._scratch
        )
        scale = lightmap.scale
        lightmap.add_sprite(
            sprite,
            x * scale,
            y * scale,
            blend,
            lightmap_coords=True,
            shadows=self.cast_shadows,
        )


_WIND_DIRS = 16
_WIND_LEVELS = 3


def _wind_strength(vx: float, vy: float, radius: int) -> float:
    """Normalize a wind vector to 0..1 relative to the light's radius."""
    return min(1.0, math.hypot(vx, vy) / max(1.0, radius * 0.6))


def _wind_bucket(vx: float, vy: float, radius: int) -> int:
    """
    Quantize a wind vector to a coarse bucket (16 directions x 3 levels,
    0 = no wind). Sprite regeneration only happens when the bucket changes.
    """
    s = _wind_strength(vx, vy, radius)
    if s < 0.05:
        return 0
    level = 2 if s >= 0.75 else (1 if s >= 0.35 else 0)
    if level == 0:
        return 0
    angle = math.atan2(vy, vx) % (2 * math.pi)
    direction = round(angle / (2 * math.pi / _WIND_DIRS)) % _WIND_DIRS
    return (level - 1) * _WIND_DIRS + direction + 1


class DynamicLight(_AnimatedLight):
    """
    Direction-reactive light for flames and other flowing glows.

    The glow elongates along the flow direction and its hot core shifts
    against it, like a flame pushed by the wind. The sprite shape is
    regenerated at light map resolution only when the direction crosses a
    coarse direction/strength bucket, so most frames cost the same single
    blit as a static light. Regenerating a radius-120 light at
    ``scale=0.25`` (a 60 px sprite) takes well under a millisecond.

    Direction uses the particle-system convention: compass degrees,
    ``0`` = right, ``90`` = down, ``180`` = left, ``270`` = up (screen
    coordinates). Feed it the same direction your particle presets use so
    the glow and the particles stay visually consistent::

        fire = DynamicLight(radius=130, color=(255, 160, 90))
        fire.set_direction(270, 0.6)   # upward flow, like a campfire
        fire.render(lightmap, fire_x, fire_y)
    """

    __slots__ = (
        "_radius",
        "_color",
        "intensity",
        "_exponent",
        "_stretch",
        "_core_shift",
        "_seed",
        "wind",
        "_freq",
        "_amp",
        "_jitter",
        "_sprite",
        "_bucket",
        "_bake_scale",
        "_regen_interval",
        "_regen_counter",
        "_last_baked_frame",
        "_frames",
        "_scratch",
        "_flicker_seed",
        "cast_shadows",
    )

    def __init__(
        self,
        radius: int = 120,
        color: tuple[int, int, int] = (255, 170, 90),
        intensity: float = 1.0,
        exponent: float = 4.0,
        stretch: float = 1.8,
        core_shift: float = 0.35,
        seed: int = 0,
        direction: tuple[float, float] = (0.0, 0.0),
        cast_shadows: bool = True,
    ) -> None:
        self.radius = radius
        self.color = color
        self.intensity = intensity
        self.exponent = exponent
        self.stretch = stretch
        self.core_shift = core_shift
        self.seed = seed
        self.wind = direction
        self._freq = 0.0
        self._amp = 0.0
        self._jitter = 0.0
        self._sprite: Surface | None = None
        self._bucket: int | None = None
        self._bake_scale = 0.0
        self._regen_interval = 0
        self._regen_counter = 0
        self._last_baked_frame: int | None = None
        self._frames = 0
        self._scratch: Surface | None = None
        self._flicker_seed = 0.0
        self._init_animation()
        self.cast_shadows = bool(cast_shadows)

    def _drop_cache(self) -> None:
        self._sprite = None
        self._bucket = None

    @property
    def radius(self) -> int:
        return self._radius

    @radius.setter
    def radius(self, value: int) -> None:
        if not isinstance(value, int) or isinstance(value, bool) or value < 1:
            raise ValueError(f"radius must be an int >= 1, got {value!r}")
        self._radius = value
        self._drop_cache()

    @property
    def color(self) -> tuple[int, int, int]:
        return self._color

    @color.setter
    def color(self, value: tuple[int, int, int]) -> None:
        self._color = value
        self._drop_cache()

    @property
    def exponent(self) -> float:
        return self._exponent

    @exponent.setter
    def exponent(self, value: float) -> None:
        self._exponent = float(value)
        self._drop_cache()

    @property
    def stretch(self) -> float:
        return self._stretch

    @stretch.setter
    def stretch(self, value: float) -> None:
        self._stretch = float(value)
        self._drop_cache()

    @property
    def core_shift(self) -> float:
        return self._core_shift

    @core_shift.setter
    def core_shift(self, value: float) -> None:
        self._core_shift = float(value)
        self._drop_cache()

    @property
    def seed(self) -> int:
        return self._seed

    @seed.setter
    def seed(self, value: int) -> None:
        self._seed = value
        self._drop_cache()

    def set_wind(self, vx: float, vy: float) -> None:
        """Set the flow vector directly (scene units per second)."""
        self.wind = (vx, vy)

    def set_direction(self, direction: float, strength: float = 1.0) -> None:
        """
        Set the flow direction from compass degrees (0 = right, 90 = down,
        180 = left, 270 = up) and a strength in 0..1 - the same convention
        particle systems use for their ``direction`` presets.

        The strength is normalized to the light's radius, so 1.0 produces
        the full elongation/lean.
        """
        angle = math.radians(direction)
        scale = strength * max(1.0, self._radius * 0.6)
        self.wind = (math.cos(angle) * scale, math.sin(angle) * scale)

    def set_flicker(
        self,
        frequency: float = 8.0,
        amplitude: float = 0.2,
        jitter: float = 0.06,
        seed: float = 0.0,
    ) -> None:
        """Enable flame-like brightness flicker (``frequency <= 0`` off)."""
        self._freq = frequency
        self._amp = max(0.0, min(0.9, amplitude))
        self._jitter = max(0.0, jitter)
        self._flicker_seed = float(seed)

    def set_regen_interval(self, frames: int) -> None:
        """
        Force a sprite regeneration every ``frames`` rendered frames (0 =
        off). Re-bakes the glow with a slightly different wobble phase for
        a dancing flame at the cost of one small regeneration per interval.
        """
        self._regen_interval = max(0, frames)

    def modulation(self) -> float:
        """Current flicker multiplier in [0, 1]."""
        return flicker_value(
            self._freq, self._amp, self._jitter, self._time, self._flicker_seed
        )

    def _bake(self, lightmap: LightMap) -> Surface:
        lm_radius = max(2, round(self._radius * lightmap.scale))
        phase = self._seed + (self._regen_counter % 97)
        sprite = dynamic_glow_sprite(
            lm_radius,
            self._color,
            self.wind,
            self._stretch,
            self._core_shift,
            self._exponent,
            phase,
        )
        self._bake_scale = lightmap.scale
        return sprite.copy()

    def sprite(self, lightmap: LightMap | None = None) -> Surface:
        """
        Current sprite at light map resolution; regenerates when the wind
        bucket changes, the light map scale changes (or a regen interval
        is set and due).
        """
        if lightmap is None:
            raise ValueError("DynamicLight.sprite() needs a lightmap")
        bucket = _wind_bucket(self.wind[0], self.wind[1], self._radius)
        due = (
            self._regen_interval > 0
            and self._frames % self._regen_interval == 0
            and self._last_baked_frame != self._frames
        )
        scale_changed = abs(lightmap.scale - self._bake_scale) > 1e-9
        if self._sprite is None or bucket != self._bucket or due or scale_changed:
            self._bucket = bucket
            self._regen_counter += 1
            self._last_baked_frame = self._frames
            self._sprite = self._bake(lightmap)
        return self._sprite

    def render(
        self, lightmap: LightMap, x: float, y: float, blend: int = LIGHT_ADD
    ) -> None:
        """Blit the light centered at scene coordinates ``(x, y)``."""
        self._frames += 1
        alpha = int(255 * max(0.0, self.intensity) * self.modulation())
        if alpha <= 0:
            return
        ox, oy = self.wobble_offset()
        x += ox
        y += oy
        if not lightmap.visible(x, y, self._radius):
            return
        sprite, self._scratch = _dimmed_into(
            self.sprite(lightmap), alpha, self._scratch
        )
        scale = lightmap.scale
        lightmap.add_sprite(
            sprite,
            x * scale,
            y * scale,
            blend,
            lightmap_coords=True,
            shadows=self.cast_shadows,
        )
