from __future__ import annotations

import atexit
import contextlib
import logging
import sys
import threading
import time
import traceback
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator

import pygame

from ..utils.diagnostics import Lazy, resolve, safe_repr, safe_str
from .config import LEVELS, DebugConfig
from .overlay import DebugOverlay
from .sinks import LogSink
from .types import DebugEntry, DebugEvent

_SPACES = ("screen", "world")


@dataclass(slots=True)
class _Watch:
    provider: Any
    fmt: Any = None


@dataclass(slots=True)
class _ConsoleEntry:
    level: str
    event: str
    message: str
    source: str
    ts: float
    frame: int
    data: dict[str, Any] | None
    count: int = 1


@dataclass(slots=True)
class _DrawCommand:
    kind: str
    payload: Any
    color: tuple[int, int, int, int]
    width: int
    space: str
    radius: int = 0
    size: float = 4.0


class _LoggingBridge(logging.Handler):
    def __init__(self, session: "Debug") -> None:
        super().__init__(level=logging.NOTSET)
        self.session = session

    def emit(self, record: logging.LogRecord) -> None:
        session = self.session
        if session is None or session._closed or not session.enabled:
            return
        try:
            source = f"{Path(record.pathname).name}:{record.lineno}"
            level = record.levelname.lower()
            if level == "warn":
                level = "warning"
            data: dict[str, Any] = {"logger": record.name}
            if record.exc_info:
                data["traceback"] = self.formatException(record.exc_info)
            key = (
                f"logging|{record.name}|{record.pathname}|{record.lineno}|"
                f"{record.levelno}|{record.msg}"
            )
            session._emit_event(
                level,
                record.name,
                record.getMessage(),
                data,
                source,
                key,
            )
        except Exception:
            self.handleError(record)


