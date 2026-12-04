"""
Interactive UI demo.
Shows ProgressBarUI, CooldownOverlay, and Container in a game-like HUD.
Keys: 1-3 cooldowns, D toggle disabled, SPACE toggle HP, R reset.

Needs: pygkit[ui]
"""

import argparse
import os
from typing import cast

import pygame

from pygkit.ui import AnchorLayout, CooldownOverlay, HBox, ProgressBarUI
from pygkit.utils import Timer

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--frames", type=int, default=0, help="run N frames then quit")
parser.add_argument("--save", type=str, default="", help="save final frame PNG to PATH")
args = parser.parse_args()

if args.frames or args.save:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

pygame.init()
pygame.display.set_mode((640, 400))
pygame.display.set_caption("pygkit UI Demo")
font = pygame.font.Font(None, 22)
small = pygame.font.Font(None, 16)

clock = pygame.time.Clock()
running = True
frame_count = 0


hp_bar = ProgressBarUI(width=300, height=20, style={"fg": (220, 60, 60), "bg": (60, 20, 20)})
mana_bar = ProgressBarUI(width=300, height=14, style={"fg": (60, 120, 220), "bg": (15, 30, 60)})
hp_bar.set_progress(0.75)
mana_bar.set_progress(0.45)


dash_timer = Timer(3.0, start_finished=True)
dash_cd = CooldownOverlay(dash_timer, 48, style={"border": (100, 200, 255), "radius": 4}, border_width=2)

shield_timer = Timer(5.0, start_finished=True)
shield_cd = CooldownOverlay(shield_timer, 48, style={"border": (255, 220, 60), "radius": 4}, border_width=2)

ult_timer = Timer(8.0, start_finished=True)
ult_cd = CooldownOverlay(ult_timer, 48, style={"border": (255, 80, 120), "radius": 4}, border_width=2)


skills = HBox(gap=12)
skills.add(dash_cd)
skills.add(shield_cd)
skills.add(ult_cd)
hud = AnchorLayout(pygame.Rect(0, 0, 640, 400))
hud.add(skills, anchor="bottomleft", offset=(20, -80))
if args.save:
    dash_timer.reset()
    shield_timer.reset()

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q:
                running = False
            elif event.key == pygame.K_SPACE:
                hp_bar.set_progress(1.0 if hp_bar.get_progress() < 0.1 else 0.0)
            elif event.key == pygame.K_r:
                hp_bar.set_progress(0.75)
                mana_bar.set_progress(0.45)
            elif event.key == pygame.K_d:
                dash_cd.disabled = not dash_cd.disabled
                shield_cd.disabled = not shield_cd.disabled
                ult_cd.disabled = not ult_cd.disabled
            elif event.key == pygame.K_1:
                dash_timer.reset()
            elif event.key == pygame.K_2:
                shield_timer.reset()
            elif event.key == pygame.K_3:
                ult_timer.reset()

    mana = mana_bar.get_progress()
    mana_bar.set_progress(max(0, mana - 0.001))

    dt = 1 / 60 if args.frames else clock.tick(60) / 1000.0
    hp_bar.update(dt)
    mana_bar.update(dt)
    # Timers are owned here; the container's overlays only read them.
    dash_timer.update(dt)
    shield_timer.update(dt)
    ult_timer.update(dt)
    hud.update(dt)

    screen = cast(pygame.Surface, pygame.display.get_surface())
    screen.fill((25, 25, 35))

    offset_x = 20
    hp_bar.render(screen, (offset_x, 15))
    mana_bar.render(screen, (offset_x, 42))

    hud.render(screen)

    y = 150
    for line in [
        "SPACE: toggle HP  |  D: toggle disabled  |  R: reset",
        "1: dash CD  |  2: shield CD  |  3: ult CD",
        "Q: quit",
    ]:
        screen.blit(small.render(line, True, (160, 160, 180)), (20, y))
        y += 20

    pygame.display.flip()
    frame_count += 1
    if args.frames and frame_count >= args.frames:
        if args.save:
            os.makedirs(os.path.dirname(args.save) or ".", exist_ok=True)
            pygame.image.save(screen, args.save)
        running = False

pygame.quit()
