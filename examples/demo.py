"""
pygkit Showcase — clean all-in-one demo combining audio, UI, transitions, and utils.

Needs: pygkit[all]
"""

import argparse
import math
import os
import random
from pathlib import Path

import pygame

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--frames", type=int, default=0, help="run N frames then quit")
parser.add_argument("--save", type=str, default="", help="save final frame PNG to PATH")
args = parser.parse_args()

if args.frames or args.save:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from pygkit.audio import SoundManager
from pygkit.transitions import (
    Crossfade,
    FadeFromBlack,
    FadeToBlack,
    TransitionRunner,
)
from pygkit.ui import CooldownOverlay, ProgressBarUI
from pygkit.utils import Timer
from pygkit.utils.text import outline, render_multiline, shadow

W, H = 640, 480

pygame.init()
pygame.mixer.init()
pygame.display.set_mode((W, H))
pygame.display.set_caption("pygkit Showcase")
font = pygame.font.Font(None, 26)
small = pygame.font.Font(None, 17)

clock = pygame.time.Clock()
running = True

ASSETS = Path(__file__).parent / "assets" / "sounds"


sm = SoundManager()
if ASSETS.exists():
    sm.add_sound(ASSETS / "Shoot.wav", "shoot", "sfx")
    sm.add_sound(ASSETS / "Powerup.wav", "powerup", "sfx")
    sm.add_sound(ASSETS / "Nextlevel.wav", "next_level", "main")

frame_count = 0


hp_bar = ProgressBarUI(width=300, height=18, style={"fg": (200, 60, 60), "bg": (50, 15, 15)})
mana_bar = ProgressBarUI(width=300, height=12, style={"fg": (60, 130, 230), "bg": (12, 25, 50)})
exp_bar = ProgressBarUI(width=300, height=10, style={"fg": (100, 210, 100), "bg": (15, 40, 15)})
hp_bar.set_progress(0.65)
mana_bar.set_progress(0.30)
exp_bar.set_progress(0.0)


dash_timer = Timer(3.0, start_finished=True)
shield_timer = Timer(5.0, start_finished=True)
dash_cd = CooldownOverlay(
    dash_timer, 40, overlay_color=(0, 0, 0, 80), style={"border": (80, 200, 255), "radius": 4}, border_width=2
)

shield_cd = CooldownOverlay(
    shield_timer, 40, overlay_color=(255, 255, 255, 80), style={"border": (255, 200, 60), "radius": 4}, border_width=2
)

runner = TransitionRunner(FadeToBlack(), FadeFromBlack())
scene_color = 0
transitioning = False


player_x, player_y = W // 2, H // 2
player_vx, player_vy = 0, 0
score = 0


particles = []


def add_particles(x, y, count=12):
    for _ in range(count):
        angle = random.uniform(0, math.tau)
        speed = 1 + 3
        particles.append(
            {
                "x": x,
                "y": y,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "life": 1.0,
            }
        )


if args.save:
    dash_timer.reset()
    add_particles(player_x, player_y)


while running:
    dt = 1 / 60 if args.frames else clock.tick(60) / 1000.0
    keys = pygame.key.get_pressed()

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q and not transitioning:
                running = False
            elif event.key == pygame.K_t and not transitioning:
                transitioning = True
                runner.start_out(0.5)
            elif event.key == pygame.K_d:
                dash_timer.reset()
                sm.play("powerup", "sfx")
                add_particles(player_x, player_y)
            elif event.key == pygame.K_s:
                shield_timer.reset()
                sm.play("shoot", "sfx")
                add_particles(player_x, player_y)

    if not transitioning:
        dx, dy = 0, 0
        if keys[pygame.K_LEFT]:
            dx -= 1
        if keys[pygame.K_RIGHT]:
            dx += 1
        if keys[pygame.K_UP]:
            dy -= 1
        if keys[pygame.K_DOWN]:
            dy += 1
        if dx or dy:
            length = math.sqrt(dx * dx + dy * dy)
            dx /= length
            dy /= length
            player_vx = player_vx * 0.8 + dx * 200 * dt
            player_vy = player_vy * 0.8 + dy * 200 * dt
        else:
            player_vx *= 0.9
            player_vy *= 0.9
        player_x += player_vx * dt
        player_y += player_vy * dt
        player_x = max(20, min(W - 20, player_x))
        player_y = max(20, min(H - 20, player_y))

        score += 0.1
        exp_val = min(1.0, (score % 100) / 100)
        exp_bar.set_progress(exp_val)
        mana_bar.set_progress(max(0, mana_bar.get_progress() - 0.002))

    for p in particles[:]:
        p["x"] += p["vx"]
        p["y"] += p["vy"]
        p["vx"] *= 0.96
        p["vy"] *= 0.96
        p["life"] -= dt * 1.5
        if p["life"] <= 0:
            particles.remove(p)

    hp_bar.update(dt)
    mana_bar.update(dt)
    exp_bar.update(dt)
    # Timers are owned here; overlays only read them.
    dash_timer.update(dt)
    shield_timer.update(dt)
    dash_cd.update(dt)
    shield_cd.update(dt)

    screen = pygame.display.get_surface()
    screen.fill((20, 22, 30))

    if transitioning:
        scene_a = pygame.Surface((W, H))
        scene_a.fill((20, 22, 30))
        scene_b = pygame.Surface((W, H))
        scene_b.fill((35, 25, 35))

        runner.update(dt)
        if runner.done_out:
            scene_color = (scene_color + 1) % 2
            runner.start_in(0.5)
        runner.render(screen, scene_a, scene_b)
        if runner.done:
            transitioning = False
            runner.reset()
    else:
        for y in range(0, H, 40):
            for x in range(0, W, 40):
                shade = 30 + ((x + y) // 40) % 2 * 8
                pygame.draw.rect(screen, (shade, shade + 2, shade + 5), (x, y, 40, 40), 1)

        for p in particles:
            alpha = int(p["life"] * 255)
            c = (200, 150, int(p["life"] * 200))
            pygame.draw.circle(screen, c, (int(p["x"]), int(p["y"])), int(3 * p["life"] + 1))

        pygame.draw.circle(screen, (100, 200, 255), (int(player_x), int(player_y)), 12)
        pygame.draw.circle(screen, (180, 230, 255), (int(player_x), int(player_y)), 10)

    hp_bar.render(screen, (20, 15))
    mana_bar.render(screen, (20, 40))
    exp_bar.render(screen, (20, 58))

    dash_cd.render(screen, (20, 85))
    shield_cd.render(screen, (68, 85))

    title_surf = outline(font, "pygkit Showcase", (220, 220, 255), (30, 30, 50), 2)
    screen.blit(title_surf, (W // 2 - title_surf.get_width() // 2, H - 70))

    score_surf = shadow(small, f"Score: {int(score)}", (180, 220, 180), (20, 30, 20), (1, 1))
    screen.blit(score_surf, (W - 150, 15))

    fps_surf = shadow(small, f"FPS: {clock.get_fps():.0f}", (140, 140, 160), (10, 10, 15), (1, 1))
    screen.blit(fps_surf, (W - 150, 32))

    instr_surf = render_multiline(
        small,
        "Arrows: move | D/S: cooldowns | T: transition | Q: quit",
        (130, 130, 150),
        max_width=600,
        align="center",
    )
    screen.blit(instr_surf, (20, H - 22))

    pygame.display.flip()
    frame_count += 1
    if args.frames and frame_count >= args.frames:
        if args.save:
            os.makedirs(os.path.dirname(args.save) or ".", exist_ok=True)
            pygame.image.save(screen, args.save)
        running = False

pygame.quit()
