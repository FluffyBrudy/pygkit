"""
Sprite silhouette outlines with cached rim and glow surfaces.

Outlines are generated from the sprite's alpha mask, so they follow the
visible silhouette rather than its bounding box. The mask ring includes
holes and disconnected components, which :meth:`pygame.mask.Mask.outline`
does not: that method returns a single contour and is exposed separately
as :func:`outline_points` for effects that need a point list.

Generation is the expensive part. :class:`SpriteOutline` caches the
generated surfaces per sprite (or per caller-supplied key), so drawing a
stable sprite costs one rim blit and, optionally, one additive glow blit.
"""

from __future__ import annotations

from collections.abc import Hashable
from typing import Any

import pygame
from pygame import Mask, Surface

__all__ = ["SpriteOutline", "outline_surface", "outline_points"]

_ADDITIVE_BLENDS = (pygame.BLEND_RGB_ADD, pygame.BLEND_RGBA_ADD)


def _check_int(value: Any, name: str, minimum: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} must be an int >= {minimum}, got {value!r}")
    return value


def _rgba(
    color: tuple[int, int, int] | tuple[int, int, int, int] | str | pygame.Color,
    alpha: int | None = None,
) -> tuple[int, int, int, int]:
    try:
        value = pygame.Color(color)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"invalid color {color!r}") from exc
    if alpha is None:
        alpha = value.a
    else:
        _check_int(alpha, "alpha", 0)
        if alpha > 255:
            raise ValueError(f"alpha must be <= 255, got {alpha!r}")
    return value.r, value.g, value.b, alpha


def _ring_mask(mask: Mask, thickness: int) -> Mask:
    """Return a mask containing the ``thickness``-pixel border of ``mask``."""
    kernel = Mask((thickness * 2 + 1, thickness * 2 + 1))
    kernel.fill()
    outer = mask.convolve(kernel)
    ring = outer.copy()
    ring.erase(mask, (thickness, thickness))
    return ring


def _crop(surface: Surface, inset: int, size: tuple[int, int]) -> Surface:
    """Remove the empty margin added by ``Mask.convolve``."""
    if surface.get_size() == size:
        return surface
    return surface.subsurface((inset, inset, *size)).copy()


def _build_layers(
    surface: Surface,
    color: Any,
    thickness: int,
    glow: int,
    glow_color: Any,
    alpha: int | None,
) -> tuple[Surface, Surface | None]:
    width, height = surface.get_size()
    pad = thickness + glow + 2
    padded = Surface((width + pad * 2, height + pad * 2), pygame.SRCALPHA)
    padded.blit(surface, (pad, pad))

    mask = pygame.mask.from_surface(padded)
    if mask.count() == 0:
        empty = Surface(padded.get_size(), pygame.SRCALPHA)
        return empty, None

    ring = _ring_mask(mask, thickness)
    # Mask.convolve expands the mask by ``thickness`` on every side. Crop
    # that empty margin so the returned surface keeps the documented pad.
    desired = padded.get_size()
    rim_color = _rgba(color, alpha)
    rim = _crop(
        ring.to_surface(setcolor=rim_color, unsetcolor=(0, 0, 0, 0)),
        thickness,
        desired,
    )

    if glow <= 0:
        return rim, None

    glow_rgb = _rgba(glow_color if glow_color is not None else color, alpha)
    if glow_rgb == rim_color:
        source = rim
    else:
        source = _crop(
            ring.to_surface(setcolor=glow_rgb, unsetcolor=(0, 0, 0, 0)),
            thickness,
            desired,
        )
    return rim, pygame.transform.box_blur(source, glow)


