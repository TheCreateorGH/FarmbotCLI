"""
Helper for Formatting
"""

from datetime import datetime


def fmt_position(pos: dict) -> str:
    def f(axis: str) -> str:
        v = pos.get(axis)
        return f"{v:.1f}" if isinstance(v, (int, float)) else "?"

    return f"X {f('x')}   Y {f('y')}   Z {f('z')}"


def fmt_duration(seconds) -> str:
    if not isinstance(seconds, (int, float)):
        return "?"
    seconds = int(seconds)
    d, rem = divmod(seconds, 86400)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    return (f"{d}d " if d else "") + f"{h:02d}:{m:02d}:{s:02d}"


def fmt_time(value) -> str:
    """The API returns timestamps either as epoch numbers or ISO strings."""
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value).strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, str):
        return value[:19].replace("T", " ")
    return "?"
