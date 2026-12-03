from __future__ import annotations

import math
import time
from collections import OrderedDict
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pygame
from pygame import Surface

from ..utils.diagnostics import resolve, safe_str
from .config import LEVEL_COLORS

if TYPE_CHECKING:
    from .core import Debug


class DebugOverlay:
    """Immediate-mode HUD and deferred draw-queue renderer for one Debug session."""

    def __init__(self, session: "Debug") -> None:
        self.session = session
        self.config = session.config
        self._fonts: dict[int, pygame.font.Font] = {}
        self._text_cache: OrderedDict[tuple[str, tuple[int, int, int], int], Surface] = (
            OrderedDict()
        )
        self._panel_surface: Surface | None = None
        self._panel_size: tuple[int, int] | None = None

    def render(self, surface: Surface) -> None:
        session = self.session
        self._flush_draws(surface)
        if session.hud_visible:
            session._sample_watches()

        x, y = self.config.hud_position
        cursor = y
        if session.hud_visible:
            font = self._font(self.config.hud_font_size)
            lines = self._hud_lines()
            room = max(1, (surface.get_height() - cursor - 8 - 12) // font.get_linesize())
            cursor += self._draw_panel(
                surface,
                x,
                cursor,
                lines[:room],
                font,
                self.config.hud_max_width,
            )
            cursor += 6
        if session.log_visible and self.config.log_tail > 0:
            font = self._font(self.config.hud_font_size)
            lines = self._log_lines()
            room = max(
                0,
                (surface.get_height() - cursor - 8 - 12) // font.get_linesize(),
            )
            if lines and room:
                self._draw_panel(
                    surface,
                    x,
                    cursor,
                    lines[-room:],
                    font,
                    self.config.hud_max_width,
                )

    def _flush_draws(self, surface: Surface) -> None:
        session = self.session
        if not session.show_shapes:
            return
        for command in tuple(session._primitives):
            try:
                self._draw_command(surface, command)
            except Exception as exc:
                session._internal_error("draw", exc)

    @staticmethod
    def _axis_aligned(points: list[tuple[float, float]]) -> bool:
        xs = [x for x, _ in points]
        ys = [y for _, y in points]
        left, right = min(xs), max(xs)
        top, bottom = min(ys), max(ys)
        for x, y in points:
            if not (
                (abs(x - left) <= 0.5 or abs(x - right) <= 0.5)
                and (abs(y - top) <= 0.5 or abs(y - bottom) <= 0.5)
            ):
                return False
        return True

    def _draw_command(self, surface: Surface, command: Any) -> None:
        session = self.session
        color = command.color
        if command.kind == "rect":
            box = command.payload
            if command.space == "world":
                corners = [
                    session._project(box.left, box.top, "world"),
                    session._project(box.right, box.top, "world"),
                    session._project(box.right, box.bottom, "world"),
                    session._project(box.left, box.bottom, "world"),
                ]
                if not self._axis_aligned(corners):
                    pygame.draw.polygon(
                        surface,
                        color,
                        [(int(round(x)), int(round(y))) for x, y in corners],
                        command.width,
                    )
                    return
                xs = [x for x, _ in corners]
                ys = [y for _, y in corners]
                box = pygame.Rect(
                    int(round(min(xs))),
                    int(round(min(ys))),
                    int(round(max(xs) - min(xs))),
                    int(round(max(ys) - min(ys))),
                )
            pygame.draw.rect(
                surface,
                color,
                box,
                command.width,
                border_radius=command.radius,
            )
        elif command.kind == "line":
            p1, p2 = command.payload
            a = session._project(p1[0], p1[1], command.space)
            b = session._project(p2[0], p2[1], command.space)
            pygame.draw.line(
                surface,
                color,
                (int(round(a[0])), int(round(a[1]))),
                (int(round(b[0])), int(round(b[1]))),
                command.width,
            )
        elif command.kind == "circle":
            center, radius = command.payload
            point = session._project(center[0], center[1], command.space)
            draw_radius = radius
            if command.space == "world":
                ex, ey = session._project(
                    center[0] + radius, center[1], "world"
                )
                fx, fy = session._project(
                    center[0], center[1] + radius, "world"
                )
                draw_radius = max(
                    math.hypot(ex - point[0], ey - point[1]),
                    math.hypot(fx - point[0], fy - point[1]),
                )
            pygame.draw.circle(
                surface,
                color,
                (int(round(point[0])), int(round(point[1]))),
                int(round(draw_radius)),
                command.width,
            )
        elif command.kind == "polygon":
            points = [
                session._project(point[0], point[1], command.space)
                for point in command.payload
            ]
            pygame.draw.polygon(
                surface,
                color,
                [(int(round(x)), int(round(y))) for x, y in points],
                command.width,
            )
        elif command.kind == "point":
            x, y = session._project(
                command.payload[0], command.payload[1], command.space
            )
            cx, cy = int(round(x)), int(round(y))
            half = int(round(command.size))
            pygame.draw.line(surface, color, (cx - half, cy), (cx + half, cy), 1)
            pygame.draw.line(surface, color, (cx, cy - half), (cx, cy + half), 1)
        elif command.kind == "label":
            position, text = command.payload
            value = resolve(text)
            if callable(value):
                value = value()
            if value is None:
                return
            content = safe_str(value, 160)
            x, y = session._project(position[0], position[1], command.space)
            font = self._font(int(command.size))
            shade = self._text_surface(content, (0, 0, 0), font)
            ink = self._text_surface(content, color[:3], font)
            surface.blit(shade, (int(round(x)) + 1, int(round(y)) + 1))
            surface.blit(ink, (int(round(x)), int(round(y))))

    def _hud_lines(self) -> list[tuple[str, tuple[int, int, int]]]:
        session = self.session
        config = self.config
        title = config.title
        if config.hotkeys:
            title += "   F3 HUD  F4 log  F5 shapes"
        lines: list[tuple[str, tuple[int, int, int]]] = [
            (title, (170, 205, 255))
        ]
        if config.show_stats:
            lines.append(
                (
                    f"fps {session.fps:5.1f}  {session.frame_ms:5.1f} ms  "
                    f"frame {session.frame}",
                    (225, 228, 235),
                )
            )

        group: str | None = None
        for name, value in session.watch_values.items():
            color = (245, 120, 120) if value == "!error" else (220, 222, 232)
            if "/" in name:
                current, label = name.split("/", 1)
                if current != group:
                    lines.append((f"[{current}]", (120, 170, 210)))
                    group = current
                lines.append((f"  {label}: {value}", color))
            else:
                group = None
                lines.append((f"{name}: {value}", color))

        if session.dropped_frame:
            lines.append(
                (
                    f"draw queue full: {session.dropped_frame} dropped",
                    (245, 205, 110),
                )
            )
        if not config.log_visible:
            last_error = next(
                (
                    entry
                    for entry in reversed(session.entries)
                    if entry.level in ("error", "critical")
                ),
                None,
            )
            if last_error is not None:
                suffix = f" x{last_error.count}" if last_error.count > 1 else ""
                lines.append(
                    (
                        f"error: {last_error.event} {last_error.message}{suffix}",
                        (245, 120, 120),
                    )
                )
        if session.sink_error:
            lines.append((f"log error: {session.sink_error}", (245, 120, 120)))
        if session.internal_errors:
            lines.append(
                (
                    f"internal errors: {session.internal_errors} "
                    f"({session.last_internal_error})",
                    (245, 120, 120),
                )
            )
        if config.file is not None and session.sink_error is None:
            lines.append(
                (
                    f"log: {Path(config.file).name} ({config.coalesce})",
                    (130, 136, 150),
                )
            )
        return lines

    def _log_lines(self) -> list[tuple[str, tuple[int, int, int]]]:
        if self.config.log_tail <= 0:
            return []
        entries = self.session.entries[-self.config.log_tail :]
        if not entries:
            return []
        lines = []
        for entry in entries:
            color = LEVEL_COLORS.get(entry.level, (210, 220, 235))
            stamp = time.strftime("%H:%M:%S", time.localtime(entry.ts))
            scope = "" if entry.event == "log" else f"{entry.event} "
            body = entry.message or " ".join(
                f"{name}={safe_str(value, 40)}"
                for name, value in (entry.data or {}).items()
            )
            suffix = f" x{entry.count}" if entry.count > 1 else ""
            lines.append((f"{stamp} {entry.level[0].upper()} {scope}{body}{suffix}", color))
        return lines

    def _draw_panel(
        self,
        surface: Surface,
        x: int,
        y: int,
        lines: list[tuple[str, tuple[int, int, int]]],
        font: pygame.font.Font,
        max_width: int,
    ) -> int:
        if not lines:
            return 0
        pad = 6
        line_height = font.get_linesize()
        available_width = max(32, surface.get_width() - x * 2)
        width_limit = min(max_width, available_width)
        content_limit = max(1, width_limit - pad * 2)
        rendered = [
            (
                self._ellipsize(self._clean_text(text), font, content_limit),
                color,
            )
            for text, color in lines
        ]
        content_width = max(font.size(text)[0] for text, _ in rendered)
        panel_width = min(width_limit, content_width + pad * 2)
        panel_height = line_height * len(rendered) + pad * 2
        panel = self._get_panel((panel_width, panel_height))
        surface.blit(panel, (x, y))
        for index, (text, color) in enumerate(rendered):
            glyphs = self._text_surface(text, color, font)
            surface.blit(glyphs, (x + pad, y + pad + index * line_height))
        return panel_height

    def _get_panel(self, size: tuple[int, int]) -> Surface:
        if self._panel_surface is None or self._panel_size != size:
            self._panel_surface = Surface(size, pygame.SRCALPHA)
            self._panel_size = size
        self._panel_surface.fill((10, 12, 18, self.config.panel_alpha))
        return self._panel_surface

    def _font(self, size: int) -> pygame.font.Font:
        font = self._fonts.get(size)
        if font is not None:
            return font
        if not pygame.font.get_init():
            pygame.font.init()
        try:
            if self.config.hud_font:
                font = pygame.font.Font(self.config.hud_font, size)
            else:
                font = pygame.font.Font(None, size)
        except (OSError, pygame.error):
            font = pygame.font.Font(None, size)
        self._fonts[size] = font
        return font

    @staticmethod
    def _clean_text(text: str) -> str:
        if "\x00" in text:
            return text.replace("\x00", "\\x00")
        return text

    def _text_surface(
        self,
        text: str,
        color: tuple[int, int, int],
        font: pygame.font.Font,
    ) -> Surface:
        text = self._clean_text(text)
        key = (text, color, id(font))
        cached = self._text_cache.get(key)
        if cached is not None:
            self._text_cache.move_to_end(key)
            return cached
        surface = font.render(text, True, color)
        self._text_cache[key] = surface
        while len(self._text_cache) > 512:
            self._text_cache.popitem(last=False)
        return surface

    @staticmethod
    def _ellipsize(text: str, font: pygame.font.Font, max_width: int) -> str:
        if max_width <= 0:
            return ""
        if font.size(text)[0] <= max_width:
            return text
        suffix = "..."
        low, high = 0, len(text)
        while low < high:
            middle = (low + high + 1) // 2
            candidate = text[:middle] + suffix
            if font.size(candidate)[0] <= max_width:
                low = middle
            else:
                high = middle - 1
        if low <= 0:
            return suffix if font.size(suffix)[0] <= max_width else ""
        return text[:low] + suffix
