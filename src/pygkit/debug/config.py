from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

LEVELS = {
    "debug": 10,
    "info": 20,
    "warning": 30,
    "error": 40,
    "critical": 50,
}

LEVEL_COLORS = {
    "debug": (150, 156, 170),
    "info": (210, 220, 235),
    "warning": (245, 205, 110),
    "error": (245, 120, 120),
    "critical": (255, 90, 90),
}

_COALESCE_MODES = ("none", "session", "window")
_FILE_FORMATS = ("logfmt", "jsonl")


@dataclass(slots=True)
class DebugConfig:
    """Settings for a :class:`pygkit.debug.Debug` session."""

    enabled: bool = True
    level: str = "debug"
    file: str | Path | None = None
    file_format: str = "logfmt"
    console: bool = False
    capture: str | None = "pygkit"
    coalesce: str = "session"
    coalesce_window: float = 5.0
    max_keys: int = 2048
    flush_interval: float = 1.0
    max_message_len: int = 2000

    hud_visible: bool = True
    hud_position: tuple[int, int] = (8, 8)
    hud_font: str | None = None
    hud_font_size: int = 16
    hud_max_width: int = 520
    title: str = "pygkit debug"
    panel_alpha: int = 180
    show_stats: bool = True
    watch_max_len: int = 80
    hotkeys: bool = True

    log_visible: bool = False
    log_tail: int = 8
    log_max_entries: int = 200

    show_shapes: bool = True
    label_font_size: int = 14
    max_primitives: int = 8192

    def __post_init__(self) -> None:
        self.level = str(self.level).lower()
        if self.level not in LEVELS:
            raise ValueError(f"level must be one of {tuple(LEVELS)}, got {self.level!r}")
        if self.file is not None:
            self.file = Path(self.file)
        if self.file_format not in _FILE_FORMATS:
            raise ValueError(
                f"file_format must be one of {_FILE_FORMATS}, got {self.file_format!r}"
            )
        if self.coalesce not in _COALESCE_MODES:
            raise ValueError(
                f"coalesce must be one of {_COALESCE_MODES}, got {self.coalesce!r}"
            )
        if self.coalesce_window < 0:
            raise ValueError("coalesce_window must be >= 0")
        if self.max_keys < 1:
            raise ValueError("max_keys must be >= 1")
        if self.flush_interval < 0:
            raise ValueError("flush_interval must be >= 0")
        if self.max_message_len < 1:
            raise ValueError("max_message_len must be >= 1")
        if self.hud_font_size < 1:
            raise ValueError("hud_font_size must be >= 1")
        if self.label_font_size < 1:
            raise ValueError("label_font_size must be >= 1")
        if self.hud_max_width < 1:
            raise ValueError("hud_max_width must be >= 1")
        if self.log_tail < 0:
            raise ValueError("log_tail must be >= 0")
        if self.log_max_entries < 1:
            raise ValueError("log_max_entries must be >= 1")
        if self.max_primitives < 0:
            raise ValueError("max_primitives must be >= 0")
        if self.watch_max_len < 1:
            raise ValueError("watch_max_len must be >= 1")
        if not (0 <= self.panel_alpha <= 255):
            raise ValueError("panel_alpha must be between 0 and 255")


__all__ = ["DebugConfig", "LEVELS", "LEVEL_COLORS"]
