import json
import logging
import re
import sys

import pygame
import pytest

from pygkit import Debug, Lazy

_LOGFMT_FIELD = re.compile(r'([A-Za-z0-9_]+)=("(?:[^"\\]|\\.)*"|\S+)')


def _parse_logfmt(line):
    fields = {}
    for match in _LOGFMT_FIELD.finditer(line):
        raw = match.group(2)
        try:
            value = json.loads(raw) if raw.startswith('"') else raw
        except json.JSONDecodeError:
            value = raw
        fields[match.group(1)] = value
    return fields


def _records(path):
    return [
        _parse_logfmt(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _json_records(path):
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _debug(tmp_path, **options):
    defaults = {
        "file": tmp_path / "debug.log",
        "capture": None,
        "hud_visible": False,
        "log_visible": False,
        "hotkeys": False,
    }
    defaults.update(options)
    return Debug(**defaults)


def _has_ink(surface):
    return any(pygame.image.tobytes(surface, "RGB"))


def test_disabled_session_does_no_work(tmp_path):
    calls = []
    surface = pygame.Surface((32, 32))
    debug = _debug(tmp_path, enabled=False)

    debug.log("value %s", Lazy(lambda: calls.append("log") or 7))
    debug.event("state", payload=Lazy(lambda: calls.append("event") or {"hp": 3}))
    debug.watch("player", lambda: calls.append("watch") or (1, 2))
    debug.rect((0, 0, 10, 10), "red")
    debug.render(surface)
    debug.close()

    assert calls == []
    assert debug.entries == ()
    assert debug.pending_draws == 0
    assert not (tmp_path / "debug.log").exists()


def test_filtered_level_does_not_touch_lazy_values(tmp_path):
    calls = []
    debug = _debug(tmp_path, level="warning")
    debug.info("hidden %s", Lazy(lambda: calls.append("log") or 1))
    debug.event("hidden", payload=Lazy(lambda: calls.append("event") or {"hp": 1}))
    assert calls == []
    debug.warning("shown")
    debug.close()

    records = _records(tmp_path / "debug.log")
    assert len(records) == 1
    assert records[0]["level"] == "warning"


def test_session_coalesces_and_writes_summary(tmp_path):
    debug = _debug(tmp_path)
    for index in range(3):
        debug.event("enemy.hit", level="info", key="enemy", id=index, hp=3)
    debug.log("spawned %d", 5, level="info")

    hit_entry = next(entry for entry in debug.entries if entry.event == "enemy.hit")
    assert hit_entry.count == 3
    debug.close()

    records = _records(tmp_path / "debug.log")
    hits = [r for r in records if r["event"] == "enemy.hit" and "kind" not in r]
    summaries = [
        r for r in records if r["event"] == "enemy.hit" and r.get("kind") == "summary"
    ]
    spawns = [r for r in records if r["event"] == "log" and "spawned" in r["msg"]]

    assert len(hits) == 1
    assert hits[0]["count"] == "1"
    assert hits[0]["total"] == "1"
    assert json.loads(hits[0]["data"]) == {"id": 0, "hp": 3}
    assert len(summaries) == 1
    assert summaries[0]["count"] == "2"
    assert summaries[0]["total"] == "3"
    assert json.loads(summaries[0]["data"]) == {"id": 2, "hp": 3}
    assert len(spawns) == 1
    assert spawns[0]["count"] == "1"
    assert spawns[0]["msg"] == "spawned 5"


def test_window_mode_emits_repeat_lines(tmp_path):
    debug = _debug(tmp_path, coalesce="window", coalesce_window=0)
    for index in range(3):
        debug.event("tick", level="info", index=index)
    debug.close()

    records = [r for r in _records(tmp_path / "debug.log") if r["event"] == "tick"]
    assert [r["count"] for r in records] == ["1", "1", "1"]
    assert [r["total"] for r in records] == ["1", "2", "3"]
    assert [r.get("kind") for r in records] == [None, "repeat", "repeat"]


def test_jsonl_output_is_native(tmp_path):
    debug = _debug(tmp_path, file_format="jsonl")
    for hp, tags in ((3, ["a", "b"]), (2, ["a"])):
        debug.event("snapshot", level="info", key="snapshot", payload={"hp": hp, "tags": tags})
    debug.close()

    records = _json_records(tmp_path / "debug.log")
    first = records[0]
    summary = records[-1]
    assert first["event"] == "snapshot"
    assert first["data"]["payload"]["hp"] == 3
    assert first["count"] == 1
    assert summary["kind"] == "summary"
    assert summary["count"] == 1
    assert summary["total"] == 2
    assert summary["data"]["payload"]["hp"] == 2


def test_lazy_values_are_only_evaluated_when_logging(tmp_path):
    calls = []

    def value():
        calls.append(1)
        return 42

    debug = _debug(tmp_path, file_format="jsonl")
    debug.log("value=%s", Lazy(value), level="info")
    debug.event("state", level="info", payload=Lazy(lambda: {"hp": 7}))
    assert calls == [1]
    debug.close()

    records = _json_records(tmp_path / "debug.log")
    assert records[0]["msg"] == "value=42"
    assert records[1]["data"]["payload"] == {"hp": 7}


def test_level_filter_applies_to_file_and_console(tmp_path):
    debug = _debug(tmp_path, level="warning")
    debug.debug("hidden")
    debug.info("also hidden")
    debug.warning("shown %d", 1)
    debug.close()

    records = _records(tmp_path / "debug.log")
    assert len(records) == 1
    assert records[0]["level"] == "warning"
    assert records[0]["msg"] == "shown 1"


def test_catch_logs_and_can_swallow(tmp_path):
    debug = _debug(tmp_path, file_format="jsonl")
    with debug.catch("load level", reraise=False):
        raise ValueError("boom")

    with pytest.raises(RuntimeError):
        with debug.catch("strict"):
            raise RuntimeError("nope")

    debug.close()
    records = [r for r in _json_records(tmp_path / "debug.log") if r["event"] == "exception"]
    assert records
    assert any(r["data"]["type"] == "ValueError" for r in records)
    assert any(r["data"]["type"] == "RuntimeError" for r in records)


def test_watch_provider_is_lazy_and_not_called_when_hud_hidden(tmp_path):
    calls = []
    debug = _debug(tmp_path)
    debug.watch("player/pos", lambda: calls.append(1) or (3, 4))
    surface = pygame.Surface((320, 200))

    debug.render(surface)
    assert calls == []
    assert debug.watch_values == {}

    debug.hud_visible = True
    debug.render(surface)
    assert calls == [1]
    assert debug.watch_values["player/pos"] == "(3, 4)"
    debug.close()


def test_watch_error_is_contained_and_reported_once(tmp_path):
    state = {"broken": True}

    def provider():
        if state["broken"]:
            raise ValueError("bad watch")
        return 7

    debug = _debug(tmp_path, hud_visible=True)
    debug.watch("bad", provider)
    surface = pygame.Surface((320, 200))

    debug.render(surface)
    debug.render(surface)
    assert debug.watch_values["bad"] == "!error"
    warnings = [entry for entry in debug.entries if entry.event == "debug.warning"]
    assert len(warnings) == 1
    assert warnings[0].count == 1

    state["broken"] = False
    debug.render(surface)
    assert debug.watch_values["bad"] == "7"
    debug.close()


def test_queued_primitives_stack_in_call_order_and_clear(tmp_path):
    debug = _debug(tmp_path)
    surface = pygame.Surface((40, 40))
    surface.fill((0, 0, 0))

    debug.rect((0, 0, 20, 20), (255, 0, 0), width=0)
    debug.rect((0, 0, 20, 20), (0, 255, 0), width=0)
    debug.rect((0, 0, 10, 10), (0, 0, 255), width=0)

    assert debug.pending_draws == 3
    debug.render(surface)

    assert surface.get_at((12, 12))[:3] == (0, 255, 0)
    assert surface.get_at((5, 5))[:3] == (0, 0, 255)
    assert debug.pending_draws == 0

    surface.fill((0, 0, 0))
    debug.render(surface)
    assert surface.get_at((12, 12))[:3] == (0, 0, 0)
    debug.close()


def test_mixed_world_and_screen_primitives_keep_queue_order(tmp_path):
    debug = _debug(tmp_path)
    debug.set_world_transform(lambda x, y: (x - 10, y - 10))
    surface = pygame.Surface((40, 40))
    surface.fill((0, 0, 0))

    debug.rect((0, 0, 20, 20), (255, 0, 0), width=0, space="screen")
    debug.rect((10, 10, 20, 20), (0, 255, 0), width=0, space="world")
    debug.render(surface)

    assert surface.get_at((10, 10))[:3] == (0, 255, 0)
    debug.close()


def test_world_space_uses_camera_at_flush_time(tmp_path):
    class Camera:
        def __init__(self):
            self.offset = (0, 0)

    debug = _debug(tmp_path)
    camera = Camera()
    debug.set_camera(camera)
    debug.rect((100, 50, 20, 20), (255, 0, 0), width=0, space="world")

    camera.offset = (90, 40)
    surface = pygame.Surface((100, 100))
    surface.fill((0, 0, 0))
    debug.render(surface)

    assert surface.get_at((15, 15))[:3] == (255, 0, 0)
    assert surface.get_at((5, 5))[:3] == (0, 0, 0)
    debug.close()


def test_shapes_toggled_off_after_queue_are_not_drawn(tmp_path):
    debug = _debug(tmp_path)
    surface = pygame.Surface((32, 32))
    surface.fill((0, 0, 0))

    debug.rect((0, 0, 20, 20), (255, 0, 0), width=0)
    debug.show_shapes = False
    debug.render(surface)

    assert surface.get_at((10, 10))[:3] == (0, 0, 0)
    assert debug.pending_draws == 0
    debug.close()


def test_draw_queue_cap_reports_drops(tmp_path):
    debug = _debug(tmp_path, max_primitives=2)
    surface = pygame.Surface((32, 32))

    for _ in range(5):
        debug.circle((10, 10), 4, (255, 255, 255))
    assert debug.pending_draws == 2
    assert debug.dropped_frame == 3
    assert debug.dropped_draws == 3

    debug.render(surface)
    assert debug.pending_draws == 0
    assert debug.dropped_frame == 0
    assert debug.dropped_draws == 3
    debug.close()


def test_hud_and_log_panel_render(tmp_path):
    debug = _debug(tmp_path, hud_visible=True, log_visible=True, log_tail=4)
    debug.watch("game/score", 42)
    debug.info("hello overlay")
    surface = pygame.Surface((320, 200))
    surface.fill((0, 0, 0))

    debug.render(surface)
    assert _has_ink(surface)
    debug.close()


def test_hud_panel_stacks_above_queued_shapes(tmp_path):
    debug = _debug(tmp_path, hud_visible=True, panel_alpha=255)
    surface = pygame.Surface((320, 200))
    surface.fill((0, 0, 0))

    debug.rect((0, 0, 320, 200), (255, 0, 0), width=0)
    debug.render(surface)

    assert surface.get_at((10, 10))[:3] == (10, 12, 18)
    debug.close()


def test_hud_surfaces_last_error_when_log_panel_hidden(tmp_path):
    debug = _debug(tmp_path, hud_visible=True, log_visible=False)
    debug.error("bad thing")
    lines = debug.overlay._hud_lines()
    assert any("error: log bad thing" in text for text, _ in lines)
    debug.close()


def test_hotkeys_toggle_sections(tmp_path):
    debug = _debug(tmp_path, hotkeys=True, hud_visible=True)
    assert debug.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F3))
    assert not debug.hud_visible
    assert debug.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F4))
    assert debug.log_visible
    assert debug.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F5))
    assert not debug.show_shapes
    assert not debug.handle_event(pygame.event.Event(pygame.KEYUP, key=pygame.K_F3))
    debug.close()


