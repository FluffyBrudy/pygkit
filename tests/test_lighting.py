"""Tests for pygkit.lighting - light map pipeline and lights."""

import math
import time

import pygame
import pytest

from pygkit.lighting import (
    DynamicLight,
    LightGroup,
    LightMap,
    PointLight,
    Spotlight,
    clear_sprite_cache,
    dynamic_glow_sprite,
    glow_sprite,
    spotlight_sprite,
    tile_rects,
)
from pygkit.lighting.blend import (
    RGB_ADD,
    RGB_MAX,
    RGB_MIN,
    RGB_MULT,
    RGB_SUB,
    RGBA_MIN,
    RGBA_MULT,
)
from pygkit.lighting.occlusion import shadow_polygon


def _solid(size, color):
    surf = pygame.Surface(size)
    surf.fill(color)
    return surf


def _inside_polygon(points, point):
    if not points or len(points) < 3:
        return False
    sign = None
    for index, start in enumerate(points):
        end = points[(index + 1) % len(points)]
        cross = (
            (end[0] - start[0]) * (point[1] - start[1])
            - (end[1] - start[1]) * (point[0] - start[0])
        )
        if abs(cross) < 1e-9:
            continue
        side = cross > 0
        if sign is None:
            sign = side
        elif side != sign:
            return False
    return True


# ---------------------------------------------------------------- sprites


