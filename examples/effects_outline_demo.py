"""
pygkit effects demo - cached sprite outlines, glows, and buff auras.

Move the mouse to guide a character through a dark room. The player has a
pulsing buff ring, powerups use rarity-colored glows, and a nearby chest
is outlined as an interaction hint. Outlines are generated once per
sprite and cached, so each frame costs only a rim blit and a glow blit.

Controls:
  Mouse   move the character
  O       toggle outlines
  L       toggle the light map
  E       toggle emissive outlines (draw after lighting) or lit outlines
  F       toggle fog of war
  X       reset explored fog
  Esc/Q   quit

Run headless for a smoke test::

    python effects_outline_demo.py --frames 240 --save outlines.png
"""

import argparse
import math
import os

import pygame

from pygkit.effects import SpriteOutline
from pygkit.lighting import LightMap, PointLight, tile_rects

W, H = 896, 640
TILE = 32
COLS, ROWS = W // TILE, H // TILE
PLAYER_SPEED = 520.0
PLAYER_RADIUS = 10
EXPLORED_DIM = 0.35
CLEARANCE_RADIUS = 108


def build_room() -> set[tuple[int, int]]:
    """Return solid cells: border, a few interior walls, and pillars."""
    walls: set[tuple[int, int]] = set()
    for x in range(COLS):
        walls.add((x, 0))
        walls.add((x, ROWS - 1))
    for y in range(ROWS):
        walls.add((0, y))
        walls.add((COLS - 1, y))

    for y in range(4, 12):
        walls.add((8, y))
    for x in range(8, 15):
        walls.add((x, 11))
    for y in range(14, 18):
        walls.add((20, y))
    for x in range(18, 24):
        walls.add((x, 14))

    for cell in ((5, 15), (13, 6), (24, 6), (15, 17), (26, 12)):
        walls.add(cell)
    return walls


def build_background(walls: set[tuple[int, int]]) -> pygame.Surface:
    """Draw the static floor and wall tiles once."""
    background = pygame.Surface((W, H))
    background.fill((10, 10, 16))
    palette = (
        (90, 70, 56),
        (84, 78, 62),
        (58, 72, 86),
        (64, 80, 64),
        (86, 62, 70),
    )

    for cy in range(ROWS):
        for cx in range(COLS):
            if (cx, cy) in walls:
                continue
            rect = pygame.Rect(cx * TILE, cy * TILE, TILE, TILE)
            base = palette[(cx * 7 + cy * 13) % len(palette)]
            delta = ((cx * 11 + cy * 5) % 5 - 2) * 3
            base = tuple(max(0, min(255, c + delta)) for c in base)
            pygame.draw.rect(background, base, rect)
            pygame.draw.rect(
                background,
                (
                    max(0, base[0] - 18),
                    max(0, base[1] - 18),
                    max(0, base[2] - 14),
                ),
                rect,
                1,
            )

    for cx, cy in walls:
        rect = pygame.Rect(cx * TILE, cy * TILE, TILE, TILE)
        pygame.draw.rect(background, (44, 40, 48), rect)
        pygame.draw.rect(background, (68, 62, 74), rect, 2)
        pygame.draw.line(
            background,
            (34, 30, 38),
            (rect.left, rect.centery),
            (rect.right, rect.centery),
            1,
        )
    return background


def build_player_sprite() -> pygame.Surface:
    sprite = pygame.Surface((40, 48), pygame.SRCALPHA)
    pygame.draw.rect(sprite, (210, 180, 140), (12, 18, 16, 22))
    pygame.draw.circle(sprite, (240, 210, 170), (20, 12), 8)
    pygame.draw.rect(sprite, (160, 120, 90), (6, 22, 5, 12))
    pygame.draw.rect(sprite, (160, 120, 90), (29, 22, 5, 12))
    pygame.draw.rect(sprite, (90, 70, 60), (14, 40, 5, 6))
    pygame.draw.rect(sprite, (90, 70, 60), (21, 40, 5, 6))
    return sprite