class Debug:
    """One debug session: coalesced logs, lazy watches, and a deferred draw queue.

    Textual calls may happen anywhere. Visual primitives are queued, then
    flushed once by :meth:`render`, which should be the last call before
    ``pygame.display.flip()``.
    """

    def __init__(
        self,
        config: DebugConfig | None = None,
        **options: Any,
    ) -> None:
        if config is None:
            config = DebugConfig(**options)
        elif options:
            raise TypeError("pass either a DebugConfig or keyword options, not both")
        elif not isinstance(config, DebugConfig):
            raise TypeError(f"config must be DebugConfig, got {type(config).__name__}")

        self.config = config
        self._lock = threading.RLock()
        self._closed = False
        self._primitives: list[_DrawCommand] = []
        self._dropped_frame = 0
        self._dropped_total = 0
        self._frame = 0
        self._fps = 0.0
        self._frame_ms = 0.0
        self._last_render: float | None = None
        self._console: OrderedDict[str, _ConsoleEntry] = OrderedDict()
        self._watches: OrderedDict[str, _Watch] = OrderedDict()
        self._watch_values: dict[str, str] = {}
        self._watch_errors: set[str] = set()
        self._warned: set[str] = set()
        self._internal_error_count = 0
        self._last_internal_error: str | None = None
        self._sink: LogSink | None = None
        self._sink_error: str | None = None
        self._capture_logger: logging.Logger | None = None
        self._capture_handler: _LoggingBridge | None = None
        self._excepthook_old: Callable[..., Any] | None = None
        self._excepthook: Callable[..., Any] | None = None
        self._camera: Any = None
        self._world_transform: Callable[[float, float], tuple[float, float]] | None = None

        if config.capture:
            self.capture_logging(config.capture)

        self.overlay = DebugOverlay(self)
        if config.enabled:
            self._open_sink()
        atexit.register(self.close)

    @property
    def enabled(self) -> bool:
        return self.config.enabled

    @enabled.setter
    def enabled(self, value: bool) -> None:
        self.config.enabled = bool(value)
        if self.config.enabled:
            self._open_sink()

    @property
    def hud_visible(self) -> bool:
        return self.config.hud_visible

    @hud_visible.setter
    def hud_visible(self, value: bool) -> None:
        self.config.hud_visible = bool(value)

    @property
    def log_visible(self) -> bool:
        return self.config.log_visible

    @log_visible.setter
    def log_visible(self, value: bool) -> None:
        self.config.log_visible = bool(value)

    @property
    def show_shapes(self) -> bool:
        return self.config.show_shapes

    @show_shapes.setter
    def show_shapes(self, value: bool) -> None:
        self.config.show_shapes = bool(value)

    @property
    def frame(self) -> int:
        return self._frame

    @property
    def fps(self) -> float:
        return self._fps

    @property
    def frame_ms(self) -> float:
        return self._frame_ms

    @property
    def pending_draws(self) -> int:
        return len(self._primitives)

    @property
    def dropped_draws(self) -> int:
        return self._dropped_total

    @property
    def dropped_frame(self) -> int:
        return self._dropped_frame

    @property
    def sink_error(self) -> str | None:
        return self._sink_error

    @property
    def internal_errors(self) -> int:
        return self._internal_error_count

    @property
    def last_internal_error(self) -> str | None:
        return self._last_internal_error

    @property
    def watch_values(self) -> dict[str, str]:
        return dict(self._watch_values)

    @property
    def entries(self) -> tuple[DebugEntry, ...]:
        with self._lock:
            return tuple(
                DebugEntry(
                    level=entry.level,
                    event=entry.event,
                    message=entry.message,
                    source=entry.source,
                    ts=entry.ts,
                    frame=entry.frame,
                    count=entry.count,
                    data=entry.data,
                )
                for entry in self._console.values()
            )

    def event(
        self,
        name: str,
        /,
        *,
        level: str = "debug",
        key: str | None = None,
        msg: str | None = None,
        **data: Any,
    ) -> None:
        level_name = self._normalize_level(level)
        if not self._accept(level_name):
            return
        frame = sys._getframe(1)
        resolved = self._resolve_data(data)
        self._emit_event(
            level_name,
            str(name),
            msg or "",
            resolved or None,
            self._source(frame),
            key,
        )

    def log(self, message: Any, *args: Any, level: str = "debug") -> None:
        level_name = self._normalize_level(level)
        if not self._accept(level_name):
            return
        frame = sys._getframe(1)
        self._emit_log(level_name, message, args, self._source(frame))

    def debug(self, message: Any, *args: Any) -> None:
        if not self._accept("debug"):
            return
        frame = sys._getframe(1)
        self._emit_log("debug", message, args, self._source(frame))

    def info(self, message: Any, *args: Any) -> None:
        if not self._accept("info"):
            return
        frame = sys._getframe(1)
        self._emit_log("info", message, args, self._source(frame))

    def warning(self, message: Any, *args: Any) -> None:
        if not self._accept("warning"):
            return
        frame = sys._getframe(1)
        self._emit_log("warning", message, args, self._source(frame))

    warn = warning

    def error(self, message: Any, *args: Any) -> None:
        if not self._accept("error"):
            return
        frame = sys._getframe(1)
        self._emit_log("error", message, args, self._source(frame))

    def critical(self, message: Any, *args: Any) -> None:
        if not self._accept("critical"):
            return
        frame = sys._getframe(1)
        self._emit_log("critical", message, args, self._source(frame))

    def catch(self, context: str, *, reraise: bool = True) -> Any:
        frame = sys._getframe(1)
        return self._catch(context, reraise, self._source(frame))

    @contextlib.contextmanager
    def _catch(self, context: str, reraise: bool, source: str) -> Iterator[None]:
        try:
            yield
        except Exception as exc:
            if self._accept("error"):
                trace = traceback.format_exc()
                data = {
                    "context": context,
                    "type": type(exc).__name__,
                    "traceback": trace,
                }
                message = f"{context}: {type(exc).__name__}: {exc}"
                self._emit_event(
                    "error",
                    "exception",
                    message,
                    data,
                    source,
                    f"exception|{context}",
                )
            if reraise:
                raise

    def watch(self, name: str, provider: Any, *, fmt: Any = None) -> "Debug":
        self._watches[str(name)] = _Watch(provider, fmt)
        return self

    def unwatch(self, name: str) -> None:
        self._watches.pop(str(name), None)
        self._watch_values.pop(str(name), None)

    def clear_watches(self) -> None:
        self._watches.clear()
        self._watch_values.clear()

    def rect(
        self,
        rect: Any,
        color: Any = (255, 80, 80),
        *,
        width: int = 1,
        radius: int = 0,
        space: str = "screen",
    ) -> None:
        if not self._accept_draws():
            return
        box = self._as_rect(rect)
        if box is None:
            return
        self._queue(
            _DrawCommand(
                "rect",
                box,
                self._as_color(color),
                max(0, int(width)),
                self._space(space),
                max(0, int(radius)),
            )
        )

    def line(
        self,
        start: Any,
        end: Any,
        color: Any = (255, 255, 255),
        *,
        width: int = 1,
        space: str = "screen",
    ) -> None:
        if not self._accept_draws():
            return
        p1 = self._as_pair(start)
        p2 = self._as_pair(end)
        if p1 is None or p2 is None:
            return
        self._queue(
            _DrawCommand(
                "line",
                (p1, p2),
                self._as_color(color),
                max(1, int(width)),
                self._space(space),
            )
        )

    def circle(
        self,
        center: Any,
        radius: float,
        color: Any = (255, 255, 255),
        *,
        width: int = 1,
        space: str = "screen",
    ) -> None:
        if not self._accept_draws():
            return
        point = self._as_pair(center)
        if point is None:
            return
        self._queue(
            _DrawCommand(
                "circle",
                (point, max(1.0, float(radius))),
                self._as_color(color),
                max(0, int(width)),
                self._space(space),
            )
        )

    def polygon(
        self,
        points: Any,
        color: Any = (255, 255, 255),
        *,
        width: int = 0,
        space: str = "screen",
    ) -> None:
        if not self._accept_draws():
            return
        try:
            parsed = tuple(self._as_pair(point) for point in points)
        except Exception:
            self._warn_once("polygon", "polygon points must be iterable")
            return
        if len(parsed) < 3 or any(point is None for point in parsed):
            return
        self._queue(
            _DrawCommand(
                "polygon",
                parsed,
                self._as_color(color),
                max(0, int(width)),
                self._space(space),
            )
        )

    def point(
        self,
        position: Any,
        color: Any = (255, 255, 0),
        *,
        size: float = 4.0,
        space: str = "screen",
    ) -> None:
        if not self._accept_draws():
            return
        point = self._as_pair(position)
        if point is None:
            return
        self._queue(
            _DrawCommand(
                "point",
                point,
                self._as_color(color),
                1,
                self._space(space),
                size=max(1.0, float(size)),
            )
        )

    def label(
        self,
        position: Any,
        text: Any,
        color: Any = (255, 255, 255),
        *,
        size: int | None = None,
        space: str = "screen",
    ) -> None:
        if not self._accept_draws():
            return
        point = self._as_pair(position)
        if point is None:
            return
        self._queue(
            _DrawCommand(
                "label",
                (point, text),
                self._as_color(color),
                1,
                self._space(space),
                size=float(size if size is not None else self.config.label_font_size),
            )
        )

    text = label

    def clear_draws(self) -> None:
        self._primitives.clear()

    def set_camera(self, camera: Any) -> "Debug":
        self._camera = camera
        self._world_transform = None
        return self

    def set_world_transform(
        self,
        transform: Callable[[float, float], tuple[float, float]] | None,
    ) -> "Debug":
        if transform is not None and not callable(transform):
            raise TypeError("transform must be callable or None")
        self._world_transform = transform
        self._camera = None
        return self

    def clear_view(self) -> None:
        self._camera = None
        self._world_transform = None

    def render(self, surface: pygame.Surface) -> None:
        if not isinstance(surface, pygame.Surface):
            raise TypeError(f"surface must be pygame.Surface, got {type(surface).__name__}")
        if not self.enabled or self._closed:
            self._primitives.clear()
            self._dropped_frame = 0
            return

        with self._lock:
            self._frame += 1
            self._update_stats()
        try:
            self.overlay.render(surface)
        except Exception as exc:
            self._internal_error("overlay", exc)
        finally:
            self._primitives.clear()
            self._dropped_frame = 0

    def handle_event(self, event: Any) -> bool:
        if not self.config.hotkeys or self._closed:
            return False
        if getattr(event, "type", None) != pygame.KEYDOWN:
            return False
        if event.key == pygame.K_F3:
            self.toggle_hud()
            return True
        if event.key == pygame.K_F4:
            self.toggle_log()
            return True
        if event.key == pygame.K_F5:
            self.toggle_shapes()
            return True
        return False

    def toggle_hud(self) -> None:
        self.config.hud_visible = not self.config.hud_visible

    def toggle_log(self) -> None:
        self.config.log_visible = not self.config.log_visible

    def toggle_shapes(self) -> None:
        self.config.show_shapes = not self.config.show_shapes

    def flush(self) -> None:
        if self._sink is None:
            return
        try:
            self._sink.flush()
        except Exception as exc:
            self._fail_sink(exc)

    def clear_entries(self) -> None:
        with self._lock:
            self._console.clear()

    def install_excepthook(self) -> "Debug":
        if self._excepthook is not None:
            return self
        self._excepthook_old = sys.excepthook

        def hook(exc_type: type[BaseException], exc: BaseException, tb: Any) -> None:
            try:
                if self._accept("critical"):
                    trace = "".join(traceback.format_exception(exc_type, exc, tb))
                    data = {"type": exc_type.__name__, "traceback": trace}
                    self._emit_event(
                        "critical",
                        "uncaught",
                        f"{exc_type.__name__}: {exc}",
                        data,
                        "excepthook",
                        f"uncaught|{exc_type.__name__}",
                    )
                    self.flush()
            finally:
                if self._excepthook_old is not None:
                    self._excepthook_old(exc_type, exc, tb)

        self._excepthook = hook
        sys.excepthook = hook
        return self

    def uninstall_excepthook(self) -> None:
        if self._excepthook is not None and sys.excepthook is self._excepthook:
            if self._excepthook_old is not None:
                sys.excepthook = self._excepthook_old
        self._excepthook = None
        self._excepthook_old = None

    def capture_logging(self, logger_name: str) -> "Debug":
        if not logger_name:
            return self
        if self._capture_handler is not None:
            self.detach_logging()
        logger = logging.getLogger(logger_name)
        handler = _LoggingBridge(self)
        logger.addHandler(handler)
        self._capture_logger = logger
        self._capture_handler = handler
        return self

    def detach_logging(self) -> None:
        if self._capture_logger is not None and self._capture_handler is not None:
            self._capture_logger.removeHandler(self._capture_handler)
            self._capture_handler.close()
        self._capture_logger = None
        self._capture_handler = None

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            sink = self._sink
            self._sink = None
            if sink is not None:
                try:
                    sink.close()
                except Exception as exc:
                    self._sink_error = f"{type(exc).__name__}: {exc}"
            self._primitives.clear()
            self._dropped_frame = 0
        self.detach_logging()
        self.uninstall_excepthook()
        try:
            atexit.unregister(self.close)
        except Exception:
            pass

    def __enter__(self) -> "Debug":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> bool:
        self.close()
        return False

    def _accept(self, level: str) -> bool:
        return self._active() and LEVELS.get(level, 0) >= LEVELS[self.config.level]

    def _active(self) -> bool:
        return self.config.enabled and not self._closed

    def _open_sink(self) -> None:
        if (
            self._sink is not None
            or self._sink_error is not None
            or self.config.file is None
            or self._closed
        ):
            return
        try:
            self._sink = LogSink(
                self.config.file,
                file_format=self.config.file_format,
                coalesce=self.config.coalesce,
                window=self.config.coalesce_window,
                max_keys=self.config.max_keys,
                flush_interval=self.config.flush_interval,
            )
        except Exception as exc:
            self._sink_error = f"{type(exc).__name__}: {exc}"

    def _accept_draws(self) -> bool:
        return self._active() and self.config.show_shapes

    @staticmethod
    def _normalize_level(level: Any) -> str:
        name = str(level).lower()
        if name == "warn":
            name = "warning"
        return name if name in LEVELS else "debug"

    def _emit_log(self, level: Any, message: Any, args: tuple[Any, ...], source: str) -> None:
        level_name = self._normalize_level(level)
        if not self._accept(level_name):
            return
        try:
            template_value = resolve(message)
        except Exception as exc:
            template_value = f"<lazy error: {type(exc).__name__}: {exc}>"
        try:
            template = str(template_value)
        except Exception as exc:
            template = f"<str error: {type(exc).__name__}>"
        resolved_args = []
        for arg in args:
            try:
                resolved_args.append(resolve(arg))
            except Exception as exc:
                resolved_args.append(f"<lazy error: {type(exc).__name__}: {exc}>")
        try:
            text = template % tuple(resolved_args) if resolved_args else template
        except Exception:
            pieces = [template, *(safe_repr(arg) for arg in resolved_args)]
            text = " ".join(pieces)
        text = safe_str(text, self.config.max_message_len)
        key = f"log|{template}|{source}"
        self._emit_event(level_name, "log", text, None, source, key)

    def _emit_event(
        self,
        level: str,
        event: str,
        message: str,
        data: dict[str, Any] | None,
        source: str,
        explicit_key: str | None = None,
    ) -> None:
        level_name = self._normalize_level(level)
        if not self._accept(level_name):
            return
        ts = time.time()
        event_key = f"{level_name}|{event}|{explicit_key or source}"
        record = DebugEvent(
            level=level_name,
            event=event,
            message=safe_str(message, self.config.max_message_len) if message else "",
            source=source,
            ts=ts,
            frame=self._frame,
            data=dict(data) if data else None,
        )
        with self._lock:
            count = self._store_console(event_key, record)
            if self._sink is not None:
                try:
                    self._sink.record(record, event_key)
                except Exception as exc:
                    self._fail_sink(exc)
            if self.config.console:
                self._print_console(record, count)

    def _store_console(self, key: str, event: DebugEvent) -> int:
        existing = self._console.get(key)
        display = event.message or self._format_data(event.data)
        if existing is not None:
            existing.level = event.level
            existing.event = event.event
            existing.message = display
            existing.source = event.source
            existing.ts = event.ts
            existing.frame = event.frame
            existing.data = event.data
            existing.count += 1
            self._console.move_to_end(key)
            return existing.count
        entry = _ConsoleEntry(
            level=event.level,
            event=event.event,
            message=display,
            source=event.source,
            ts=event.ts,
            frame=event.frame,
            data=event.data,
        )
        self._console[key] = entry
        while len(self._console) > self.config.log_max_entries:
            self._console.popitem(last=False)
        return 1

    def _print_console(self, event: DebugEvent, count: int) -> None:
        try:
            stamp = time.strftime("%H:%M:%S", time.localtime(event.ts))
            suffix = f" x{count}" if count > 1 else ""
            extra = f" {self._format_data(event.data)}" if event.data else ""
            print(
                f"{stamp} {event.level.upper():<8} {event.event} "
                f"{event.message}{extra}{suffix}",
                file=sys.stderr,
                flush=True,
            )
        except Exception:
            pass

    @staticmethod
    def _resolve_data(data: dict[str, Any]) -> dict[str, Any]:
        resolved: dict[str, Any] = {}
        for name, value in data.items():
            try:
                resolved[name] = resolve(value)
            except Exception as exc:
                resolved[name] = f"<lazy error: {type(exc).__name__}: {exc}>"
        return resolved

    @staticmethod
    def _format_data(data: dict[str, Any] | None) -> str:
        if not data:
            return ""
        return " ".join(
            f"{name}={safe_str(value, 60)}" for name, value in data.items()
        )

    def _sample_watches(self) -> dict[str, str]:
        if not self.config.hud_visible:
            return self._watch_values
        values: dict[str, str] = {}
        for name, watch in self._watches.items():
            try:
                raw = watch.provider
                if isinstance(raw, Lazy):
                    value = raw.get()
                elif callable(raw):
                    value = raw()
                else:
                    value = raw
                values[name] = self._format_watch(value, watch.fmt)
                self._watch_errors.discard(name)
            except Exception as exc:
                values[name] = "!error"
                if name not in self._watch_errors:
                    self._watch_errors.add(name)
                    self._warn_once(
                        f"watch:{name}",
                        f"watch {name!r} failed: {type(exc).__name__}: {exc}",
                    )
        self._watch_values = values
        return values

    def _format_watch(self, value: Any, fmt: Any) -> str:
        try:
            if fmt is None:
                text = safe_str(value, self.config.watch_max_len)
            elif callable(fmt):
                text = safe_str(fmt(value), self.config.watch_max_len)
            elif isinstance(fmt, str):
                if "{" in fmt:
                    text = fmt.format(value)
                else:
                    text = format(value, fmt)
                text = safe_str(text, self.config.watch_max_len)
            else:
                text = safe_str(value, self.config.watch_max_len)
        except Exception:
            text = safe_str(value, self.config.watch_max_len)
        return text

    def _update_stats(self) -> None:
        now = time.perf_counter()
        if self._last_render is not None:
            dt = max(now - self._last_render, 1e-9)
            instant = 1.0 / dt
            self._fps = instant if self._fps == 0.0 else self._fps * 0.9 + instant * 0.1
            self._frame_ms = dt * 1000.0
        self._last_render = now

    def _queue(self, command: _DrawCommand) -> None:
        if len(self._primitives) >= self.config.max_primitives:
            self._dropped_frame += 1
            self._dropped_total += 1
            return
        self._primitives.append(command)

    def _project(self, x: float, y: float, space: str) -> tuple[float, float]:
        if space != "world":
            return float(x), float(y)
        try:
            camera = self._camera
            if camera is not None:
                transform = getattr(camera, "world_to_screen", None)
                if callable(transform):
                    px, py = transform(x, y)
                    return float(px), float(py)
                offset = getattr(camera, "offset", None)
                if offset is not None:
                    ox, oy = offset
                    return float(x) - float(ox), float(y) - float(oy)
            if self._world_transform is not None:
                px, py = self._world_transform(x, y)
                return float(px), float(py)
        except Exception as exc:
            self._warn_once("project", f"world transform failed: {type(exc).__name__}: {exc}")
        return float(x), float(y)

    def _space(self, space: Any) -> str:
        value = str(space).lower()
        if value not in _SPACES:
            self._warn_once(f"space:{space}", f"invalid space {space!r}, using screen")
            return "screen"
        return value

    def _as_pair(self, value: Any) -> tuple[float, float] | None:
        try:
            x, y = value
            return float(x), float(y)
        except (TypeError, ValueError):
            self._warn_once(f"pair:{value!r}", f"invalid point {value!r}")
            return None

    def _as_rect(self, value: Any) -> pygame.Rect | None:
        try:
            return pygame.Rect(value)
        except (TypeError, ValueError):
            self._warn_once(f"rect:{value!r}", f"invalid rect {value!r}")
            return None

    def _as_color(self, value: Any) -> tuple[int, int, int, int]:
        try:
            color = pygame.Color(value)
            return color.r, color.g, color.b, color.a
        except (ValueError, TypeError):
            self._warn_once(f"color:{value!r}", f"invalid color {value!r}")
            return 255, 0, 255, 255

    def _source(self, frame: Any) -> str:
        try:
            return f"{Path(frame.f_code.co_filename).name}:{frame.f_lineno}"
        except Exception:
            return "?"

    def _warn_once(self, key: str, message: str) -> None:
        if key in self._warned:
            return
        self._warned.add(key)
        self._emit_event(
            "warning",
            "debug.warning",
            message,
            {"key": key},
            "pygkit.debug",
            f"warning|{key}",
        )

    def _fail_sink(self, exc: Exception) -> None:
        self._sink_error = f"{type(exc).__name__}: {exc}"
        sink = self._sink
        self._sink = None
        if sink is not None:
            try:
                sink.close()
            except Exception:
                pass

    def _internal_error(self, context: str, exc: Exception) -> None:
        self._internal_error_count += 1
        self._last_internal_error = f"{context}: {type(exc).__name__}: {exc}"