def test_glow_sprite_center_brighter_than_edge():
    sprite = glow_sprite(radius=32)
    w = sprite.get_width()
    center = sprite.get_at((w // 2, w // 2))
    edge = sprite.get_at((w - 2, w // 2))
    assert center.r > 200
    assert edge.r < 50


def test_glow_sprite_shared_cache_and_clear():
    a = glow_sprite(radius=16)
    b = glow_sprite(radius=16)
    assert a is b
    clear_sprite_cache()
    c = glow_sprite(radius=16)
    assert c is not a


def test_spotlight_sprite_is_cone_shaped():
    sprite = spotlight_sprite(radius=64, cone=0.5, softness=0.1)
    w = sprite.get_width()
    cx = cy = w // 2
    # inside the cone, right of center: bright
    inside = sprite.get_at((cx + 30, cy))
    # far outside the cone, straight above center: dark
    outside = sprite.get_at((cx, cy - 30))
    assert inside.r > outside.r + 100


# --------------------------------------------------------------- lightmap


def test_ambient_mult_darkens_scene():
    scene = _solid((100, 100), (200, 200, 200))
    lm = LightMap((100, 100), scale=0.5)
    lm.set_ambient((255, 255, 255), 0.5)  # half-brightness ambient
    lm.clear()
    lm.apply(scene, blend=RGBA_MULT)
    assert scene.get_at((50, 50))[:3] == (100, 100, 100)  # 200 * 127 / 255 (SDL rounds)


def test_light_reveals_lit_area():
    scene = _solid((120, 120), (200, 200, 200))
    lm = LightMap((120, 120), scale=0.5)
    lm.clear()  # ambient black: only the light is visible
    light = PointLight(radius=30, color=(255, 255, 255), intensity=1.0)
    light.render(lm, 60, 60)
    lm.apply(scene, blend=RGBA_MULT)
    assert scene.get_at((60, 60)).r > 150  # lit center
    assert scene.get_at((5, 5)).r < 50  # unlit corner stays dark


def test_apply_mutates_and_returns_surface():
    scene = _solid((64, 64), (128, 128, 128))
    lm = LightMap((64, 64), scale=0.5)
    lm.clear()
    result = lm.apply(scene)
    assert result is scene


def test_sub_blend_darkens():
    scene = _solid((64, 64), (200, 200, 200))
    lm = LightMap((64, 64), scale=0.5)
    lm.set_ambient((255, 255, 255), 1.0)  # full-brightness light map
    lm.clear()
    lm.apply(scene, blend=RGB_SUB)
    assert scene.get_at((32, 32))[:3] == (0, 0, 0)


def test_max_blend_keeps_brightest():
    scene = _solid((64, 64), (50, 50, 50))
    lm = LightMap((64, 64), scale=0.5)
    lm.set_ambient((255, 255, 255), 1.0)
    lm.clear()
    lm.apply(scene, blend=RGB_MAX)
    assert scene.get_at((32, 32))[:3] == (255, 255, 255)


def test_add_blend_brightens():
    scene = _solid((64, 64), (100, 100, 100))
    lm = LightMap((64, 64), scale=0.5)
    lm.set_ambient((100, 100, 100), 1.0)
    lm.clear()
    lm.apply(scene, blend=RGB_ADD)
    assert scene.get_at((32, 32)).r == 200


def test_pixelated_apply_uses_nearest():
    scene = _solid((64, 64), (100, 100, 100))
    lm = LightMap((64, 64), scale=0.5, pixelated=True)
    lm.clear()
    # hard edge: left half of the light layer bright, right half black
    lm._lights.fill((255, 255, 255, 255), pygame.Rect(0, 0, 16, 32))
    lm.apply(scene)
    # nearest scaling keeps the edge pixel-exact (smoothscale would gray it)
    assert scene.get_at((31, 0))[:3] == (100, 100, 100)
    assert scene.get_at((32, 0))[:3] == (0, 0, 0)


def test_set_scale_resizes_lightmap():
    lm = LightMap((100, 100), scale=0.5)
    assert lm.lightmap_size == (50, 50)
    lm.set_scale(0.25)
    assert lm.lightmap_size == (25, 25)


def test_add_sprite_custom_position_and_blend():
    lm = LightMap((100, 100), scale=1.0)
    lm.clear()
    sprite = glow_sprite(radius=10)
    lm.add_sprite(sprite, 50, 50, blend=RGB_ADD)
    # sprite was centered at (50, 50) in a 100x100 light map
    assert lm._lights.get_at((50, 50)).r > 200


# ----------------------------------------------------------------- lights


def test_point_light_owns_private_sprite():
    a = PointLight(radius=24)
    b = PointLight(radius=24)
    assert a.sprite() is not b.sprite()


def test_point_light_flicker_bounded_and_deterministic_off():
    light = PointLight(radius=24)
    assert light.modulation() == 1.0  # no flicker configured
    light.set_flicker(frequency=8.0, amplitude=0.2, jitter=0.0)
    for _ in range(200):
        light.advance(1 / 60)
        assert 0.0 <= light.modulation() <= 1.0


def test_spotlight_direction_points_down_at_pi_over_2():
    light = Spotlight(radius=32, cone=0.5, softness=0.1)
    light.set_direction(math.pi / 2)  # down on screen
    sprite = light.sprite()
    rect = sprite.get_rect()
    center = rect.center
    below = sprite.get_at((center[0], center[1] + 12))
    above = sprite.get_at((center[0], center[1] - 12))
    assert below.r > above.r + 100


def test_spotlight_rotation_cache():
    light = Spotlight(radius=32)
    light.set_direction(0.5)
    a = light.sprite()
    light.set_direction(0.5)
    b = light.sprite()
    assert a is b  # same angle bucket, cached


def test_spotlight_buckets_share_rotations():
    light = Spotlight(radius=32, rotation_step=4.0)
    light.set_direction(0.0)
    s0 = light.sprite()
    light.set_direction(0.02)  # 1.1 deg, same 4-deg bucket
    assert light.sprite() is s0


# ---------------------------------------------------------- dynamic light


def _tostring(surf):
    return pygame.image.tobytes(surf, "RGBA")


def test_dynamic_sprite_deterministic():
    a = dynamic_glow_sprite(radius=32, wind=(1.0, 0.5), seed=5)
    b = dynamic_glow_sprite(radius=32, wind=(1.0, 0.5), seed=5)
    assert _tostring(a) == _tostring(b)


def test_dynamic_sprite_wind_changes_shape():
    still = dynamic_glow_sprite(radius=32, wind=(0.0, 0.0), seed=1)
    blown = dynamic_glow_sprite(radius=32, wind=(2.0, 0.0), seed=1)
    assert _tostring(still) != _tostring(blown)


def test_dynamic_sprite_anisotropic():
    sprite = dynamic_glow_sprite(radius=48, wind=(40.0, 0.0), seed=0)
    cx = cy = 48
    windward = sprite.get_at((cx - 24, cy))  # against the wind
    leeward = sprite.get_at((cx + 24, cy))  # downwind
    perp = sprite.get_at((cx, cy - 24))
    # hot core shifts against the wind: upwind side brighter at same distance
    assert windward.r > leeward.r
    # glow elongates downwind: brighter along the axis than across it
    assert leeward.r > perp.r


def test_dynamic_light_bucket_caching():
    lm = LightMap((200, 200), scale=0.5)
    light = DynamicLight(radius=60)
    light.render(lm, 100, 100)
    first = light._sprite
    # sub-threshold wind stays in the no-wind bucket
    light.set_wind(2.0, 0.0)
    light.render(lm, 100, 100)
    assert light._sprite is first
    # strong wind crosses into a new bucket -> rebake
    light.set_wind(30.0, 0.0)
    light.render(lm, 100, 100)
    assert light._sprite is not first
    # same bucket again -> cached
    light.render(lm, 100, 100)
    second = light._sprite
    light.set_wind(30.0, 1.0)  # tiny perpendicular tilt, same bucket
    light.render(lm, 100, 100)
    assert light._sprite is second


def test_dynamic_sprite_matches_lightmap_scale():
    lm = LightMap((200, 200), scale=0.25)
    light = DynamicLight(radius=120)
    light.render(lm, 100, 100)
    assert light._sprite.get_size() == (60, 60)  # 2 * round(120 * 0.25)


def test_dynamic_light_rebakes_when_scale_changes():
    lm = LightMap((200, 200), scale=0.25)
    light = DynamicLight(radius=120)
    light.render(lm, 100, 100)
    assert light._sprite.get_size() == (60, 60)
    lm.set_scale(0.5)  # light map resized -> cached sprite is stale
    light.render(lm, 100, 100)
    assert light._sprite.get_size() == (120, 120)  # 2 * round(120 * 0.5)
    light.render(lm, 100, 100)  # same scale again -> cached
    first = light._sprite
    light.render(lm, 100, 100)
    assert light._sprite is first


def test_regen_interval_forces_rebake():
    lm = LightMap((100, 100), scale=0.5)
    light = DynamicLight(radius=30)
    light.set_regen_interval(2)
    light.render(lm, 50, 50)
    a = light._sprite
    light.render(lm, 50, 50)  # 2nd render: interval due -> rebake
    b = light._sprite
    assert b is not a
    light.render(lm, 50, 50)  # 3rd render: not due -> cached
    assert light._sprite is b


def test_set_direction_matches_vector():
    lm = LightMap((100, 100), scale=0.5)
    a = DynamicLight(radius=40)
    a.set_direction(30, 0.8)  # compass degrees: 0 right, 90 down, 270 up
    b = DynamicLight(radius=40)
    # strength 0..1 is normalized to radius * 0.6 px/frame (full range)
    mag = 0.8 * max(1.0, 40 * 0.6)
    b.set_wind(math.cos(math.radians(30)) * mag, math.sin(math.radians(30)) * mag)
    a.render(lm, 50, 50)
    b.render(lm, 50, 50)
    assert _tostring(a._sprite) == _tostring(b._sprite)


def test_direction_compass_up_is_negative_y():
    lm = LightMap((100, 100), scale=0.5)
    up = DynamicLight(radius=40)
    up.set_direction(270, 0.8)  # 270 = up in screen coords
    assert abs(up.wind[0]) < 1e-9
    assert up.wind[1] < 0


def test_dynamic_regen_perf_budget():
    # generous bound: nominal cost is ~5-20 ms, but CI machines vary a lot
    t0 = time.perf_counter()
    for _ in range(10):
        dynamic_glow_sprite(radius=30, wind=(1.0, 0.5))
    elapsed = time.perf_counter() - t0
    assert elapsed < 1.0  # still catches pathological regressions


def test_mutating_radius_rebuilds_sprite():
    light = PointLight(radius=40)
    before = light.sprite()
    light.radius = 80
    after = light.sprite()
    assert before is not after
    assert after.get_width() == 160


def test_mutating_spotlight_cone_clears_rotation_cache():
    light = Spotlight(radius=60)
    light.set_direction(0.5)
    light.sprite()
    assert len(light._rotations) > 0
    light.cone = 0.9
    assert light._rotations == {}


def test_dynamic_sprite_needs_lightmap():
    with pytest.raises(ValueError):
        DynamicLight(radius=60).sprite(None)


def test_lightmap_rejects_bad_scale():
    for bad in (0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            LightMap((64, 48), scale=bad)


def test_sprite_peek_does_not_advance_interval():
    lm = LightMap((100, 100), scale=0.5)
    light = DynamicLight(radius=30)
    light.set_regen_interval(3)
    light.render(lm, 50, 50)
    light.render(lm, 50, 50)
    before = light._frames
    light.sprite(lm)
    light.sprite(lm)
    assert light._frames == before


def test_hidden_render_still_counts_interval():
    lm = LightMap((100, 100), scale=0.5)
    light = DynamicLight(radius=30, intensity=0.0)
    light.set_regen_interval(2)
    light.render(lm, 50, 50)
    before = light._frames
    light.render(lm, 50, 50)
    assert light._frames == before + 1


def test_same_frame_peeks_bake_once():
    lm = LightMap((200, 200), scale=0.5)
    light = DynamicLight(radius=60)
    light.set_wind(30.0, 5.0)
    light.set_regen_interval(2)
    light.render(lm, 100, 100)
    light.render(lm, 100, 100)
    bakes = light._regen_counter
    first = light.sprite(lm)
    assert light.sprite(lm) is first
    assert light.sprite(lm) is first
    assert light._regen_counter == bakes


# ------------------------------------------------------------ scale fixes


def test_light_scene_radius_is_scale_independent():
    spans = []
    for scale in (0.25, 0.5, 1.0):
        scene = _solid((200, 200), (255, 255, 255))
        lm = LightMap((200, 200), scale=scale)
        lm.clear()
        PointLight(
            radius=40, color=(255, 255, 255), intensity=1.0
        ).render(lm, 100, 100)
        lm.apply(scene)
        xs = [x for x in range(200) if scene.get_at((x, 100)).r > 8]
        spans.append(xs[-1] - xs[0] + 1 if xs else 0)
    assert all(70 <= span <= 90 for span in spans)


def test_spotlight_rotation_cache_is_bounded():
    light = Spotlight(radius=64, rotation_step=4.0, max_rotations=8)
    for index in range(200):
        light.set_direction(index * 0.03)
        light.sprite()
    assert len(light._rotations) <= 8


def test_spotlight_zero_rotation_step_follows_direction():
    light = Spotlight(radius=40, cone=0.5, softness=0.1, rotation_step=0.0)
    light.set_direction(math.pi / 2)
    sprite = light.sprite()
    center = sprite.get_rect().center
    below = sprite.get_at((center[0], center[1] + 12))
    above = sprite.get_at((center[0], center[1] - 12))
    assert below.r > above.r + 100


def test_spotlight_scratch_does_not_ghost_previous_cone():
    lm = LightMap((120, 120), scale=1.0)
    light = Spotlight(
        radius=40,
        cone=0.8,
        softness=0.0,
        intensity=0.5,
        rotation_step=0.0,
    )
    lm.clear()
    light.render(lm, 60, 60)
    assert lm._lights.get_at((95, 75)).r > 0

    lm.clear()
    light.cone = 0.1
    light.render(lm, 60, 60)
    assert lm._lights.get_at((95, 75)).r == 0


def test_flicker_modulation_is_stable_with_jitter():
    first = PointLight(radius=24)
    first.set_flicker(frequency=8.0, amplitude=0.2, jitter=0.05, seed=3.0)
    second = PointLight(radius=24)
    second.set_flicker(frequency=8.0, amplitude=0.2, jitter=0.05, seed=9.0)

    differences = []
    for _ in range(12):
        first.advance(0.05)
        second.advance(0.05)
        value = first.modulation()
        assert value == first.modulation()
        differences.append(abs(value - second.modulation()))
    assert any(difference > 1e-6 for difference in differences)


def test_offscreen_light_is_culled():
    lm = LightMap((64, 64), scale=0.5)
    lm.clear()
    PointLight(radius=20).render(lm, -100, -100)
    assert lm._lights.get_at((0, 0))[:3] == (0, 0, 0)


# --------------------------------------------------------- ambient layers


def test_ambient_is_not_in_light_layer():
    lm = LightMap((64, 64), scale=0.5)
    lm.set_ambient((255, 255, 255), 1.0)
    lm.clear()
    assert lm._lights.get_at((16, 16))[:3] == (0, 0, 0)


def test_negative_light_preserves_ambient():
    scene = _solid((64, 64), (200, 200, 200))
    lm = LightMap((64, 64), scale=0.5)
    lm.set_ambient((255, 255, 255), 0.5)
    lm.clear()
    PointLight(
        radius=30, color=(255, 255, 255), intensity=1.0
    ).render(lm, 32, 32, blend=RGB_SUB)
    lm.apply(scene)
    assert scene.get_at((32, 32)).r == 100


# --------------------------------------------------------------- occlusion


def test_occluder_blocks_light_behind_wall():
    scene = _solid((120, 120), (255, 255, 255))
    lm = LightMap((120, 120), scale=1.0)
    lm.clear()
    lm.set_occluders([pygame.Rect(50, 0, 10, 120)])
    PointLight(
        radius=60, color=(255, 255, 255), intensity=1.0
    ).render(lm, 30, 60)
    lm.apply(scene)
    assert scene.get_at((40, 60)).r > 50
    assert scene.get_at((80, 60)).r == 0


def test_occluder_does_not_darken_ambient():
    scene = _solid((120, 120), (200, 200, 200))
    lm = LightMap((120, 120), scale=1.0)
    lm.set_ambient((255, 255, 255), 0.5)
    lm.clear()
    lm.set_occluders([pygame.Rect(50, 0, 10, 120)])
    lm.apply(scene)
    assert scene.get_at((80, 60)).r == 100


def test_set_occluders_accepts_a_single_rect():
    lm = LightMap((120, 120), scale=1.0)
    lm.set_occluders(pygame.Rect(50, 0, 10, 120))
    assert lm.occluders == (pygame.Rect(50, 0, 10, 120),)


def test_set_occluders_keeps_previous_state_when_iteration_fails():
    lm = LightMap((120, 120), scale=1.0)
    original = pygame.Rect(50, 0, 10, 120)
    lm.set_occluders([original])
    lm._nearby_occluders(pygame.Rect(0, 0, 120, 120))
    index = lm._occluder_index

    def broken():
        yield pygame.Rect(10, 10, 10, 10)
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        lm.set_occluders(broken())

    assert lm.occluders == (original,)
    assert lm._occluder_index is index


def test_global_shadow_toggle():
    scene = _solid((120, 120), (255, 255, 255))
    lm = LightMap((120, 120), scale=1.0)
    lm.clear()
    lm.set_occluders([pygame.Rect(50, 0, 10, 120)])
    lm.shadows = False
    PointLight(
        radius=60, color=(255, 255, 255), intensity=1.0
    ).render(lm, 30, 60)
    lm.apply(scene)
    assert scene.get_at((80, 60)).r > 0


def test_shadow_polygon_extends_past_far_corners():
    center = (50.0, 50.0)
    rect = pygame.Rect(70, -300, 10, 360)
    polygon = shadow_polygon(rect, center, 200.0)
    assert polygon is not None

    corner = (80.0, -300.0)
    dx, dy = corner[0] - center[0], corner[1] - center[1]
    length = math.hypot(dx, dy)
    point = (
        corner[0] + dx / length * 100.0,
        corner[1] + dy / length * 100.0,
    )

    surface = pygame.Surface((400, 1200), pygame.SRCALPHA)
    pygame.draw.polygon(
        surface,
        (255, 255, 255, 255),
        [(round(x + 100), round(y + 500)) for x, y in polygon],
    )
    assert surface.get_at((round(point[0] + 100), round(point[1] + 500))).a


def test_shadow_polygon_covers_wide_wall_center():
    rect = pygame.Rect(600, 0, 10, 800)
    polygon = shadow_polygon(rect, (590.0, 400.0), 242.0)

    assert polygon is not None
    assert _inside_polygon(polygon, (630.0, 400.0))


def test_add_sprite_rejects_mult_and_min_with_shadows():
    lm = LightMap((100, 100), scale=1.0)
    lm.set_occluders([pygame.Rect(50, 0, 10, 100)])
    sprite = _solid((100, 100), (255, 255, 255))

    for blend in (RGB_MULT, RGBA_MULT, RGB_MIN, RGBA_MIN):
        with pytest.raises(ValueError):
            lm.add_sprite(
                sprite,
                30,
                50,
                blend=blend,
                lightmap_coords=True,
            )
        lm.add_sprite(
            sprite,
            30,
            50,
            blend=blend,
            lightmap_coords=True,
            shadows=False,
        )


def test_occluder_shadow_is_scale_independent():
    behind = []
    for scale in (0.5, 1.0):
        scene = _solid((120, 120), (255, 255, 255))
        lm = LightMap((120, 120), scale=scale)
        lm.clear()
        lm.set_occluders([pygame.Rect(50, 0, 10, 120)])
        PointLight(
            radius=60, color=(255, 255, 255), intensity=1.0
        ).render(lm, 30, 60)
        lm.apply(scene)
        behind.append(scene.get_at((80, 60)).r)
    assert behind == [0, 0]


def test_tile_rects_merge_and_origin():
    cells = [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)]
    assert tile_rects((10, 10), cells, origin=(5, 7)) == [
        pygame.Rect(5, 7, 30, 20)
    ]


def test_tile_rects_can_skip_merging():
    rects = tile_rects(10, [(0, 0), (1, 0), (0, 1)], merge=False)
    assert len(rects) == 3
    assert pygame.Rect(0, 0, 10, 10) in rects


# ------------------------------------------------------------- fog of war


def test_fog_remembers_explored_and_resets():
    scene = _solid((100, 100), (255, 255, 255))
    lm = LightMap((100, 100), scale=0.5, explored_dim=0.5)
    lm.clear()
    PointLight(
        radius=20, color=(255, 255, 255), intensity=1.0
    ).render(lm, 30, 50)
    lm.apply(scene)
    assert scene.get_at((30, 50)).r > 0

    lm.clear()
    remembered = _solid((100, 100), (255, 255, 255))
    lm.apply(remembered)
    assert remembered.get_at((30, 50)).r > 0
    assert remembered.get_at((80, 20)).r == 0

    lm.reset_explored()
    cleared = _solid((100, 100), (255, 255, 255))
    lm.apply(cleared)
    assert cleared.get_at((30, 50)).r == 0


def test_fog_excludes_ambient_from_memory():
    lm = LightMap((100, 100), scale=0.5, explored_dim=0.5)
    lm.set_ambient((255, 255, 255), 0.5)
    lm.clear()
    PointLight(
        radius=20, color=(255, 255, 255), intensity=1.0
    ).render(lm, 30, 50)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene)

    lm.clear()
    lm.set_ambient((0, 0, 0), 0.0)
    remembered = _solid((100, 100), (255, 255, 255))
    lm.apply(remembered)
    assert remembered.get_at((30, 50)).r > 0
    assert remembered.get_at((80, 20)).r == 0


def test_fog_remembers_light_color_channels():
    lm = LightMap((100, 100), scale=0.5, explored_dim=1.0)
    lm.clear()
    PointLight(
        radius=20, color=(255, 0, 0), intensity=1.0
    ).render(lm, 50, 50)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene)

    lm.clear()
    remembered = _solid((100, 100), (255, 255, 255))
    lm.apply(remembered)
    color = remembered.get_at((50, 50))
    assert color.r > 0
    assert color.g == 0
    assert color.b == 0


def test_fog_memory_respects_occluders():
    lm = LightMap((120, 120), scale=1.0, explored_dim=1.0)
    lm.clear()
    lm.set_occluders([pygame.Rect(50, 0, 10, 120)])
    PointLight(
        radius=60, color=(255, 255, 255), intensity=1.0
    ).render(lm, 30, 60)
    scene = _solid((120, 120), (255, 255, 255))
    lm.apply(scene)

    lm.clear()
    lm.clear_occluders()
    remembered = _solid((120, 120), (255, 255, 255))
    lm.apply(remembered)
    assert remembered.get_at((40, 60)).r > 0
    assert remembered.get_at((80, 60)).r == 0


def test_fog_can_apply_without_remembering():
    lm = LightMap((100, 100), scale=0.5, explored_dim=0.5)
    lm.clear()
    PointLight(
        radius=20, color=(255, 255, 255), intensity=1.0
    ).render(lm, 50, 50)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene, remember=False)

    lm.clear()
    remembered = _solid((100, 100), (255, 255, 255))
    lm.apply(remembered)
    assert remembered.get_at((50, 50)).r == 0


def test_fog_survives_scale_change():
    lm = LightMap((100, 100), scale=0.5, explored_dim=1.0)
    lm.clear()
    PointLight(
        radius=20, color=(255, 255, 255), intensity=1.0
    ).render(lm, 50, 50)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene)

    lm.set_scale(0.25)
    lm.clear()
    remembered = _solid((100, 100), (255, 255, 255))
    lm.apply(remembered)
    assert remembered.get_at((50, 50)).r > 0