def outline_surface(
    surface: Surface,
    color: tuple[int, int, int] | tuple[int, int, int, int] | str = (255, 255, 255),
    thickness: int = 1,
    *,
    glow: int = 0,
    glow_color: tuple[int, int, int] | tuple[int, int, int, int] | str | None = None,
    alpha: int | None = None,
) -> Surface:
    """
    Return a padded outline surface for ``surface``.

    The returned surface contains the silhouette rim and, when ``glow`` is
    greater than zero, a blurred glow combined with it. The sprite itself
    is not included. Use :class:`SpriteOutline` instead when the same
    sprite is drawn repeatedly: it caches the generated layers and draws
    the glow additively.

    Args:
        surface: sprite whose alpha channel defines the silhouette
        color: rim color, as RGB/RGBA or a pygame color name
        thickness: rim width in pixels
        glow: blur radius for the outer glow; ``0`` disables it
        glow_color: glow color; defaults to ``color``
        alpha: optional alpha override for the rim and glow

    Raises:
        ValueError: if ``thickness``, ``glow``, ``alpha``, or a color is
            invalid.
    """
    thickness = _check_int(thickness, "thickness", 1)
    glow = _check_int(glow, "glow", 0)
    rim, glow_surface = _build_layers(
        surface,
        color,
        thickness,
        glow,
        glow_color,
        alpha,
    )
    if glow_surface is None:
        return rim

    combined = rim.copy()
    combined.blit(glow_surface, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return combined


def outline_points(
    surface: Surface | Mask,
    every: int = 1,
) -> list[tuple[int, int]]:
    """
    Return contour points for a sprite or mask.

    This is a thin wrapper around :meth:`pygame.mask.Mask.outline`. That
    method returns a single outer contour: holes and additional
    disconnected components are not included. Use
    :class:`SpriteOutline` when the complete silhouette is required.

    Args:
        surface: sprite or mask to trace
        every: keep one point out of every ``every`` boundary points
    """
    every = _check_int(every, "every", 1)
    if isinstance(surface, Mask):
        mask = surface
    elif isinstance(surface, Surface):
        mask = pygame.mask.from_surface(surface)
    else:
        raise TypeError(
            f"surface must be a pygame.Surface or pygame.Mask, got {surface!r}"
        )
    return mask.outline(every)


class SpriteOutline:
    """
    Cached sprite outline style.

    One instance represents one visual style (color, thickness, glow). The
    generated rim and glow surfaces are cached per sprite, so drawing a
    stable sprite costs two blits. Use ``key`` when the same surface is
    reused for different animation frames, or call :meth:`clear_cache`
    after mutating a sprite in place.

    Example::

        outline = SpriteOutline((120, 220, 255), thickness=2, glow=3)
        outline.draw(screen, player_sprite, player.x, player.y)

    Args:
        color: rim color, as RGB/RGBA or a pygame color name
        thickness: rim width in pixels
        glow: blur radius for the outer glow; ``0`` disables it
        glow_color: glow color; defaults to ``color``
        alpha: optional alpha override for the rim and glow
        max_cache: maximum number of cached sprite outlines
    """

    __slots__ = (
        "_color",
        "_alpha",
        "_thickness",
        "_glow",
        "_glow_color",
        "_max_cache",
        "_pad",
        "_cache",
        "_scratch",
    )

    def __init__(
        self,
        color: tuple[int, int, int] | tuple[int, int, int, int] | str = (
            255,
            255,
            255,
        ),
        thickness: int = 1,
        *,
        glow: int = 0,
        glow_color: (
            tuple[int, int, int] | tuple[int, int, int, int] | str | None
        ) = None,
        alpha: int | None = None,
        max_cache: int = 16,
    ) -> None:
        rgba = _rgba(color, alpha)
        self._color = (rgba[0], rgba[1], rgba[2])
        self._alpha = rgba[3]
        self._thickness = _check_int(thickness, "thickness", 1)
        self._glow = _check_int(glow, "glow", 0)
        self._glow_color = (
            None if glow_color is None else _rgba(glow_color, None)[:3]
        )
        self._max_cache = _check_int(max_cache, "max_cache", 1)
        self._pad = self._thickness + self._glow + 2
        self._cache: dict[
            Hashable,
            tuple[Surface, Surface | None, Surface],
        ] = {}
        self._scratch: dict[tuple[int, int], Surface] = {}

    @property
    def color(self) -> tuple[int, int, int]:
        """Rim color as RGB."""
        return self._color

    @color.setter
    def color(
        self,
        value: tuple[int, int, int] | tuple[int, int, int, int] | str,
    ) -> None:
        rgba = _rgba(value, None)
        self._color = (rgba[0], rgba[1], rgba[2])
        if isinstance(value, pygame.Color) or (
            isinstance(value, (tuple, list)) and len(value) == 4
        ):
            self._alpha = rgba[3]
        self.clear_cache()

    @property
    def alpha(self) -> int:
        """Alpha applied to the rim and glow."""
        return self._alpha

    @alpha.setter
    def alpha(self, value: int) -> None:
        _check_int(value, "alpha", 0)
        if value > 255:
            raise ValueError(f"alpha must be <= 255, got {value!r}")
        self._alpha = value
        self.clear_cache()

    @property
    def thickness(self) -> int:
        """Rim width in pixels."""
        return self._thickness

    @thickness.setter
    def thickness(self, value: int) -> None:
        self._thickness = _check_int(value, "thickness", 1)
        self._pad = self._thickness + self._glow + 2
        self.clear_cache()

    @property
    def glow(self) -> int:
        """Glow blur radius in pixels; ``0`` disables the glow."""
        return self._glow

    @glow.setter
    def glow(self, value: int) -> None:
        self._glow = _check_int(value, "glow", 0)
        self._pad = self._thickness + self._glow + 2
        self.clear_cache()

    @property
    def glow_color(self) -> tuple[int, int, int] | None:
        """Glow color as RGB, or ``None`` to use :attr:`color`."""
        return self._glow_color

    @glow_color.setter
    def glow_color(
        self,
        value: tuple[int, int, int] | tuple[int, int, int, int] | str | None,
    ) -> None:
        self._glow_color = None if value is None else _rgba(value, None)[:3]
        self.clear_cache()

    @property
    def max_cache(self) -> int:
        """Maximum number of cached sprite outlines."""
        return self._max_cache

    def __len__(self) -> int:
        return len(self._cache)

    def clear_cache(self) -> None:
        """Forget every cached outline."""
        self._cache.clear()
        self._scratch.clear()

    def _scratch_surface(self, size: tuple[int, int]) -> Surface:
        surface = self._scratch.get(size)
        if surface is None:
            if len(self._scratch) >= 4:
                self._scratch.pop(next(iter(self._scratch)))
            surface = Surface(size, pygame.SRCALPHA)
            self._scratch[size] = surface
        return surface

    def _entry(
        self,
        sprite: Surface,
        key: Hashable | None,
    ) -> tuple[Surface, Surface | None, Surface]:
        cache_key = (id(sprite), key, sprite.get_size())
        entry = self._cache.get(cache_key)
        if entry is not None:
            self._cache[cache_key] = self._cache.pop(cache_key)
            return entry

        rim, glow = _build_layers(
            sprite,
            self._color,
            self._thickness,
            self._glow,
            self._glow_color,
            self._alpha,
        )
        if len(self._cache) >= self._max_cache:
            self._cache.pop(next(iter(self._cache)))
        entry = (rim, glow, sprite)
        self._cache[cache_key] = entry
        return entry

    def surface(self, sprite: Surface, *, key: Hashable | None = None) -> Surface:
        """
        Return the cached rim surface for ``sprite``.

        The surface is padded by ``thickness + glow + 2`` pixels on each
        side. Do not mutate it; it is shared with subsequent draws.
        """
        return self._entry(sprite, key)[0]

    def glow_surface(
        self,
        sprite: Surface,
        *,
        key: Hashable | None = None,
    ) -> Surface | None:
        """Return the cached glow surface for ``sprite``, or ``None``."""
        return self._entry(sprite, key)[1]

    def draw(
        self,
        target: Surface,
        sprite: Surface,
        x: float,
        y: float,
        *,
        center: bool = True,
        key: Hashable | None = None,
        blend: int = 0,
        glow_blend: int = pygame.BLEND_RGBA_ADD,
        alpha: int | None = None,
    ) -> pygame.Rect:
        """
        Draw the outline for ``sprite`` at ``(x, y)``.

        Args:
            target: destination surface
            sprite: sprite whose silhouette is outlined
            x: sprite center x, or sprite left edge when ``center`` is false
            y: sprite center y, or sprite top edge when ``center`` is false
            center: align the outline to the sprite center instead of its
                top-left corner
            key: extra cache discriminator for a surface reused across
                animation frames. The sprite identity is always part of
                the cache key.
            blend: blend flags for the rim
            glow_blend: blend flags for the glow
            alpha: optional alpha override for this draw only

        Returns:
            The destination rectangle used by the outline.
        """
        rim, glow, _ = self._entry(sprite, key)
        rect = rim.get_rect()
        if center:
            rect.center = (round(x), round(y))
        else:
            rect.topleft = (round(x) - self._pad, round(y) - self._pad)

        if alpha is not None:
            _check_int(alpha, "alpha", 0)
            if alpha > 255:
                raise ValueError(f"alpha must be <= 255, got {alpha!r}")

        old_rim = rim.get_alpha()
        if alpha is not None:
            rim.set_alpha(alpha)
        try:
            if glow is not None:
                if glow_blend in _ADDITIVE_BLENDS:
                    draw_alpha = 255 if alpha is None else alpha
                    rgb = (self._alpha * draw_alpha) // 255
                    if rgb > 0:
                        if rgb >= 255 and (
                            glow_blend == pygame.BLEND_RGB_ADD
                            or draw_alpha >= 255
                        ):
                            target.blit(glow, rect, special_flags=glow_blend)
                        else:
                            scratch = self._scratch_surface(glow.get_size())
                            scratch.fill((0, 0, 0, 0))
                            scratch.blit(glow, (0, 0))
                            alpha_scale = (
                                255
                                if glow_blend == pygame.BLEND_RGB_ADD
                                else draw_alpha
                            )
                            scratch.fill(
                                (rgb, rgb, rgb, alpha_scale),
                                special_flags=pygame.BLEND_RGBA_MULT,
                            )
                            target.blit(
                                scratch,
                                rect,
                                special_flags=glow_blend,
                            )
                else:
                    old_glow = glow.get_alpha()
                    if alpha is not None:
                        glow.set_alpha(alpha)
                    try:
                        target.blit(glow, rect, special_flags=glow_blend)
                    finally:
                        glow.set_alpha(old_glow)
            target.blit(rim, rect, special_flags=blend)
        finally:
            rim.set_alpha(old_rim)
        return rect
