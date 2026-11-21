from __future__ import annotations

from typing import Any, Callable, Generic, TypeVar

T = TypeVar("T")


class Lazy(Generic[T]):
    """Defer a value until a debug consumer actually needs it."""

    __slots__ = ("_factory",)

    def __init__(self, factory: Callable[[], T]) -> None:
        if not callable(factory):
            raise TypeError(f"factory must be callable, got {type(factory).__name__}")
        self._factory = factory

    def get(self) -> T:
        return self._factory()

    def __repr__(self) -> str:
        return "<Lazy>"


def lazy(factory: Callable[[], T]) -> Lazy[T]:
    return Lazy(factory)


def resolve(value: Any) -> Any:
    if isinstance(value, Lazy):
        return value.get()
    return value


def _truncate(text: str, max_len: int) -> str:
    if max_len < 0:
        return text
    if len(text) <= max_len:
        return text
    if max_len <= 3:
        return text[:max_len]
    return text[: max_len - 3] + "..."


def safe_str(value: Any, max_len: int = 240) -> str:
    try:
        text = str(resolve(value))
    except Exception as exc:
        text = f"<str error: {type(exc).__name__}: {exc}>"
    return _truncate(text, max_len)


def safe_repr(value: Any, max_len: int = 240) -> str:
    try:
        text = repr(resolve(value))
    except Exception as exc:
        text = f"<repr error: {type(exc).__name__}: {exc}>"
    return _truncate(text, max_len)


__all__ = ["Lazy", "lazy", "resolve", "safe_repr", "safe_str"]