# --------------------------------------------------------- fog clearance


def test_reveal_persists_without_lights():
    lm = LightMap((100, 100), scale=0.5, explored_dim=1.0)
    lm.reveal(50, 50, 20)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((50, 50)).r > 0

    lm.clear()
    remembered = _solid((100, 100), (255, 255, 255))
    lm.apply(remembered)
    assert remembered.get_at((50, 50)).r > 0
    assert remembered.get_at((10, 10)).r == 0


def test_reveal_is_blocked_by_occluder():
    lm = LightMap((120, 120), scale=1.0, explored_dim=1.0)
    lm.set_occluders([pygame.Rect(50, 0, 10, 120)])
    lm.reveal(30, 60, 60)
    scene = _solid((120, 120), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((40, 60)).r > 50
    assert scene.get_at((80, 60)).r == 0


def test_reveal_can_ignore_walls():
    lm = LightMap((120, 120), scale=1.0, explored_dim=1.0)
    lm.set_occluders([pygame.Rect(50, 0, 10, 120)])
    lm.reveal(30, 60, 60, walls=False)
    scene = _solid((120, 120), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((80, 60)).r > 0


def test_reveal_is_scale_independent():
    results = []
    for scale in (0.5, 1.0):
        lm = LightMap((120, 120), scale=scale, explored_dim=1.0)
        lm.set_occluders([pygame.Rect(50, 0, 10, 120)])
        lm.reveal(30, 60, 60)
        scene = _solid((120, 120), (255, 255, 255))
        lm.apply(scene)
        results.append(
            (scene.get_at((40, 60)).r > 0, scene.get_at((80, 60)).r == 0)
        )
    assert all(front and behind for front, behind in results)


def test_reveal_noop_without_fog():
    lm = LightMap((100, 100), scale=0.5)
    lm.reveal(50, 50, 20)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((50, 50)).r == 0


def test_reveal_only_brightens_current_when_requested():
    lm = LightMap((100, 100), scale=0.5, explored_dim=1.0)
    lm.reveal(50, 50, 20)
    assert lm._lights.get_at((25, 25))[:3] == (0, 0, 0)
    lm.reveal(50, 50, 20, current=True)
    assert lm._lights.get_at((25, 25)).r > 0


def test_reveal_rejects_non_positive_radius():
    lm = LightMap((100, 100), scale=0.5, explored_dim=1.0)
    with pytest.raises(ValueError):
        lm.reveal(50, 50, 0)


def test_reveal_is_not_dimmed_by_explored_dim():
    lm = LightMap((100, 100), scale=0.5, explored_dim=0.35)
    lm.reveal(50, 50, 20)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((50, 50)).r == 255


def test_reveal_preserves_original_scene_color():
    base = (40, 80, 120)
    scene = _solid((100, 100), base)
    lm = LightMap((100, 100), scale=0.5, explored_dim=0.35)
    lm.reveal(50, 50, 20)
    lm.apply(scene)
    assert scene.get_at((50, 50))[:3] == base


def test_reveal_survives_scale_change():
    lm = LightMap((100, 100), scale=0.5, explored_dim=0.35)
    lm.reveal(50, 50, 20)
    lm.set_scale(0.25)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((50, 50)).r > 0


def test_clearance_and_light_memory_have_separate_brightness():
    lm = LightMap((120, 120), scale=1.0, explored_dim=0.5)
    lm.clear()
    PointLight(
        radius=20, color=(255, 255, 255), intensity=1.0
    ).render(lm, 30, 60)
    lm.reveal(90, 60, 20)
    scene = _solid((120, 120), (255, 255, 255))
    lm.apply(scene)

    lm.clear()
    remembered = _solid((120, 120), (255, 255, 255))
    lm.apply(remembered)
    assert 0 < remembered.get_at((30, 60)).r < 255
    assert remembered.get_at((90, 60)).r == 255


def test_clear_clearance_keeps_light_memory():
    lm = LightMap((120, 120), scale=1.0, explored_dim=0.5)
    lm.clear()
    PointLight(
        radius=20, color=(255, 255, 255), intensity=1.0
    ).render(lm, 30, 60)
    lm.reveal(90, 60, 20)
    scene = _solid((120, 120), (255, 255, 255))
    lm.apply(scene)

    lm.clear()
    lm.clear_clearance()
    remembered = _solid((120, 120), (255, 255, 255))
    lm.apply(remembered)
    assert 0 < remembered.get_at((30, 60)).r < 255
    assert remembered.get_at((90, 60)).r == 0


# ------------------------------------------------------------ wall reveal


def test_wall_reveal_defaults_to_true():
    assert LightMap((10, 10)).wall_reveal is True


def test_wall_reveal_lights_the_wall_face():
    lm = LightMap((120, 120), scale=1.0)
    lm.set_occluders([pygame.Rect(60, 0, 10, 120)])
    lm.clear()
    PointLight(
        radius=60, color=(255, 255, 255), intensity=1.0
    ).render(lm, 40, 60)
    scene = _solid((120, 120), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((65, 60)).r > 0
    assert scene.get_at((85, 60)).r == 0


def test_wall_reveal_can_be_disabled():
    lm = LightMap((120, 120), scale=1.0, wall_reveal=False)
    lm.set_occluders([pygame.Rect(60, 0, 10, 120)])
    lm.clear()
    PointLight(
        radius=60, color=(255, 255, 255), intensity=1.0
    ).render(lm, 40, 60)
    scene = _solid((120, 120), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((55, 60)).r > 0
    assert scene.get_at((65, 60)).r == 0


def test_wall_reveal_keeps_walls_behind_walls_dark():
    lm = LightMap((140, 140), scale=1.0)
    lm.set_occluders(
        [
            pygame.Rect(60, 0, 10, 140),
            pygame.Rect(85, 0, 10, 140),
        ]
    )
    lm.clear()
    PointLight(
        radius=80, color=(255, 255, 255), intensity=1.0
    ).render(lm, 40, 70)
    scene = _solid((140, 140), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((65, 70)).r > 0
    assert scene.get_at((90, 70)).r == 0
    assert scene.get_at((110, 70)).r == 0


def test_wall_reveal_leaves_portions_hidden_by_other_walls_dark():
    lm = LightMap((100, 100), scale=1.0)
    lm.set_occluders(
        [
            pygame.Rect(20, 9, 40, 8),
            pygame.Rect(33, 27, 13, 44),
        ]
    )
    lm.clear()
    PointLight(
        radius=60, color=(255, 255, 255), intensity=1.0
    ).render(lm, 50, 50)
    scene = _solid((100, 100), (255, 255, 255))
    lm.apply(scene)

    assert scene.get_at((55, 13)).r > 0
    assert scene.get_at((25, 13)).r == 0


def test_wall_reveal_property_toggles_lights():
    lm = LightMap((120, 120), scale=1.0)
    lm.set_occluders([pygame.Rect(60, 0, 10, 120)])
    light = PointLight(radius=60, color=(255, 255, 255), intensity=1.0)

    lm.clear()
    light.render(lm, 40, 60)
    assert lm._lights.get_at((65, 60)).r > 0

    lm.wall_reveal = False
    lm.clear()
    light.render(lm, 40, 60)
    assert lm._lights.get_at((65, 60)).r == 0


def test_reveal_wall_reveal_override():
    lm = LightMap((140, 140), scale=1.0, explored_dim=1.0)
    lm.set_occluders([pygame.Rect(60, 0, 10, 140)])

    lm.reveal(40, 70, 80, wall_reveal=False)
    scene = _solid((140, 140), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((50, 70)).r > 0
    assert scene.get_at((65, 70)).r == 0
    assert scene.get_at((85, 70)).r == 0

    lm.clear_clearance()
    lm.reveal(40, 70, 80, wall_reveal=True)
    revealed = _solid((140, 140), (255, 255, 255))
    lm.apply(revealed)
    assert revealed.get_at((65, 70)).r > 0
    assert revealed.get_at((85, 70)).r == 0


def test_reveal_uses_global_wall_reveal():
    lm = LightMap(
        (140, 140),
        scale=1.0,
        explored_dim=1.0,
        wall_reveal=False,
    )
    lm.set_occluders([pygame.Rect(60, 0, 10, 140)])

    lm.reveal(40, 70, 80)
    scene = _solid((140, 140), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((65, 70)).r == 0

    lm.wall_reveal = True
    lm.clear_clearance()
    lm.reveal(40, 70, 80)
    revealed = _solid((140, 140), (255, 255, 255))
    lm.apply(revealed)
    assert revealed.get_at((65, 70)).r > 0


@pytest.mark.parametrize("scale", [0.5, 1.0])
def test_wall_reveal_is_scale_independent(scale):
    lm = LightMap((120, 120), scale=scale)
    lm.set_occluders([pygame.Rect(60, 0, 10, 120)])
    lm.clear()
    PointLight(
        radius=60, color=(255, 255, 255), intensity=1.0
    ).render(lm, 40, 60)
    scene = _solid((120, 120), (255, 255, 255))
    lm.apply(scene)
    assert scene.get_at((65, 60)).r > 0
    assert scene.get_at((85, 60)).r == 0


def test_wall_reveal_negative_light_mask_path():
    lm = LightMap((120, 120), scale=1.0)
    lm.set_occluders([pygame.Rect(60, 0, 10, 120)])
    lm._lights.fill((200, 200, 200, 255))
    PointLight(
        radius=60, color=(255, 255, 255), intensity=1.0
    ).render(lm, 40, 60, blend=RGB_SUB)
    assert lm._lights.get_at((65, 60)).r < lm._lights.get_at((85, 60)).r


# ------------------------------------------------------------- transitions


def test_fade_to_reaches_target():
    light = PointLight(radius=20)
    light.fade_to(0.0, duration=0.2)
    light.advance(0.1)
    assert 0.0 < light.intensity < 1.0
    light.advance(0.2)
    assert light.intensity == 0.0
    assert "intensity" not in light._tweens


def test_zero_duration_transition_applies_immediately():
    light = PointLight(radius=20)
    light.fade_to(0.25, duration=0)
    assert light.intensity == 0.25


def test_radius_and_color_transitions_reach_target():
    light = PointLight(radius=20, color=(255, 0, 0))
    light.radius_to(40, duration=0.2)
    light.color_to((0, 0, 255), duration=0.2)
    for _ in range(6):
        light.advance(0.05)
    assert light.radius == 40
    assert light.color == (0, 0, 255)
    assert not light._tweens


def test_wobble_offset_is_bounded_and_stable():
    light = PointLight(radius=20)
    light.set_wobble(amplitude=3.0, frequency=1.0, seed=1.0)
    light.advance(0.123)
    first = light.wobble_offset()
    second = light.wobble_offset()
    assert first == second
    assert abs(first[0]) <= 3.0001
    assert abs(first[1]) <= 3.0001


def test_light_group_updates_and_renders():
    lm = LightMap((100, 100), scale=0.5)
    lm.clear()
    light = PointLight(radius=30, color=(255, 255, 255), intensity=1.0)
    group = LightGroup((light, 50, 50))
    group.update(0.1)
    group.render(lm)
    assert lm._lights.get_at((25, 25)).r > 0


def test_light_group_advances_shared_light_once():
    light = PointLight(radius=20, intensity=1.0)
    group = LightGroup()
    group.add(light, 10, 10)
    group.add(light, 20, 20)
    light.fade_to(0.0, duration=1.0)

    group.update(0.25)

    assert light.intensity > 0.8


def test_light_group_position_provider():
    lm = LightMap((100, 100), scale=0.5)
    lm.clear()
    light = PointLight(radius=30, color=(255, 255, 255), intensity=1.0)
    position = [20, 20]
    group = LightGroup()
    group.add_provider(light, lambda: (position[0], position[1]))
    group.render(lm)
    assert lm._lights.get_at((10, 10)).r > 0


def test_light_group_add_accepts_tuple_or_provider():
    light = PointLight(radius=20)
    other = PointLight(radius=20)
    group = LightGroup()
    group.add(light, (12, 34))
    group.add(other, lambda: (56, 78))
    assert len(group) == 2
    assert light in group
    assert other in group


def test_light_group_add_and_remove():
    light = PointLight(radius=20)
    group = LightGroup()
    group.add(light, 10, 10)
    assert light in group
    assert len(group) == 1
    group.set_position(light, 20, 20)
    group.remove(light)
    assert len(group) == 0
