"""
pygkit debug - lazily loaded textual and visual debugging.

Queue visual primitives anywhere during the frame, then flush once::

    from pygkit import Debug

    debug = Debug(file="debug.log")
    debug.watch("player/pos", lambda: hero.pos)
    debug.rect(hero.hitbox, color="red", space="world")

    while running:
        ...
        debug.render(screen)   # last call before display.flip()
        pygame.display.flip()
"""

from .config import DebugConfig
from .core import Debug
from .types import DebugEntry

__all__ = ["Debug", "DebugConfig", "DebugEntry"]
