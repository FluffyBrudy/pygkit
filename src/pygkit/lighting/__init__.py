"""
pygkit lighting - generic 2D lighting for games.

A light map pipeline (ambient darkness + additive light sprites + multiply
the scene) with game-agnostic lights, optional rect occlusion, visible
wall-face reveal, and persistent fog-of-war memory. Straight imports, no
game wiring::

    from pygkit.lighting import LightMap, PointLight, tile_rects

    lightmap = LightMap((800, 600), scale=0.5, explored_dim=0.35)
    lightmap.set_ambient((20, 25, 40), 0.15)
    lightmap.set_occluders(tile_rects((32, 32), solid_cells))

    torch = PointLight(radius=140, color=(255, 190, 120))
    torch.set_flicker(frequency=8.0, amplitude=0.2)

    while running:
        lightmap.clear()
        torch.render(lightmap, torch_x, torch_y)
        lightmap.reveal(player_x, player_y, 96)
        lightmap.apply(scene)
"""

from .blend import (
    FOG_DIM,
    LIGHT_ADD,
    LIGHT_REMEMBER,
    RGB_ADD,
    RGB_MAX,
    RGB_MIN,
    RGB_MULT,
    RGB_SUB,
    RGBA_ADD,
    RGBA_MAX,
    RGBA_MIN,
    RGBA_MULT,
    RGBA_SUB,
    SCENE_MULT,
)
from .group import LightGroup
from .lightmap import LightMap
from .lights import DynamicLight, PointLight, Spotlight
from .occlusion import tile_rects
from .sprites import (
    clear_sprite_cache,
    dynamic_glow_sprite,
    glow_sprite,
    spotlight_sprite,
)

__all__ = [
    "LightMap",
    "PointLight",
    "Spotlight",
    "DynamicLight",
    "LightGroup",
    "tile_rects",
    "glow_sprite",
    "spotlight_sprite",
    "dynamic_glow_sprite",
    "clear_sprite_cache",
    "RGB_ADD",
    "RGB_SUB",
    "RGB_MULT",
    "RGB_MIN",
    "RGB_MAX",
    "RGBA_ADD",
    "RGBA_SUB",
    "RGBA_MULT",
    "RGBA_MIN",
    "RGBA_MAX",
    "LIGHT_ADD",
    "LIGHT_REMEMBER",
    "FOG_DIM",
    "SCENE_MULT",
]
