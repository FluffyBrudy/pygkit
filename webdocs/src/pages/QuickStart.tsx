import { Link } from "react-router-dom";
import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import DocPage from "../components/DocPage";
import PageMeta from "../components/PageMeta";
import PipelineStrip from "../components/PipelineStrip";
import type { TocItem } from "../components/Toc";

const TOC: TocItem[] = [
  { id: "loop-order", label: "The four-stage loop" },
  { id: "runnable", label: "Minimal runnable loop" },
  { id: "next", label: "Where to go next" },
];

const QUICK_START_CODE = `import math
import pygame
from pygkit.lighting import LightMap, PointLight
from pygkit.utils import Timer

pygame.init()
W, H = 640, 360
screen = pygame.display.set_mode((W, H))
scene = pygame.Surface((W, H))
clock = pygame.time.Clock()

# 1. Configure
lightmap = LightMap((W, H), scale=0.5)
lightmap.set_ambient((18, 22, 38), 0.18)

torch = PointLight(radius=160, color=(255, 190, 120), intensity=1.1)
torch.set_flicker(frequency=8.0, amplitude=0.15, jitter=0.05)

pulse = Timer(1.5, loop=True)

running = True
while running:
    dt = clock.tick(60) / 1000.0

    # 2. Handle events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # 3. Update with dt in seconds
    pulse.update(dt)
    torch.advance(dt)
    px, py = pygame.mouse.get_pos()

    # 4. Render in order: world -> lighting -> flip
    scene.fill((40, 48, 64))
    pygame.draw.rect(scene, (95, 115, 145), (260, 130, 120, 100))

    lightmap.clear()
    torch.render(lightmap, px, py)
    lightmap.apply(scene)

    screen.blit(scene, (0, 0))
    pygame.display.flip()

pygame.quit()`;

export default function QuickStart() {
  return (
    <DocPage toc={TOC}>
      <h1 className="text-3xl font-bold tracking-tight text-ink">
        Quick Start
      </h1>
      <p className="mt-2 text-base text-muted">
        One complete loop showing how <code className="inline-code">pygkit</code>{" "}
        subsystems expect events, <code className="inline-code">dt</code> in
        seconds, and render order to line up.
      </p>
      <PageMeta kind="Start" requires="pip install pygkit" since="2.3.0" />

      <h2 id="loop-order" className="doc-h2">
        The four-stage loop
      </h2>
      <PipelineStrip
        title="Every pygkit subsystem follows these four stages"
        steps={[
          {
            step: "1. Configure",
            label: "Create once",
            detail: "Build LightMap, UI containers, AnimationPlayer, or Debug outside the loop.",
            accent: "emerald",
          },
          {
            step: "2. Events",
            label: "Forward Pygame events",
            detail: "Call handle_event(event) or handle_events(events) for UI, inventory, and Debug.",
            accent: "cyan",
          },
          {
            step: "3. Update",
            label: "Pass dt in seconds",
            detail: "clock.tick(60) / 1000.0 drives lights, timers, animations, and transitions.",
            accent: "amber",
          },
          {
            step: "4. Render",
            label: "Layer in exact order",
            detail: "World -> lightmap.apply -> emissive effects -> UI -> debug.render -> flip.",
            accent: "coral",
          },
        ]}
      />

      <Callout kind="warn" title="dt is always in seconds">
        <code className="inline-code">clock.tick(60)</code> returns
        milliseconds. Divide by <code className="inline-code">1000.0</code>{" "}
        before passing <code className="inline-code">dt</code> into{" "}
        <code className="inline-code">Timer.update(dt)</code>,{" "}
        <code className="inline-code">AnimationPlayer.update(dt)</code>,{" "}
        <code className="inline-code">PointLight.advance(dt)</code>, or{" "}
        <code className="inline-code">TransitionRunner.update(dt)</code>.
      </Callout>

      <h2 id="runnable" className="doc-h2">
        Minimal runnable loop
      </h2>
      <p className="doc-p">
        This script draws a room onto an offscreen{" "}
        <code className="inline-code">scene</code> surface, lights it with a
        mouse-following flickering <code className="inline-code">PointLight</code>,
        and blits the result to the display.
      </p>
      <CodeBlock
        scope="runnable"
        title="quick_start.py"
        code={QUICK_START_CODE}
      />

      <h2 id="next" className="doc-h2">
        Where to go next
      </h2>
      <ul className="my-3 list-disc space-y-1.5 pl-5 text-[15px] text-ink/90">
        <li>
          Add shadows, fog of war, and campfires in{" "}
          <Link to="/lighting" className="text-cyan hover:underline">
            Lighting
          </Link>
          .
        </li>
        <li>
          Add cached sprite outlines in{" "}
          <Link to="/effects" className="text-cyan hover:underline">
            Effects &amp; Outlines
          </Link>
          .
        </li>
        <li>
          Add HUD bars, buttons, and menus in{" "}
          <Link to="/ui" className="text-cyan hover:underline">
            UI &amp; HUD
          </Link>
          .
        </li>
      </ul>
    </DocPage>
  );
}
