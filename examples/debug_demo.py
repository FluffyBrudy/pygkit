"""Debug overlay demo: queued shapes, lazy watches, coalesced logs.

Controls:
  SPACE  spawn a critter
  E      raise a caught demo error
  F3     toggle the HUD
  F4     toggle the log panel
  F5     toggle queued shapes
  Q      quit

All debug drawing is queued anywhere during the frame and flushed by the
single debug.render(screen) call right before display.flip().
"""

import math
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

from pygkit import Debug

W, H = 900, 540
WORLD_W = 1500


@dataclass
class Critter:
    x: float
    y: float
    radius: float
    speed: float
    hp: int


class View:
    def __init__(self) -> None:
        self.offset = (0.0, 0.0)


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("pygkit debug demo")
    clock = pygame.time.Clock()
    rng = random.Random(7)

    debug = Debug(
        file=Path(__file__).with_suffix(".log"),
        file_format="logfmt",
        coalesce="session",
        level="debug",
        console=False,
        hud_visible=True,
        log_visible=True,
        log_tail=6,
    )
    debug.install_excepthook()

    view = View()
    debug.set_camera(view)

    hero_x = WORLD_W / 2
    hero_hp = 10
    critters = [
        Critter(
            x=rng.uniform(120, WORLD_W - 120),
            y=rng.uniform(150, H - 100),
            radius=rng.uniform(8, 18),
            speed=rng.uniform(-35, 35),
            hp=3,
        )
        for _ in range(5)
    ]

    running = True
    elapsed = 0.0
    wave = 1
    ticks = 0

    debug.watch("game/hero", lambda: f"x={hero_x:.0f} hp={hero_hp}")
    debug.watch("game/critters", lambda: len(critters))
    debug.watch("game/clock", lambda: f"{elapsed:.1f}s")
    debug.watch("controls", "SPACE spawn | E raise | F3/F4/F5 | Q quit")
    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)
        elapsed += dt
        ticks += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_q, pygame.K_ESCAPE):
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                critters.append(
                    Critter(
                        x=hero_x + rng.uniform(-120, 120),
                        y=rng.uniform(140, H - 100),
                        radius=rng.uniform(8, 18),
                        speed=rng.uniform(-35, 35),
                        hp=3,
                    )
                )
                debug.info("spawned critter, total=%d", len(critters))
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_e:
                with debug.catch("demo crash", reraise=False):
                    raise RuntimeError("intentional caught error")

            debug.handle_event(event)

        keys = pygame.key.get_pressed()
        move = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (
            keys[pygame.K_LEFT] or keys[pygame.K_a]
        )
        hero_x = min(max(hero_x + move * 280 * dt, 40), WORLD_W - 40)
        view.offset = (hero_x - W / 2, 0.0)

        for critter in critters:
            critter.x += critter.speed * dt
            if critter.x < 60 or critter.x > WORLD_W - 60:
                critter.speed *= -1

        if ticks % 180 == 0:
            wave += 1
            debug.event("wave.started", level="info", key="wave", wave=wave)

        debug.event(
            "hero.tick",
            level="debug",
            key="hero.tick",
            x=round(hero_x, 1),
            hp=hero_hp,
        )

        screen.fill((14, 17, 26))
        for x in range(0, WORLD_W, 100):
            screen_x = int(x - view.offset[0])
            if -2 <= screen_x <= W + 2:
                pygame.draw.line(screen, (24, 29, 42), (screen_x, 0), (screen_x, H), 1)

        hero_screen = (int(hero_x - view.offset[0]), H // 2)
        for critter in critters:
            screen_x = int(critter.x - view.offset[0])
            screen_y = int(critter.y)
            pygame.draw.circle(
                screen,
                (70, 150, 200),
                (screen_x, screen_y),
                int(critter.radius),
            )

        pygame.draw.circle(screen, (235, 190, 90), hero_screen, 14)
        pygame.draw.circle(screen, (255, 235, 180), hero_screen, 7)

        for critter in critters:
            debug.rect(
                (critter.x - critter.radius, critter.y - critter.radius,
                 critter.radius * 2, critter.radius * 2),
                (90, 220, 255),
                width=1,
                space="world",
            )
        debug.rect((hero_x - 20, H // 2 - 20, 40, 40), (255, 90, 90), width=2, space="world")
        debug.rect((hero_x - 12, H // 2 - 12, 24, 24), (120, 255, 150), width=1, space="world")
        debug.point((hero_x, H // 2), (255, 240, 120), size=6, space="world")
        debug.label(
            (hero_x + 22, H // 2 - 22),
            lambda: f"hp {hero_hp}",
            (255, 240, 180),
            space="world",
        )
        debug.circle(
            (hero_x, H // 2),
            28 + math.sin(elapsed * 3.0) * 3,
            (255, 200, 90),
            width=1,
            space="world",
        )

        debug.render(screen)
        pygame.display.flip()

    debug.close()
    pygame.quit()


if __name__ == "__main__":
    main()
