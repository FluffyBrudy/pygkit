"""
pygkit lighting demo - fog of war and clearance.

Move the mouse to explore a dark stone room. The lantern lights the area
around the cursor, while clearance permanently reveals visited tiles at
their original brightness.

Controls:
  Mouse   move the explorer
  F       toggle clearance (compare dim light memory with bright clearance)
  L       toggle lantern
  X       reset explored fog and clearance
  Esc/Q   quit

Run headless for a smoke test::

    python lighting_fog_demo.py --frames 240 --save fog.png
"""

import argparse
import math
import os

import pygame

from pygkit.lighting import LightMap, PointLight, tile_rects

W, H = 800, 640
TILE = 32
COLS, ROWS = W // TILE, H // TILE
EXPLORED_DIM = 0.35
CLEARANCE_RADIUS = 110
LANTERN_RADIUS = 180
PLAYER_RADIUS = 8
PLAYER_SPEED = 620.0


def build_room() -> set[tuple[int, int]]:
    """Return the solid tile cells: border, interior walls, and pillars."""
    walls: set[tuple[int, int]] = set()

    for x in range(COLS):
        walls.add((x, 0))
        walls.add((x, ROWS - 1))
    for y in range(ROWS):
        walls.add((0, y))
        walls.add((COLS - 1, y))

    for x in range(4, 10):
        walls.add((x, 5))
    for y in range(8, 14):
        walls.add((17, y))
    for x in range(8, 14):
        walls.add((x, 14))
    for y in range(10, 14):
        walls.add((20, y))

    for cell in ((6, 10), (12, 7), (20, 5), (5, 16), (20, 16)):
        walls.add(cell)

    return walls


def build_background(walls: set[tuple[int, int]]) -> pygame.Surface:
    """Draw the static floor and wall tiles once."""
    bg = pygame.Surface((W, H))
    bg.fill((12, 12, 18))

    palette = (
        (94, 70, 54),
        (88, 80, 60),
        (62, 74, 86),
        (68, 82, 64),
        (86, 64, 72),
    )

    for cy in range(ROWS):
        for cx in range(COLS):
            if (cx, cy) in walls:
                continue

            rect = pygame.Rect(cx * TILE, cy * TILE, TILE, TILE)
            base = palette[(cx * 7 + cy * 13) % len(palette)]
            delta = ((cx * 11 + cy * 5) % 5 - 2) * 3
            base = tuple(max(0, min(255, channel + delta)) for channel in base)

            pygame.draw.rect(bg, base, rect)
            pygame.draw.rect(
                bg,
                (
                    max(0, base[0] - 18),
                    max(0, base[1] - 18),
                    max(0, base[2] - 14),
                ),
                rect,
                1,
            )
            if (cx * 13 + cy * 17) % 11 == 0:
                pygame.draw.circle(
                    bg,
                    (
                        max(0, base[0] - 22),
                        max(0, base[1] - 22),
                        max(0, base[2] - 18),
                    ),
                    rect.center,
                    3,
                )

    rug = pygame.Rect(9 * TILE, 8 * TILE, 6 * TILE, 5 * TILE)
    pygame.draw.rect(bg, (88, 46, 54), rug)
    pygame.draw.rect(bg, (126, 72, 68), rug, 3)
    pygame.draw.rect(bg, (66, 34, 42), rug.inflate(-10, -10), 1)

    for cx, cy in walls:
        rect = pygame.Rect(cx * TILE, cy * TILE, TILE, TILE)
        pygame.draw.rect(bg, (44, 40, 48), rect)
        pygame.draw.rect(bg, (68, 62, 74), rect, 2)
        pygame.draw.line(
            bg,
            (34, 30, 38),
            (rect.left, rect.centery),
            (rect.right, rect.centery),
            1,
        )
        pygame.draw.line(
            bg,
            (84, 78, 92),
            (rect.left + 2, rect.top + 2),
            (rect.right - 2, rect.top + 2),
            1,
        )

    return bg


def draw_hud(
    screen: pygame.Surface,
    title_font: pygame.font.Font,
    font: pygame.font.Font,
    clearance: bool,
    lantern: bool,
) -> None:
    panel = pygame.Surface((560, 130), pygame.SRCALPHA)
    panel.fill((8, 8, 14, 200))
    screen.blit(panel, (12, 12))

    title = title_font.render("Fog of War + Clearance", True, (255, 230, 180))
    screen.blit(title, (26, 22))

    lines = (
        ("Move the mouse to explore the room.", (210, 220, 235)),
        (
            f"F clearance: {'on' if clearance else 'off'}    "
            f"L lantern: {'on' if lantern else 'off'}    "
            "X reset    Esc quit",
            (150, 190, 220),
        ),
        (
            "Dim trail = light memory    Bright trail = clearance",
            (150, 190, 220),
        ),
    )
    y = 54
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
    pygame.display.set_caption("pygkit fog + clearance demo")
    clock = pygame.time.Clock()
    title_font = pygame.font.Font(None, 28)
    font = pygame.font.Font(None, 20)

    walls = build_room()
    background = build_background(walls)

    lightmap = LightMap((W, H), scale=0.5, explored_dim=EXPLORED_DIM)
    lightmap.set_ambient((20, 24, 44), 0.12)
    lightmap.set_occluders(tile_rects(TILE, walls))

    lantern = PointLight(
        radius=LANTERN_RADIUS,
        color=(255, 196, 120),
        intensity=1.15,
    )
    lantern.set_flicker(frequency=7.0, amplitude=0.12, jitter=0.04, seed=1.7)

    scene = pygame.Surface((W, H))
    clearance = True
    lantern_on = True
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

    while running:
        dt = clock.tick(60) / 1000.0
        t += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_f:
                    clearance = not clearance
                    if not clearance:
                        lightmap.clear_clearance()
                elif event.key == pygame.K_l:
                    lantern_on = not lantern_on
                elif event.key == pygame.K_x:
                    lightmap.reset_explored()

        if args.frames:
            mx = W * 0.5 + math.sin(t * 0.9) * 240
            my = H * 0.5 + math.sin(t * 1.4 + 0.7) * 150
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
            ux, uy = dx / distance, dy / distance
            remaining = step
            while remaining > 0.0:
                chunk = min(remaining, TILE * 0.5)
                nx = px + ux * chunk
                ny = py + uy * chunk
                moved = False
                if not blocked(nx, py):
                    px = nx
                    moved = True
                if not blocked(px, ny):
                    py = ny
                    moved = True
                if not moved:
                    break
                remaining -= chunk

        scene.blit(background, (0, 0))

        lightmap.clear()
        if lantern_on:
            lantern.advance(dt)
            lantern.render(lightmap, px, py)
        if clearance:
            lightmap.reveal(px, py, CLEARANCE_RADIUS)
        lightmap.apply(scene)

        pygame.draw.circle(scene, (24, 22, 30), (int(px), int(py)), 10)
        pygame.draw.circle(scene, (255, 210, 140), (int(px), int(py)), 7)
        pygame.draw.circle(scene, (255, 250, 230), (int(px), int(py)), 3)

        screen.blit(scene, (0, 0))
        draw_hud(screen, title_font, font, clearance, lantern_on)
        pygame.display.flip()

        frame += 1
        if args.frames and frame >= args.frames:
            running = False

    if args.save:
        pygame.image.save(screen, args.save)

    pygame.quit()


if __name__ == "__main__":
    main()
