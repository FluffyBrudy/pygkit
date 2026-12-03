"""
pygkit effects - small, cache-friendly visual effects.

Currently provides sprite silhouette outlines built from the alpha mask:
a crisp rim plus an optional blurred glow. Outlines follow holes and
disconnected parts, unlike a single :meth:`pygame.mask.Mask.outline`
contour.
"""

from .outline import SpriteOutline, outline_points, outline_surface

__all__ = ["SpriteOutline", "outline_surface", "outline_points"]
