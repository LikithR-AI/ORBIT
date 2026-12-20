"""Validation helpers for 1-based discrete indices and integer counts."""

from __future__ import annotations

from numbers import Integral


def require_discrete_integer(
    value: object, name: str, *, minimum: int | None = None
) -> int:
    """Return an integer index/count, rejecting booleans and fractional values."""
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    result = int(value)
    if minimum is not None and result < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {result}")
    return result