"""
pygkit lighting demo - wall reveal, shadows, and fog clearance.

Move the mouse to guide a lantern through a stone room. Walls touched by
the lantern or by the clearance brush are drawn on their visible face;
the space behind each wall remains shadowed. Press W to compare the
permissive wall reveal with the original fully dark wall footprint.

Controls:
  Mouse   move the explorer
  W       toggle wall reveal (compare lit wall faces with dark walls)
  F       toggle fog of war
  G       toggle clearance
  L       toggle lantern
  X       reset explored fog and clearance
  Esc/Q   quit

Run headless for a smoke test::

    python lighting_walls_demo.py --frames 240 --save walls.png
"""

import argparse
import math
import os

import pygame

from pygkit.lighting import LightMap, PointLight, tile_rects

W, H = 896, 640
TILE = 32
COLS, ROWS = W // TILE, H // TILE
EXPLORED_DIM = 0.35
CLEARANCE_RADIUS = 112
LANTERN_RADIUS = 196
PLAYER_RADIUS = 8
PLAYER_SPEED = 620.0


def build_room() -> set[tuple[int, int]]:
    """Return solid cells: border, thick walls, interior rooms, pillars."""
    walls: set[tuple[int, int]] = set()

    for x in range(COLS):
        walls.add((x, 0))
        walls.add((x, ROWS - 1))
    for y in range(ROWS):
        walls.add((0, y))
        walls.add((COLS - 1, y))

    # Thick block: its back rows stay dark even when the front face is lit.
    for y in range(5, 9):
        for x in range(4, 11):
            walls.add((x, y))

    # Vertical divider with a doorway.
    for y in range(2, 10):
        if y not in (7, 8):
            walls.add((15, y))

    # Horizontal divider with a doorway.
    for x in range(4, 13):
        if x not in (8, 9):
            walls.add((x, 13))

    # Small room in the upper right.
    for x in range(20, 26):
        walls.add((x, 3))
    for y in range(3, 9):
        walls.add((20, y))
    walls.discard((20, 7))
    walls.discard((20, 8))

    # Pillars.
    for cell in (
        (18, 11),
        (22, 11),
        (24, 14),
        (7, 17),
        (12, 17),
        (18, 17),
    ):
        walls.add(cell)

    return walls


def build_background(walls: set[tuple[int, int]]) -> pygame.Surface:
    """Draw the static floor and wall tiles once."""
    bg = pygame.Surface((W, H))
    bg.fill((10, 10, 16))

    palette = (
        (92, 70, 54),
        (86, 80, 62),
        (60, 74, 88),
        (66, 82, 64),
        (88, 64, 72),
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
    wall_reveal: bool,
    fog: bool,
    clearance: bool,
    lantern: bool,
) -> None:
    panel = pygame.Surface((620, 132), pygame.SRCALPHA)
    panel.fill((8, 8, 14, 210))
    top = H - 144
    screen.blit(panel, (12, top))

    title = title_font.render("Wall Reveal + Shadows", True, (255, 230, 180))
    screen.blit(title, (26, top + 10))

    lines = (
        ("Move the mouse to guide the lantern.", (210, 220, 235)),
        (
            f"W wall reveal: {'on' if wall_reveal else 'off'}    "
            f"F fog: {'on' if fog else 'off'}    "
            f"G clearance: {'on' if clearance else 'off'}",
            (150, 190, 220),
        ),
        (
            f"L lantern: {'on' if lantern else 'off'}    "
            "X reset    Esc quit",
            (150, 190, 220),
        ),
        (
            "Wall faces are lit; the space behind each wall stays dark.",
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
    pygame.display.set_caption("pygkit wall reveal demo")
    clock = pygame.time.Clock()
    title_font = pygame.font.Font(None, 28)
    font = pygame.font.Font(None, 20)

    walls = build_room()
    background = build_background(walls)

    lightmap = LightMap((W, H), scale=0.5, explored_dim=EXPLORED_DIM)
    lightmap.set_ambient((18, 22, 40), 0.12)
    # Keep one occluder per tile so a thick wall reveals its front row only;
    # merged rectangles would light the whole block at once.
    lightmap.set_occluders(tile_rects(TILE, walls, merge=False))

    lantern = PointLight(
        radius=LANTERN_RADIUS,
        color=(255, 198, 128),
        intensity=1.15,
    )
    lantern.set_flicker(frequency=7.0, amplitude=0.12, jitter=0.04, seed=1.7)

    scene = pygame.Surface((W, H))
    wall_reveal = True
    fog = True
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
                elif event.key == pygame.K_w:
                    wall_reveal = not wall_reveal
                    lightmap.wall_reveal = wall_reveal
                    lightmap.reset_explored()
                elif event.key == pygame.K_f:
                    fog = not fog
                    lightmap.set_explored(EXPLORED_DIM if fog else None)
                elif event.key == pygame.K_g:
                    clearance = not clearance
                    if not clearance:
                        lightmap.clear_clearance()
                elif event.key == pygame.K_l:
                    lantern_on = not lantern_on
                elif event.key == pygame.K_x:
                    lightmap.reset_explored()

        if args.frames:
            mx = W * 0.5 + math.sin(t * 0.9) * 280
            my = H * 0.5 + math.sin(t * 1.4 + 0.7) * 170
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
        if clearance and fog:
            lightmap.reveal(px, py, CLEARANCE_RADIUS)
        lightmap.apply(scene)

        pygame.draw.circle(scene, (24, 22, 30), (int(px), int(py)), 10)
        pygame.draw.circle(scene, (255, 210, 140), (int(px), int(py)), 7)
        pygame.draw.circle(scene, (255, 250, 230), (int(px), int(py)), 3)

        screen.blit(scene, (0, 0))
        draw_hud(
            screen,
            title_font,
            font,
            wall_reveal,
            fog,
            clearance,
            lantern_on,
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