def build_gem_sprite(color: tuple[int, int, int], size: int = 22) -> pygame.Surface:
    sprite = pygame.Surface((size, size), pygame.SRCALPHA)
    half = size // 2
    pygame.draw.polygon(
        sprite,
        color,
        [(half, 1), (size - 2, half), (half, size - 2), (2, half)],
    )
    pygame.draw.polygon(
        sprite,
        tuple(min(255, c + 50) for c in color),
        [(half, 4), (half + 5, half), (half, half + 2), (half - 5, half)],
    )
    return sprite


def build_chest_sprite() -> pygame.Surface:
    sprite = pygame.Surface((36, 28), pygame.SRCALPHA)
    pygame.draw.rect(sprite, (110, 70, 40), (2, 8, 32, 18))
    pygame.draw.rect(sprite, (140, 90, 50), (2, 2, 32, 10))
    pygame.draw.rect(sprite, (220, 180, 90), (2, 10, 32, 3))
    pygame.draw.rect(sprite, (220, 180, 90), (15, 8, 6, 8))
    pygame.draw.rect(sprite, (70, 45, 28), (2, 8, 32, 18), 2)
    return sprite


def draw_hud(
    screen: pygame.Surface,
    title_font: pygame.font.Font,
    font: pygame.font.Font,
    outlines: bool,
    lightmap_on: bool,
    emissive: bool,
    fog: bool,
    cached: int,
) -> None:
    panel = pygame.Surface((700, 132), pygame.SRCALPHA)
    panel.fill((8, 8, 14, 210))
    top = H - 144
    screen.blit(panel, (12, top))

    title = title_font.render("Sprite Outlines + Glow", True, (255, 230, 180))
    screen.blit(title, (26, top + 10))

    lines = (
        (
            f"O outlines: {'on' if outlines else 'off'}    "
            f"L lightmap: {'on' if lightmap_on else 'off'}    "
            f"E {'emissive' if emissive else 'lit'}",
            (150, 190, 220),
        ),
        (
            f"F fog: {'on' if fog else 'off'}    X reset    "
            f"Esc quit    cached outlines: {cached}",
            (150, 190, 220),
        ),
        (
            "Rim + glow are generated once per sprite; drawing is two blits.",
            (170, 200, 225),
        ),
    )
    y = top + 42
    for text, color in lines:
        screen.blit(font.render(text, True, color), (26, y))
        y += 24


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--frames",
        type=int,
        default=0,
        help="run N frames with a scripted mouse path, then quit",
    )
    parser.add_argument(
        "--save",
        default="",
        help="save the final frame to PATH (useful with --frames)",
    )
    args = parser.parse_args()

    if args.frames:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("pygkit outline effects demo")
    clock = pygame.time.Clock()
    title_font = pygame.font.Font(None, 28)
    font = pygame.font.Font(None, 20)

    walls = build_room()
    background = build_background(walls)
    player_sprite = build_player_sprite()
    chest_sprite = build_chest_sprite()

    gems = [
        ("rare", build_gem_sprite((80, 210, 255)), (210, 180)),
        ("epic", build_gem_sprite((235, 120, 255)), (700, 160)),
        ("legendary", build_gem_sprite((255, 200, 80)), (700, 480)),
    ]
    gem_outlines = {
        "rare": SpriteOutline(
            (80, 210, 255), thickness=1, glow=4, glow_color=(30, 120, 220)
        ),
        "epic": SpriteOutline(
            (235, 120, 255), thickness=1, glow=4, glow_color=(150, 40, 200)
        ),
        "legendary": SpriteOutline(
            (255, 200, 80), thickness=1, glow=5, glow_color=(230, 120, 20)
        ),
    }
    player_outline = SpriteOutline(
        (120, 220, 255),
        thickness=2,
        glow=5,
        glow_color=(50, 150, 255),
    )
    chest_outline = SpriteOutline(
        (255, 210, 120),
        thickness=1,
        glow=3,
        glow_color=(230, 150, 40),
    )

    lightmap = LightMap((W, H), scale=0.5, explored_dim=EXPLORED_DIM)
    lightmap.set_ambient((16, 18, 34), 0.14)
    lightmap.set_occluders(tile_rects(TILE, walls))
    lantern = PointLight(
        radius=230,
        color=(255, 205, 150),
        intensity=1.05,
    )
    lantern.set_flicker(frequency=6.0, amplitude=0.10, jitter=0.03, seed=2.4)

    scene = pygame.Surface((W, H))
    outlines = True
    lightmap_on = True
    emissive = True
    fog = True
    px, py = W * 0.5, H * 0.5
    last_mouse = (px, py)
    t = 0.0
    frame = 0
    running = True

    def blocked(x: float, y: float) -> bool:
        for ox, oy in (
            (-PLAYER_RADIUS, -PLAYER_RADIUS),
            (PLAYER_RADIUS, -PLAYER_RADIUS),
            (-PLAYER_RADIUS, PLAYER_RADIUS),
            (PLAYER_RADIUS, PLAYER_RADIUS),
        ):
            if (int((x + ox) // TILE), int((y + oy) // TILE)) in walls:
                return True
        return False

    def draw_outlines(surface: pygame.Surface, time_value: float) -> None:
        pulse = int(170 + 85 * (0.5 + 0.5 * math.sin(time_value * 3.2)))
        player_outline.draw(surface, player_sprite, px, py, alpha=pulse)

        for index, (name, sprite, (gx, gy)) in enumerate(gems):
            alpha = int(
                175
                + 80
                * (0.5 + 0.5 * math.sin(time_value * 2.6 + index * 1.7))
            )
            gem_outlines[name].draw(surface, sprite, gx, gy, alpha=alpha)

        chest_x, chest_y = 460, 420
        if math.hypot(px - chest_x, py - chest_y) < 110:
            chest_outline.draw(surface, chest_sprite, chest_x, chest_y)

    while running:
        dt = clock.tick(60) / 1000.0
        t += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_o:
                    outlines = not outlines
                elif event.key == pygame.K_l:
                    lightmap_on = not lightmap_on
                elif event.key == pygame.K_e:
                    emissive = not emissive
                elif event.key == pygame.K_f:
                    fog = not fog
                    lightmap.set_explored(EXPLORED_DIM if fog else None)
                elif event.key == pygame.K_x:
                    lightmap.reset_explored()

        if args.frames:
            mx = W * 0.5 + math.sin(t * 0.8) * 260
            my = H * 0.5 + math.sin(t * 1.3 + 0.6) * 160
        elif pygame.mouse.get_focused():
            last_mouse = pygame.mouse.get_pos()
            mx, my = last_mouse
        else:
            mx, my = last_mouse

        mx = max(0.0, min(W - 1.0, mx))
        my = max(0.0, min(H - 1.0, my))

        dx, dy = mx - px, my - py
        distance = math.hypot(dx, dy)
        if distance > 0.5:
            step = min(distance, PLAYER_SPEED * dt)
            nx = px + dx / distance * step
            ny = py + dy / distance * step
            if not blocked(nx, py):
                px = nx
            if not blocked(px, ny):
                py = ny

        scene.blit(background, (0, 0))
        for _, sprite, (gx, gy) in gems:
            scene.blit(sprite, sprite.get_rect(center=(gx, gy)))
        chest_x, chest_y = 460, 420
        scene.blit(chest_sprite, chest_sprite.get_rect(center=(chest_x, chest_y)))
        scene.blit(player_sprite, player_sprite.get_rect(center=(px, py)))

        if not emissive and outlines:
            draw_outlines(scene, t)

        if lightmap_on:
            lightmap.clear()
            lantern.advance(dt)
            lantern.render(lightmap, px, py)
            if fog:
                lightmap.reveal(px, py, CLEARANCE_RADIUS)
            lightmap.apply(scene)

        if emissive and outlines:
            draw_outlines(scene, t)

        screen.blit(scene, (0, 0))
        draw_hud(
            screen,
            title_font,
            font,
            outlines,
            lightmap_on,
            emissive,
            fog,
            len(player_outline)
            + len(chest_outline)
            + sum(len(o) for o in gem_outlines.values()),
        )
        pygame.display.flip()

        frame += 1
        if args.frames and frame >= args.frames:
            running = False

    if args.save:
        pygame.image.save(screen, args.save)

    pygame.quit()


if __name__ == "__main__":
    main()
