"""Tests for pygkit.effects - sprite outline generation and caching."""

import pygame
import pytest

from pygkit.effects import SpriteOutline, outline_points, outline_surface


def _circle(size=32, hole=False):
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(
        surface,
        (255, 255, 255, 255),
        (size // 2, size // 2),
        size // 2 - 2,
    )
    if hole:
        pygame.draw.circle(
            surface,
            (0, 0, 0, 0),
            (size // 2, size // 2),
            size // 6,
        )
    return surface


def _two_circles():
    surface = pygame.Surface((64, 32), pygame.SRCALPHA)
    pygame.draw.circle(surface, (255, 255, 255, 255), (16, 16), 12)
    pygame.draw.circle(surface, (255, 255, 255, 255), (48, 16), 12)
    return surface


def _count(surface):
    return sum(
        1
        for y in range(surface.get_height())
        for x in range(surface.get_width())
        if surface.get_at((x, y)).a
    )


def test_outline_surface_has_padding_and_transparent_interior():
    sprite = _circle(32)
    rim = outline_surface(sprite, color=(255, 0, 0), thickness=2)
    assert rim.get_size() == (40, 40)
    assert rim.get_at((20, 20)).a == 0
    assert _count(rim) > 0

    for y in range(rim.get_height()):
        for x in range(rim.get_width()):
            pixel = rim.get_at((x, y))
            if pixel.a:
                assert pixel[:3] == (255, 0, 0)
                return
    pytest.fail("outline surface contains no visible pixels")


@pytest.mark.parametrize("thickness", [1, 2])
def test_outline_surface_covers_all_sides(thickness):
    rim = outline_surface(_circle(32), thickness=thickness)

    def has_pixels(x0, x1, y0, y1):
        return any(
            rim.get_at((x, y)).a
            for y in range(y0, y1)
            for x in range(x0, x1)
        )

    assert has_pixels(15, 23, 2, 9)
    assert has_pixels(15, 23, 29, 36)
    assert has_pixels(2, 9, 15, 23)
    assert has_pixels(29, 36, 15, 23)


def test_outline_surface_includes_holes():
    solid = outline_surface(_circle(32), thickness=1)
    ring = outline_surface(_circle(32, hole=True), thickness=1)
    assert _count(ring) > _count(solid)


def test_outline_surface_includes_disconnected_components():
    sprite = _two_circles()
    rim = outline_surface(sprite, thickness=1)
    left = any(
        rim.get_at((x, y)).a
        for y in range(rim.get_height())
        for x in range(rim.get_width() // 2)
    )
    right = any(
        rim.get_at((x, y)).a
        for y in range(rim.get_height())
        for x in range(rim.get_width() // 2, rim.get_width())
    )
    assert left and right


def test_outline_surface_applies_color_and_alpha():
    rim = outline_surface(
        _circle(32),
        color=(10, 20, 30),
        thickness=1,
        alpha=128,
    )
    for y in range(rim.get_height()):
        for x in range(rim.get_width()):
            pixel = rim.get_at((x, y))
            if pixel.a:
                assert pixel[:3] == (10, 20, 30)
                assert pixel.a == 128
                return
    pytest.fail("outline surface contains no visible pixels")


def test_outline_surface_glow_expands_and_adds_pixels():
    plain = outline_surface(_circle(32), thickness=1)
    glow = outline_surface(_circle(32), thickness=1, glow=3)
    assert glow.get_size() == (44, 44)
    assert _count(glow) > _count(plain)


def test_outline_surface_rejects_invalid_arguments():
    sprite = _circle(16)
    with pytest.raises(ValueError):
        outline_surface(sprite, thickness=0)
    with pytest.raises(ValueError):
        outline_surface(sprite, glow=-1)
    with pytest.raises(ValueError):
        outline_surface(sprite, alpha=256)
    with pytest.raises(ValueError):
        outline_surface(sprite, color="not-a-color")


def test_sprite_outline_caches_and_invalidates():
    outline = SpriteOutline((255, 0, 0), thickness=1)
    sprite = _circle(32)

    first = outline.surface(sprite)
    second = outline.surface(sprite)
    assert first is second
    assert len(outline) == 1

    outline.color = (0, 255, 0)
    third = outline.surface(sprite)
    assert third is not first
    assert len(outline) == 1

    outline.clear_cache()
    assert len(outline) == 0


def test_sprite_outline_key_separates_frames():
    outline = SpriteOutline(thickness=1)
    sprite = _circle(32)
    first = outline.surface(sprite, key=0)
    second = outline.surface(sprite, key=1)
    assert first is not second
    assert len(outline) == 2


def test_sprite_outline_key_does_not_collide_across_sprites():
    outline = SpriteOutline(thickness=1)
    first = outline.surface(_circle(16), key=0)
    second = outline.surface(_circle(24), key=0)
    assert first is not second
    assert len(outline) == 2


def test_sprite_outline_cache_limit():
    outline = SpriteOutline(thickness=1, max_cache=1)
    outline.surface(_circle(16))
    outline.surface(_circle(24))
    assert len(outline) == 1


def test_sprite_outline_draw_alignment():
    outline = SpriteOutline(thickness=1)
    sprite = _circle(16)
    target = pygame.Surface((64, 64), pygame.SRCALPHA)

    rect = outline.draw(target, sprite, 32, 32)
    assert rect.center == (32, 32)
    assert _count(target) > 0

    other = pygame.Surface((64, 64), pygame.SRCALPHA)
    rect = outline.draw(other, sprite, 10, 10, center=False)
    assert rect.topleft == (10 - 3, 10 - 3)


def test_sprite_outline_alpha_override_restores_surface():
    outline = SpriteOutline(thickness=1)
    sprite = _circle(16)
    target = pygame.Surface((64, 64), pygame.SRCALPHA)
    rim = outline.surface(sprite)
    before = rim.get_alpha()

    outline.draw(target, sprite, 32, 32, alpha=64)
    assert rim.get_alpha() == before


def test_sprite_outline_glow_respects_alpha():
    sprite = _circle(16)
    target = pygame.Surface((64, 64), pygame.SRCALPHA)
    target.fill((10, 10, 10, 255))
    before = pygame.image.tobytes(target, "RGB")

    invisible = SpriteOutline(
        (255, 0, 0),
        thickness=1,
        glow=3,
        alpha=0,
    )
    invisible.draw(target, sprite, 32, 32)
    assert pygame.image.tobytes(target, "RGB") == before

    outline = SpriteOutline((255, 0, 0), thickness=1, glow=3)
    outline.draw(target, sprite, 32, 32, alpha=0)
    assert pygame.image.tobytes(target, "RGB") == before

    half = target.copy()
    outline.draw(half, sprite, 32, 32, alpha=128)
    full = target.copy()
    outline.draw(full, sprite, 32, 32)

    def added(surface):
        return max(
            surface.get_at((x, y)).r - 10
            for y in range(64)
            for x in range(64)
        )

    assert 0 < added(half) < added(full)


def test_sprite_outline_glow_surface_is_not_mutated():
    outline = SpriteOutline((255, 0, 0), thickness=1, glow=3)
    sprite = _circle(16)
    glow = outline.glow_surface(sprite)
    assert glow is not None
    before = pygame.image.tobytes(glow, "RGBA")

    target = pygame.Surface((64, 64), pygame.SRCALPHA)
    outline.draw(target, sprite, 32, 32, alpha=64)

    assert pygame.image.tobytes(glow, "RGBA") == before


def test_sprite_outline_rejects_invalid_arguments():
    with pytest.raises(ValueError):
        SpriteOutline(thickness=0)
    with pytest.raises(ValueError):
        SpriteOutline(glow=-1)
    with pytest.raises(ValueError):
        SpriteOutline(max_cache=0)
    with pytest.raises(ValueError):
        SpriteOutline(alpha=256)


def test_outline_points_wraps_mask_outline():
    sprite = _circle(32)
    points = outline_points(sprite)
    assert points
    assert all(isinstance(x, int) and isinstance(y, int) for x, y in points)

    fewer = outline_points(sprite, every=2)
    assert 0 < len(fewer) < len(points)

    mask = pygame.mask.from_surface(sprite)
    assert outline_points(mask) == points


def test_outline_points_rejects_invalid_arguments():
    with pytest.raises(ValueError):
        outline_points(_circle(16), every=0)
    with pytest.raises(TypeError):
        outline_points(object())
