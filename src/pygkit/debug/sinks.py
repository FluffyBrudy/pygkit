from __future__ import annotations

import json
import math
import re
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..utils.diagnostics import safe_str
from .types import DebugEvent

_SAFE_LOGFMT = re.compile(r"^[A-Za-z0-9_./:@+\-]+$")


def _iso_timestamp(ts: float) -> str:
    stamp = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(timespec="milliseconds")
    return stamp.replace("+00:00", "Z")


def _json_key(key: Any) -> str:
    if isinstance(key, str):
        return key
    if key is None:
        return "null"
    if isinstance(key, bool):
        return "true" if key else "false"
    if isinstance(key, (int, float)):
        return str(key)
    return safe_str(key, -1)


def _json_safe(value: Any) -> Any:
    """Return a copy with JSON-compatible mapping keys and nested values."""
    if isinstance(value, dict):
        return {_json_key(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _logfmt_value(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return json.dumps(str(value))
        return repr(value)
    if isinstance(value, str):
        if value and _SAFE_LOGFMT.match(value):
            return value
        return json.dumps(value, ensure_ascii=False)
    try:
        encoded = json.dumps(value, default=str, ensure_ascii=False)
    except Exception:
        encoded = json.dumps(safe_str(value), ensure_ascii=False)
    return json.dumps(encoded, ensure_ascii=False)


def _logfmt_line(fields: dict[str, Any]) -> str:
    parts = []
    for name, value in fields.items():
        if value is None:
            continue
        parts.append(f"{name}={_logfmt_value(value)}")
    return " ".join(parts)


def _fallback_line(fields: dict[str, Any], exc: Exception, file_format: str) -> str:
    fallback = {
        "ts": fields.get("ts") or "",
        "level": fields.get("level") or "error",
        "event": "log.encode_error",
        "msg": "log payload could not be encoded",
        "error": type(exc).__name__,
    }
    if file_format == "jsonl":
        return json.dumps(fallback, ensure_ascii=False)
    return _logfmt_line(fallback)


@dataclass(slots=True)
class _Coalesced:
    level: str
    event: str
    message: str
    source: str
    data: dict[str, Any] | None
    first_ts: float
    last_ts: float
    first_frame: int
    last_frame: int
    total: int = 0
    emitted: int = 0
    last_emit_ts: float = 0.0


class LogSink:
    """Append-only debug log with optional repeat coalescing."""

    def __init__(
        self,
        path: str | Path,
        *,
        file_format: str = "logfmt",
        coalesce: str = "session",
        window: float = 5.0,
        max_keys: int = 2048,
        flush_interval: float = 1.0,
    ) -> None:
        self.path = Path(path)
        self.file_format = file_format
        self.coalesce = coalesce
        self.window = window
        self.max_keys = max_keys
        self.flush_interval = flush_interval
        self.evicted = 0
        self._entries: OrderedDict[str, _Coalesced] = OrderedDict()
        self._lock = threading.RLock()
        self._last_flush = time.monotonic()
        self._closed = False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._file = self.path.open("a", encoding="utf-8", buffering=1)

    def record(self, event: DebugEvent, key: str) -> None:
        with self._lock:
            if self._closed:
                return
            if self.coalesce == "none":
                self._write_event(event, count=1, total=1)
                return

            now = time.monotonic()
            entry = self._entries.get(key)
            if entry is None:
                self._evict_if_needed()
                entry = _Coalesced(
                    level=event.level,
                    event=event.event,
                    message=event.message,
                    source=event.source,
                    data=event.data,
                    first_ts=event.ts,
                    last_ts=event.ts,
                    first_frame=event.frame,
                    last_frame=event.frame,
                    total=1,
                    emitted=1,
                    last_emit_ts=now,
                )
                self._entries[key] = entry
                self._write_event(event, count=1, total=1)
                return

            entry.level = event.level
            entry.event = event.event
            entry.message = event.message
            entry.source = event.source
            entry.data = event.data
            entry.last_ts = event.ts
            entry.last_frame = event.frame
            entry.total += 1
            self._entries.move_to_end(key)

            if self.coalesce == "window" and now - entry.last_emit_ts >= self.window:
                count = entry.total - entry.emitted
                if count > 0:
                    self._write_coalesced(entry, count=count, kind="repeat", now=now)
                    entry.emitted = entry.total
                    entry.last_emit_ts = now

    def flush(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._file.flush()
            self._last_flush = time.monotonic()

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            try:
                for entry in self._entries.values():
                    remaining = entry.total - entry.emitted
                    if remaining > 0:
                        self._write_coalesced(entry, count=remaining, kind="summary")
                self._entries.clear()
            finally:
                self._closed = True
                try:
                    self._file.flush()
                finally:
                    self._file.close()

    def _evict_if_needed(self) -> None:
        while len(self._entries) >= self.max_keys:
            _, entry = self._entries.popitem(last=False)
            remaining = entry.total - entry.emitted
            if remaining > 0:
                self._write_coalesced(entry, count=remaining, kind="evicted")
            self.evicted += 1

    def _write_event(self, event: DebugEvent, *, count: int, total: int) -> None:
        fields: dict[str, Any] = {
            "ts": _iso_timestamp(event.ts),
            "level": event.level,
            "frame": event.frame,
            "event": event.event,
            "src": event.source,
            "msg": event.message or None,
            "data": event.data or None,
            "count": count,
            "total": total,
        }
        self._write_fields(fields)
        self._maybe_flush(event.level)

    def _write_coalesced(
        self,
        entry: _Coalesced,
        *,
        count: int,
        kind: str,
        now: float | None = None,
    ) -> None:
        ts = time.time() if now is not None or kind == "summary" else entry.last_ts
        fields: dict[str, Any] = {
            "ts": _iso_timestamp(ts),
            "level": entry.level,
            "frame": entry.last_frame,
            "kind": kind,
            "event": entry.event,
            "src": entry.source,
            "msg": entry.message or None,
            "data": entry.data or None,
            "count": count,
            "total": entry.total,
            "first_ts": _iso_timestamp(entry.first_ts),
            "last_ts": _iso_timestamp(entry.last_ts),
            "first_frame": entry.first_frame,
            "last_frame": entry.last_frame,
        }
        self._write_fields(fields)
        self._maybe_flush(entry.level)

    def _write_fields(self, fields: dict[str, Any]) -> None:
        try:
            if self.file_format == "jsonl":
                line = json.dumps(
                    _json_safe(fields),
                    default=str,
                    ensure_ascii=False,
                )
            else:
                line = _logfmt_line(_json_safe(fields))
        except Exception as exc:
            line = _fallback_line(fields, exc, self.file_format)
        self._file.write(line + "\n")

    def _maybe_flush(self, level: str) -> None:
        now = time.monotonic()
        if level in ("error", "critical") or now - self._last_flush >= self.flush_interval:
            self._file.flush()
            self._last_flush = now
