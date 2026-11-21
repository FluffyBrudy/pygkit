from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class DebugEvent:
    level: str
    event: str
    message: str
    source: str
    ts: float
    frame: int
    data: dict[str, Any] | None = None


@dataclass(frozen=True, slots=True)
class DebugEntry:
    """A coalesced entry as shown by the overlay and ``Debug.entries``."""

    level: str
    event: str
    message: str
    source: str
    ts: float
    frame: int
    count: int = 1
    data: dict[str, Any] | None = None


__all__ = ["DebugEntry"]
