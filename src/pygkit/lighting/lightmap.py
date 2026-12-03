"""
Light map - the core of the 2D lighting pipeline.

The classic 2D approach, generalized: render all lights into a small
grayscale/colored surface (the light map), then multiply the scene by it.
Every frame costs one fill, a few small sprite blits, one scaled blit and
one multiply - no full-screen allocations, so it stays at 60 FPS.

The current light layer is kept separate from ambient darkness so negative
lights only affect actual light, and so fog-of-war memory never stores the
ambient floor. Optional rect occluders cast hard shadows, visible wall
faces are revealed by default, explored memory keeps previously lit areas
dimly visible, and clearance reveals keep discovered areas visible at full
brush brightness.

Frame usage::

    lightmap = LightMap((800, 600), scale=0.5, explored_dim=0.35)
    lightmap.set_ambient((20, 25, 40), 0.15)
    lightmap.set_occluders(wall_rects)

    # per frame:
    lightmap.clear()            # reset current light layer
    torch.render(lightmap, tx, ty)
    lightmap.reveal(px, py, 96) # persistent fog clearance around the player
    lightmap.apply(scene)       # remembers explored, combines, multiplies

``clear()`` only resets the current light layer. Ambient darkness and
explored fog memory persist until changed with :meth:`set_ambient` and
:meth:`reset_explored`.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

import pygame
from pygame import Surface

from .blend import LIGHT_ADD, RGB_ADD, RGB_MAX, RGB_MULT, SCENE_MULT
from .occlusion import OccluderIndex, shadow_polygon
from .sprites import reveal_sprite

__all__ = ["LightMap"]

_UNSUPPORTED_SHADOW_BLENDS = frozenset(
    {
        pygame.BLEND_RGB_MULT,
        pygame.BLEND_RGBA_MULT,
        pygame.BLEND_RGB_MIN,
        pygame.BLEND_RGBA_MIN,
    }
)


class LightMap:
    """
    Low-resolution light map that composites lights and applies them to a
    scene surface with a configurable blend mode.
    """

    __slots__ = (
        "_size",
        "_scale",
        "_pixelated",
        "_lights",
        "_combined",
        "_scaled",
        "_ambient_color",
        "_ambient_intensity",
        "_explored",
        "_explored_dim",
        "_explored_tint",
        "_explored_scaled",
        "_clearance",
        "_occluders",
        "_occluder_index",
        "_occluders_dirty",
        "_shadows_enabled",
        "_wall_reveal",
        "_shadow_sprites",
        "_shadow_masks",
        "_reveal_masks",
    )

    def __init__(
        self,
        size: tuple[int, int],
        scale: float = 0.5,
        pixelated: bool = False,
        explored_dim: float | None = None,
        explored_tint: tuple[int, int, int] | None = None,
        wall_reveal: bool = True,
    ) -> None:
        """
        Args:
            size: scene size in pixels the light map will be applied to
            scale: light map resolution as a fraction of ``size``
                (0.25 - 0.5 is a good range; lower is faster)
            pixelated: use nearest-neighbor scaling instead of smoothing
                for a chunky pixel-art light look
            explored_dim: brightness of remembered light areas in
                0..1. ``None`` disables fog of war. Clearance reveals
                (``reveal()``) are stored separately and are not dimmed
                by this value.
            explored_tint: optional color multiplied into remembered areas
            wall_reveal: reveal the visible face of walls touched by light
                (default ``True``). The shadow behind each wall is
                unchanged, so areas behind walls remain hidden.
        """
        self._size = size
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError(f"scale must be > 0, got {scale!r}")
        self._scale = float(scale)
        self._pixelated = pixelated
        self._ambient_color = (0, 0, 0)
        self._ambient_intensity = 0.0
        self._explored = None
        self._explored_dim = None
        self._explored_tint = (255, 255, 255)
        self._explored_scaled = None
        self._clearance = None
        self._occluders: list[pygame.Rect] = []
        self._occluder_index: OccluderIndex | None = None
        self._occluders_dirty = False
        self._shadows_enabled = True
        self._wall_reveal = bool(wall_reveal)
        self._shadow_sprites: dict[tuple[int, int], Surface] = {}
        self._shadow_masks: dict[tuple[int, int], Surface] = {}
        self._reveal_masks: dict[tuple[int, int], Surface] = {}

        lw = max(1, round(size[0] * scale))
        lh = max(1, round(size[1] * scale))
        self._lights = pygame.Surface((lw, lh), pygame.SRCALPHA)
        self._lights.fill((0, 0, 0, 255))
        self._combined = pygame.Surface((lw, lh), pygame.SRCALPHA)
        self._scaled = pygame.Surface(size, pygame.SRCALPHA)
        self.set_explored(explored_dim, explored_tint)

    @property
    def size(self) -> tuple[int, int]:
        return self._size

    @property
    def scale(self) -> float:
        return self._scale

    @property
    def pixelated(self) -> bool:
        return self._pixelated

    @pixelated.setter
    def pixelated(self, value: bool) -> None:
        self._pixelated = bool(value)

    @property
    def lightmap_size(self) -> tuple[int, int]:
        return self._lights.get_size()

    @property
    def explored_dim(self) -> float | None:
        return self._explored_dim

    @property
    def occluders(self) -> tuple[pygame.Rect, ...]:
        return tuple(self._occluders)

    @property
    def shadows(self) -> bool:
        return self._shadows_enabled

    @shadows.setter
    def shadows(self, value: bool) -> None:
        self._shadows_enabled = bool(value)

    @property
    def wall_reveal(self) -> bool:
        """
        Whether visible wall surfaces receive light.

        When enabled, an occluder touched by a light or clearance brush is
        drawn with that light on its visible face. The shadow cast behind
        the occluder is unchanged, so the area behind the wall remains
        hidden. Disable to keep the original fully dark wall footprint.
        """
        return self._wall_reveal

    @wall_reveal.setter
    def wall_reveal(self, value: bool) -> None:
        self._wall_reveal = bool(value)

    def set_scale(self, scale: float) -> None:
        """Recreate the light map at a new resolution fraction of ``size``."""
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError(f"scale must be > 0, got {scale!r}")
        if abs(scale - self._scale) < 1e-12:
            return
        old_explored = self._explored
        old_clearance = self._clearance
        self._scale = float(scale)
        lw = max(1, round(self._size[0] * scale))
        lh = max(1, round(self._size[1] * scale))
        self._lights = pygame.Surface((lw, lh), pygame.SRCALPHA)
        self._lights.fill((0, 0, 0, 255))
        self._combined = pygame.Surface((lw, lh), pygame.SRCALPHA)
        self._shadow_sprites.clear()
        self._shadow_masks.clear()

        if old_explored is not None:
            explored = pygame.Surface((lw, lh), pygame.SRCALPHA)
            if old_explored.get_size() == (lw, lh):
                explored.blit(old_explored, (0, 0))
            elif self._pixelated:
                pygame.transform.scale(old_explored, (lw, lh), explored)
            else:
                pygame.transform.smoothscale(old_explored, (lw, lh), explored)
            self._explored = explored
            self._explored_scaled = pygame.Surface((lw, lh), pygame.SRCALPHA)

            if old_clearance is not None:
                clearance = pygame.Surface((lw, lh), pygame.SRCALPHA)
                if old_clearance.get_size() == (lw, lh):
                    clearance.blit(old_clearance, (0, 0))
                elif self._pixelated:
                    pygame.transform.scale(old_clearance, (lw, lh), clearance)
                else:
                    pygame.transform.smoothscale(
                        old_clearance, (lw, lh), clearance
                    )
                self._clearance = clearance
            else:
                self._clearance = pygame.Surface((lw, lh), pygame.SRCALPHA)
                self._clearance.fill((0, 0, 0, 255))
        else:
            self._clearance = None

    def set_ambient(
        self, color: tuple[int, int, int] = (0, 0, 0), intensity: float = 0.0
    ) -> None:
        """Set the base darkness color and how much of it shows (0-1)."""
        if len(color) != 3:
            raise ValueError(f"ambient color must have 3 channels, got {color!r}")
        if not math.isfinite(intensity):
            raise ValueError(f"ambient intensity must be finite, got {intensity!r}")
        self._ambient_color = tuple(max(0, min(255, int(c))) for c in color)
        self._ambient_intensity = max(0.0, min(1.0, intensity))

    def set_explored(
        self,
        dim: float | None,
        tint: tuple[int, int, int] | None = None,
    ) -> None:
        """
        Enable, disable, or retune persistent explored memory.

        ``dim=None`` disables fog of war and frees the memory surfaces.
        ``tint`` colors remembered light; ``None`` keeps the current tint.
        """
        if dim is None:
            self._explored = None
            self._explored_dim = None
            self._explored_scaled = None
            self._clearance = None
            return
        if not math.isfinite(dim):
            raise ValueError(f"explored_dim must be finite, got {dim!r}")
        if tint is not None:
            if len(tint) != 3:
                raise ValueError(f"explored tint must have 3 channels, got {tint!r}")
            self._explored_tint = tuple(max(0, min(255, int(c))) for c in tint)
        self._explored_dim = max(0.0, min(1.0, float(dim)))
        if self._explored is None:
            lw, lh = self._lights.get_size()
            self._explored = pygame.Surface((lw, lh), pygame.SRCALPHA)
            self._explored.fill((0, 0, 0, 255))
            self._explored_scaled = pygame.Surface((lw, lh), pygame.SRCALPHA)
        if self._clearance is None:
            lw, lh = self._lights.get_size()
            self._clearance = pygame.Surface((lw, lh), pygame.SRCALPHA)
            self._clearance.fill((0, 0, 0, 255))

    def clear_clearance(self) -> None:
        """Forget clearance reveals while keeping light-derived memory."""
        if self._clearance is not None:
            self._clearance.fill((0, 0, 0, 255))

    def reset_explored(self) -> None:
        """Forget explored fog memory and clearance reveals."""
        if self._explored is not None:
            self._explored.fill((0, 0, 0, 255))
        self.clear_clearance()

    def clear(self) -> None:
        """Reset the current light layer. Call once per frame."""
        self._lights.fill((0, 0, 0, 255))

    def remember(self) -> None:
        """Merge the current light layer into explored fog memory."""
        if self._explored is not None:
            self._explored.blit(self._lights, (0, 0), special_flags=RGB_MAX)

    def reveal(
        self,
        x: float,
        y: float,
        radius: float,
        *,
        color: tuple[int, int, int] = (255, 255, 255),
        feather: float = 0.35,
        walls: bool = True,
        wall_reveal: bool | None = None,
        current: bool = False,
    ) -> None:
        """
        Permanently clear fog of war around a scene-space circle.

        This is independent of lights: call it each frame for the player
        (or once for a discovered room) to reveal a clearance radius that
        persists after the object leaves. When ``walls`` is true, nearby
        occluders block the reveal using the same rect shadows as lights.

        Clearance is stored in its own layer and is not dimmed by
        ``explored_dim``, so the original tiles show at the brush color.
        White reveals them at full brightness; pass a darker color for a
        dimmer reveal.

        Args:
            x: scene-space x position of the brush center
            y: scene-space y position of the brush center
            radius: reveal radius in scene pixels
            color: brush color; white reveals at full brightness
            feather: fraction of the radius used for the soft edge
                (``0`` = hard circle, ``1`` = fade across the whole radius)
            walls: block the reveal behind occluders
            wall_reveal: reveal the wall surface itself when it lies inside
                the brush. ``None`` uses :attr:`LightMap.wall_reveal`.
                Areas behind the wall remain blocked by the shadow.
            current: also add the brush to the current light layer

        Does nothing when explored memory is disabled.
        """
        if self._explored is None or self._clearance is None:
            return
        if not math.isfinite(radius) or radius <= 0:
            raise ValueError(f"radius must be > 0, got {radius!r}")

        scale = self._scale
        lm_radius = max(2, round(radius * scale))
        brush = reveal_sprite(lm_radius, color, feather)
        lx, ly = x * scale, y * scale
        sw, sh = brush.get_size()
        left = round(lx - sw / 2)
        top = round(ly - sh / 2)
        lw, lh = self._clearance.get_size()
        if left >= lw or top >= lh or left + sw <= 0 or top + sh <= 0:
            return

        if walls and self._occluders:
            reveal = self._wall_reveal if wall_reveal is None else wall_reveal
            brush = self._shadowed_sprite(
                brush,
                left,
                top,
                lx,
                ly,
                LIGHT_ADD,
                reveal_walls=reveal,
            )

        self._clearance.blit(brush, (left, top), special_flags=RGB_MAX)
        if current:
            self._lights.blit(brush, (left, top), special_flags=LIGHT_ADD)

    def set_occluders(
        self,
        rects: pygame.Rect | Iterable[pygame.Rect],
    ) -> None:
        """
        Replace the occluder set with scene-space rectangles.

        A single ``pygame.Rect`` or any iterable of rects is accepted.
        Occluders only affect lights with ``cast_shadows`` enabled (or
        ``shadows=True`` passed to :meth:`add_sprite`).
        """
        if isinstance(rects, pygame.Rect):
            rects = [rects]
        occluders: list[pygame.Rect] = []
        for rect in rects:
            value = pygame.Rect(rect)
            if value.width > 0 and value.height > 0:
                occluders.append(value)
        self._occluders = occluders
        self._occluder_index = None
        self._occluders_dirty = True

    def add_occluder(self, rect: pygame.Rect) -> None:
        """Add one scene-space occluder rectangle."""
        value = pygame.Rect(rect)
        if value.width <= 0 or value.height <= 0:
            return
        self._occluders.append(value)
        self._occluders_dirty = True

    def remove_occluder(self, rect: pygame.Rect) -> None:
        """Remove one occluder rectangle if present."""
        value = pygame.Rect(rect)
        try:
            self._occluders.remove(value)
        except ValueError:
            return
        self._occluders_dirty = True

    def clear_occluders(self) -> None:
        """Remove every occluder."""
        self._occluders.clear()
        self._occluder_index = None
        self._occluders_dirty = False

    def visible(self, x: float, y: float, radius: float) -> bool:
        """Return whether a scene-space circle overlaps the light map."""
        scale = self._scale
        lx, ly = x * scale, y * scale
        r = max(1.0, radius * scale)
        lw, lh = self._lights.get_size()
        return lx + r >= 0 and lx - r <= lw and ly + r >= 0 and ly - r <= lh

    def add_sprite(
        self,
        sprite: Surface,
        x: float,
        y: float,
        blend: int = LIGHT_ADD,
        lightmap_coords: bool = False,
        shadows: bool | None = None,
    ) -> None:
        """
        Blit a light sprite centered at ``(x, y)``.

        By default ``(x, y)`` are scene coordinates and get scaled by the
        light map's resolution factor. Pass ``lightmap_coords=True`` when
        the sprite was generated directly at light map resolution (see
        ``pygkit.lighting.PointLight``); the coordinates are then used
        as-is.

        ``blend`` defaults to additive (LIGHT_ADD = RGB_ADD); pass RGB_SUB /
        RGBA_SUB for negative lights / shadows. MULT and MIN blends are not
        supported while shadows are active because their neutral value is
        255; pass ``shadows=False`` to use them as plain blits.

        ``shadows`` defaults to ``True`` when occluders are set. Set
        ``lightmap.shadows = False`` to disable all light shadows, or pass
        ``shadows=False`` for one sprite. Occluder rects are projected from
        the sprite center, so the sprite must be centered on the light
        position and sized in light map pixels. Lights created by this
        package already satisfy both requirements.
        """
        if lightmap_coords:
            lx, ly = x, y
        else:
            scale = self._scale
            lx, ly = x * scale, y * scale

        sw, sh = sprite.get_size()
        left = round(lx - sw / 2)
        top = round(ly - sh / 2)
        lw, lh = self._lights.get_size()
        if left >= lw or top >= lh or left + sw <= 0 or top + sh <= 0:
            return

        if not self._shadows_enabled:
            shadows = False
        elif shadows is None:
            shadows = True
        if shadows and self._occluders:
            if blend in _UNSUPPORTED_SHADOW_BLENDS:
                raise ValueError(
                    "add_sprite does not support MULT or MIN blends with "
                    "shadows; pass shadows=False or use ADD/SUB/MAX"
                )
            sprite = self._shadowed_sprite(
                sprite,
                left,
                top,
                lx,
                ly,
                blend,
                reveal_walls=self._wall_reveal,
            )

        self._lights.blit(sprite, (left, top), special_flags=blend)

    def apply(
        self,
        surface: Surface,
        blend: int = SCENE_MULT,
        remember: bool = True,
    ) -> Surface:
        """
        Apply the light map to ``surface`` in place and return it.

        The default blend (SCENE_MULT = RGB_MULT) darkens unlit areas and
        reveals the scene in lit ones. Pass RGB_ADD / RGB_SUB / RGB_MAX / ...
        compositing styles.

        When explored memory is enabled, the current light layer is merged
        into it first (unless ``remember=False``), then the dimmed explored
        layer is combined with ambient and current light.
        """
        if self._explored is not None and remember:
            self.remember()
        combined = self._combine()
        tw, th = surface.get_size()
        if combined.get_size() == (tw, th):
            surface.blit(combined, (0, 0), special_flags=blend)
            return surface

        if self._scaled.get_size() != (tw, th):
            self._scaled = pygame.Surface((tw, th), pygame.SRCALPHA)

        if self._pixelated:
            pygame.transform.scale(combined, (tw, th), self._scaled)
        else:
            pygame.transform.smoothscale(combined, (tw, th), self._scaled)

        surface.blit(self._scaled, (0, 0), special_flags=blend)
        return surface

    def _combine(self) -> Surface:
        r, g, b = self._ambient_color
        intensity = self._ambient_intensity
        self._combined.fill(
            (int(r * intensity), int(g * intensity), int(b * intensity), 255)
        )
        self._combined.blit(self._lights, (0, 0), special_flags=RGB_ADD)

        if (
            self._explored is not None
            and self._explored_scaled is not None
            and self._explored_dim is not None
            and self._explored_dim > 0
        ):
            tr, tg, tb = self._explored_tint
            dim = self._explored_dim
            self._explored_scaled.fill(
                (int(tr * dim), int(tg * dim), int(tb * dim), 255)
            )
            self._explored_scaled.blit(self._explored, (0, 0), special_flags=RGB_MULT)
            self._combined.blit(self._explored_scaled, (0, 0), special_flags=RGB_MAX)

        if self._clearance is not None:
            self._combined.blit(self._clearance, (0, 0), special_flags=RGB_MAX)

        return self._combined

    def _nearby_occluders(self, area: pygame.Rect) -> list[pygame.Rect]:
        if not self._occluders:
            return []
        if self._occluder_index is None or self._occluders_dirty:
            self._occluder_index = OccluderIndex(self._occluders)
            self._occluders_dirty = False
        return self._occluder_index.query(area)

    @staticmethod
    def _scratch(
        cache: dict[tuple[int, int], Surface],
        size: tuple[int, int],
    ) -> Surface:
        surface = cache.get(size)
        if surface is None:
            if len(cache) >= 8:
                cache.pop(next(iter(cache)))
            surface = pygame.Surface(size, pygame.SRCALPHA)
            cache[size] = surface
        return surface

    @staticmethod
    def _near_face_point(
        rect: pygame.Rect,
        center: tuple[float, float],
    ) -> tuple[float, float] | None:
        """Return a point just outside ``rect`` on the side facing ``center``."""
        cx, cy = center
        nx = max(rect.left, min(cx, rect.right))
        ny = max(rect.top, min(cy, rect.bottom))
        dx, dy = cx - nx, cy - ny
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return None
        return nx + dx / length * 2.0, ny + dy / length * 2.0

    def _shadowed_sprite(
        self,
        sprite: Surface,
        left: int,
        top: int,
        center_x: float,
        center_y: float,
        blend: int,
        *,
        reveal_walls: bool = False,
    ) -> Surface:
        sw, sh = sprite.get_size()
        scale = self._scale
        scene_radius = max(sw, sh) / (2.0 * scale) + 1.0
        scene_x = center_x / scale
        scene_y = center_y / scale
        area = pygame.Rect(
            round(scene_x - scene_radius),
            round(scene_y - scene_radius),
            max(1, round(scene_radius * 2)),
            max(1, round(scene_radius * 2)),
        )
        rects = self._nearby_occluders(area)
        if not rects:
            return sprite

        scratch = self._scratch(self._shadow_sprites, (sw, sh))
        scratch.fill((0, 0, 0, 0))
        scratch.blit(sprite, (0, 0))
        mask = None
        if blend == LIGHT_ADD:
            target = scratch
        else:
            mask = self._scratch(self._shadow_masks, (sw, sh))
            mask.fill((255, 255, 255, 255))
            target = mask
        far = max(sw, sh) * 2.0 + 2.0
        walls: list[
            tuple[pygame.Rect, list[tuple[int, int]], pygame.Rect]
        ] = []

        for rect in rects:
            lm_rect = pygame.Rect(
                round(rect.left * scale),
                round(rect.top * scale),
                max(1, round(rect.width * scale)),
                max(1, round(rect.height * scale)),
            )
            polygon = shadow_polygon(lm_rect, (center_x, center_y), far)
            if polygon is None:
                target.fill((0, 0, 0, 255))
                walls.clear()
                break
            points = [
                (int(round(px - left)), int(round(py - top)))
                for px, py in polygon
            ]
            if len(points) >= 3:
                pygame.draw.polygon(target, (0, 0, 0, 255), points)
                xs = [px for px, _ in points]
                ys = [py for _, py in points]
                shadow_bounds = pygame.Rect(
                    min(xs),
                    min(ys),
                    max(xs) - min(xs),
                    max(ys) - min(ys),
                )
                walls.append((lm_rect, points, shadow_bounds))

        if reveal_walls and walls:
            self._reveal_wall_surfaces(
                sprite,
                target,
                scratch,
                mask,
                left,
                top,
                walls,
                (center_x, center_y),
            )

        if mask is not None:
            scratch.blit(mask, (0, 0), special_flags=RGB_MULT)
        return scratch

    def _reveal_wall_surfaces(
        self,
        sprite: Surface,
        target: Surface,
        scratch: Surface,
        mask: Surface | None,
        left: int,
        top: int,
        walls: list[
            tuple[pygame.Rect, list[tuple[int, int]], pygame.Rect]
        ],
        center: tuple[float, float],
    ) -> None:
        """
        Restore light on the visible face of nearby walls.

        Visibility is sampled at a point just outside each wall on the
        side facing the light. Sampling happens before any wall is
        restored, so an earlier wall cannot make a later hidden wall
        appear visible. Each wall is then restored only where another
        occluder's shadow does not cover it.
        """
        sw, sh = scratch.get_size()
        bounds = pygame.Rect(0, 0, sw, sh)
        visible: list[tuple[int, pygame.Rect]] = []

        for index, (wall, _points, _shadow_bounds) in enumerate(walls):
            point = self._near_face_point(wall, center)
            if point is None:
                continue
            sx = round(point[0] - left)
            sy = round(point[1] - top)
            if not bounds.collidepoint(sx, sy):
                continue
            sample = target.get_at((sx, sy))
            if sample.r + sample.g + sample.b > 0:
                visible.append((index, wall))

        if not visible:
            return

        restore = self._scratch(self._reveal_masks, (sw, sh))
        for index, wall in visible:
            dest = pygame.Rect(
                wall.left - left,
                wall.top - top,
                wall.width,
                wall.height,
            ).clip(bounds)
            if dest.width <= 0 or dest.height <= 0:
                continue

            restore.fill((0, 0, 0, 0), dest)
            pygame.draw.rect(restore, (255, 255, 255, 255), dest)
            restore.set_clip(dest)
            for other_index, (_, points, shadow_bounds) in enumerate(walls):
                if other_index == index:
                    continue
                if not shadow_bounds.colliderect(dest):
                    continue
                pygame.draw.polygon(restore, (0, 0, 0, 0), points)
            restore.set_clip(None)

            if mask is None:
                patch = sprite.subsurface(dest).copy()
                patch.blit(
                    restore,
                    (0, 0),
                    dest,
                    special_flags=pygame.BLEND_RGBA_MULT,
                )
                scratch.fill((0, 0, 0, 0), dest)
                scratch.blit(patch, dest.topleft)
            else:
                mask.blit(
                    restore,
                    dest.topleft,
                    dest,
                    special_flags=pygame.BLEND_RGBA_MAX,
                )
