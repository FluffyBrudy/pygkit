"""
Rect-based occlusion helpers for the 2D lighting pipeline.

The lighting package does not know how a game represents collision. Walls are
supplied as scene-space ``pygame.Rect`` objects, which every collision system
can produce. :func:`tile_rects` is an optional adapter for tile grids: give it
a tile size and the solid cell coordinates and it returns merged rectangles.
"""

from __future__ import annotations

import math
from collections.abc import Iterable

import pygame

__all__ = ["tile_rects", "OccluderIndex", "shadow_polygon"]


def _tile_size(value: int | tuple[int, int]) -> tuple[int, int]:
    if isinstance(value, int) and not isinstance(value, bool):
        tw = th = value
    else:
        try:
            tw, th = value
        except (TypeError, ValueError):
            raise ValueError(
                f"tile_size must be an int or (width, height), got {value!r}"
            ) from None
    if not isinstance(tw, int) or isinstance(tw, bool) or tw < 1:
        raise ValueError(f"tile width must be an int >= 1, got {tw!r}")
    if not isinstance(th, int) or isinstance(th, bool) or th < 1:
        raise ValueError(f"tile height must be an int >= 1, got {th!r}")
    return tw, th


def tile_rects(
    tile_size: int | tuple[int, int],
    cells: Iterable[tuple[int, int]],
    origin: tuple[int, int] = (0, 0),
    merge: bool = True,
) -> list[pygame.Rect]:
    """
    Convert solid tile cells into scene-space rectangles.

    Args:
        tile_size: tile width/height in pixels, or one int for square tiles
        cells: iterable of ``(column, row)`` cell coordinates that are solid
        origin: scene-space pixel offset of cell ``(0, 0)``
        merge: merge adjacent cells into larger rectangles to reduce the
            occluder count

    Returns:
        Rectangles sorted top-to-bottom, left-to-right. Coordinates are
        scene-space; if the map is rendered at a scale, pass the scaled
        tile size and origin.
    """
    tw, th = _tile_size(tile_size)
    ox, oy = int(origin[0]), int(origin[1])
    solid = {(int(x), int(y)) for x, y in cells}

    if not solid:
        return []

    if not merge:
        return [
            pygame.Rect(ox + x * tw, oy + y * th, tw, th)
            for x, y in sorted(solid, key=lambda cell: (cell[1], cell[0]))
        ]

    rows: dict[int, list[int]] = {}
    for x, y in solid:
        rows.setdefault(y, []).append(x)

    runs: list[tuple[int, int, int]] = []
    for y, xs in rows.items():
        xs.sort()
        start = previous = xs[0]
        for x in xs[1:]:
            if x == previous + 1:
                previous = x
                continue
            runs.append((start, previous, y))
            start = previous = x
        runs.append((start, previous, y))

    groups: dict[tuple[int, int], list[int]] = {}
    for x0, x1, y in runs:
        groups.setdefault((x0, x1), []).append(y)

    rects: list[pygame.Rect] = []
    for (x0, x1), ys in groups.items():
        ys.sort()
        start = previous = ys[0]
        for y in ys[1:]:
            if y == previous + 1:
                previous = y
                continue
            rects.append(
                pygame.Rect(
                    ox + x0 * tw,
                    oy + start * th,
                    (x1 - x0 + 1) * tw,
                    (previous - start + 1) * th,
                )
            )
            start = previous = y
        rects.append(
            pygame.Rect(
                ox + x0 * tw,
                oy + start * th,
                (x1 - x0 + 1) * tw,
                (previous - start + 1) * th,
            )
        )

    rects.sort(key=lambda rect: (rect.top, rect.left))
    return rects


class OccluderIndex:
    """Uniform-grid index used to find occluders near a light quickly."""

    __slots__ = ("_rects", "_cell_size", "_grid")

    def __init__(
        self,
        rects: Iterable[pygame.Rect],
        cell_size: int = 128,
    ) -> None:
        self._rects = list(rects)
        self._cell_size = max(16, int(cell_size))
        self._grid: dict[tuple[int, int], list[int]] = {}
        cell = self._cell_size
        for index, rect in enumerate(self._rects):
            if rect.width <= 0 or rect.height <= 0:
                continue
            x0 = rect.left // cell
            x1 = (rect.right - 1) // cell
            y0 = rect.top // cell
            y1 = (rect.bottom - 1) // cell
            for cy in range(y0, y1 + 1):
                for cx in range(x0, x1 + 1):
                    self._grid.setdefault((cx, cy), []).append(index)

    def query(self, area: pygame.Rect) -> list[pygame.Rect]:
        """Return occluders whose rectangles intersect ``area``."""
        if not self._rects or area.width <= 0 or area.height <= 0:
            return []
        cell = self._cell_size
        x0 = area.left // cell
        x1 = (area.right - 1) // cell
        y0 = area.top // cell
        y1 = (area.bottom - 1) // cell
        found: set[int] = set()
        for cy in range(y0, y1 + 1):
            for cx in range(x0, x1 + 1):
                for index in self._grid.get((cx, cy), ()):
                    if index in found:
                        continue
                    if self._rects[index].colliderect(area):
                        found.add(index)
        return [self._rects[index] for index in found]


def _project(
    point: tuple[float, float],
    center: tuple[float, float],
    radius: float,
) -> tuple[float, float]:
    dx = point[0] - center[0]
    dy = point[1] - center[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return center
    scale = radius / length
    return center[0] + dx * scale, center[1] + dy * scale


def _convex_hull(
    points: Iterable[tuple[float, float]],
) -> list[tuple[float, float]]:
    unique = sorted(set(points))
    if len(unique) <= 2:
        return unique

    def cross(
        origin: tuple[float, float],
        a: tuple[float, float],
        b: tuple[float, float],
    ) -> float:
        return (a[0] - origin[0]) * (b[1] - origin[1]) - (
            a[1] - origin[1]
        ) * (b[0] - origin[0])

    lower: list[tuple[float, float]] = []
    for point in unique:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)

    upper: list[tuple[float, float]] = []
    for point in reversed(unique):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)

    return lower[:-1] + upper[:-1]


def shadow_polygon(
    rect: pygame.Rect,
    center: tuple[float, float],
    distance: float,
) -> list[tuple[float, float]] | None:
    """
    Project the shadow volume of ``rect`` away from ``center``.

    Every corner is projected to a common radius based on the farthest corner
    plus ``distance``. Bisector cap points keep the hull covering the shadow
    span even when adjacent corner rays are widely separated. Returns ``None``
    when the center is inside the rect, meaning the light is fully enclosed by
    that occluder. Coordinates use the same space as the inputs.
    """
    if rect.collidepoint(center):
        return None
    corners = [
        (rect.left, rect.top),
        (rect.right, rect.top),
        (rect.right, rect.bottom),
        (rect.left, rect.bottom),
    ]
    cx, cy = center
    lengths = [math.hypot(x - cx, y - cy) for x, y in corners]
    reach = max(lengths) + distance
    points = list(corners)
    points.extend(_project(corner, center, reach) for corner in corners)

    rays = []
    for (x, y), length in zip(corners, lengths):
        if length >= 1e-6:
            rays.append(((x - cx) / length, (y - cy) / length))
    for index, (ax, ay) in enumerate(rays):
        for bx, by in rays[index + 1 :]:
            mx, my = ax + bx, ay + by
            if math.hypot(mx, my) < 1e-6:
                continue
            points.append(_project((cx + mx, cy + my), center, reach * 2.0))
    return _convex_hull(points)