def test_capture_logging_bridge(tmp_path):
    logger_name = "pygkit.tests.debug_bridge"
    logger = logging.getLogger(logger_name)
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.DEBUG)

    debug = _debug(tmp_path, capture=logger_name)
    logger.warning("bridge %d", 3)
    debug.close()
    logger.warning("after close")

    records = _records(tmp_path / "debug.log")
    assert len(records) == 1
    assert records[0]["event"] == logger_name
    assert records[0]["level"] == "warning"
    assert records[0]["msg"] == "bridge 3"


def test_unwritable_log_path_does_not_raise(tmp_path):
    blocked = tmp_path / "blocked"
    blocked.write_text("not a directory", encoding="utf-8")

    debug = Debug(
        file=blocked / "debug.log",
        capture=None,
        hud_visible=False,
        hotkeys=False,
    )
    assert debug.sink_error is not None
    debug.info("still alive")
    debug.close()


def test_excepthook_records_uncaught_exception(tmp_path):
    debug = _debug(tmp_path, file_format="jsonl")
    old_hook = sys.excepthook
    debug.install_excepthook()
    try:
        sys.excepthook(ValueError, ValueError("uncaught"), None)
    finally:
        debug.uninstall_excepthook()

    assert sys.excepthook is old_hook
    debug.close()
    records = [r for r in _json_records(tmp_path / "debug.log") if r["event"] == "uncaught"]
    assert len(records) == 1
    assert records[0]["data"]["type"] == "ValueError"
