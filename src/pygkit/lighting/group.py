"""Small container that updates and renders a set of positioned lights."""

from __future__ import annotations

from collections.abc import Callable, Iterator

from .lightmap import LightMap
from .lights import DynamicLight, PointLight, Spotlight

Light = PointLight | Spotlight | DynamicLight
Position = tuple[float, float] | Callable[[], tuple[float, float]]

__all__ = ["LightGroup"]


class LightGroup:
    """
    Update and render multiple lights with one call per frame.

    Each light is paired with a position. Use a static ``(x, y)`` for fixed
    lights or a callable for lights that follow an entity::

        group = LightGroup()
        group.add(torch, 120, 300)
        group.add(player_light, lambda: (player.x, player.y))

        group.update(dt)
        group.render(lightmap)
    """

    __slots__ = ("_entries",)

    def __init__(self, *entries: tuple[Light, float, float]) -> None:
        self._entries: list[tuple[Light, Position]] = []
        for light, x, y in entries:
            self.add(light, x, y)

    @property
    def lights(self) -> tuple[Light, ...]:
        return tuple(light for light, _ in self._entries)

    def add(
        self,
        light: Light,
        x: float | Position,
        y: float | None = None,
    ) -> None:
        """
        Add a light.

        Pass either ``add(light, x, y)`` for a fixed position, or
        ``add(light, (x, y))`` / ``add(light, callable)`` to reuse a
        position or provider.
        """
        if y is None:
            if callable(x):
                self._entries.append((light, x))
                return
            if isinstance(x, (tuple, list)):
                px, py = x
                self._entries.append((light, (float(px), float(py))))
                return
            raise TypeError(
                "add() expects (light, x, y) or (light, position_or_callable)"
            )
        self._entries.append((light, (float(x), float(y))))  # type: ignore[arg-type]

    def add_provider(
        self,
        light: Light,
        position: Callable[[], tuple[float, float]],
    ) -> None:
        """Add a light whose position is read from ``position`` each frame."""
        self._entries.append((light, position))

    def set_position(self, light: Light, x: float, y: float) -> None:
        """Move an existing light to a fixed scene-space position."""
        self._replace(light, (x, y))

    def set_provider(
        self,
        light: Light,
        position: Callable[[], tuple[float, float]],
    ) -> None:
        """Replace an existing light's position with a provider callable."""
        self._replace(light, position)

    def remove(self, light: Light) -> None:
        """Remove a light; raises ``ValueError`` if it is not present."""
        for index, (candidate, _) in enumerate(self._entries):
            if candidate is light:
                del self._entries[index]
                return
        raise ValueError(f"{light!r} is not in this LightGroup")

    def clear(self) -> None:
        """Remove every light."""
        self._entries.clear()

    def update(self, dt: float) -> None:
        """Advance flicker, wobble, and tweens for every light."""
        advanced: set[int] = set()
        for light, _ in self._entries:
            identity = id(light)
            if identity in advanced:
                continue
            advanced.add(identity)
            light.advance(dt)

    def render(self, lightmap: LightMap) -> None:
        """Render every light into ``lightmap`` at its stored position."""
        for light, position in self._entries:
            if callable(position):
                x, y = position()
            else:
                x, y = position
            light.render(lightmap, x, y)

    def _replace(self, light: Light, position: Position) -> None:
        for index, (candidate, _) in enumerate(self._entries):
            if candidate is light:
                self._entries[index] = (light, position)
                return
        raise ValueError(f"{light!r} is not in this LightGroup")

    def __iter__(self) -> Iterator[Light]:
        return (light for light, _ in self._entries)

    def __len__(self) -> int:
        return len(self._entries)

    def __contains__(self, light: object) -> bool:
        return any(candidate is light for candidate, _ in self._entries)
