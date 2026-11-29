"""Parse and format durations."""

import re

_SECONDS = {"w": 604800, "d": 86400, "h": 3600, "m": 60, "s": 1}
_ORDER = {"w": 0, "d": 1, "h": 2, "m": 3, "s": 4}
_TOKEN_RE = re.compile(r"([0-9]+)([wdhms])", re.IGNORECASE)
_DIGITS_RE = re.compile(r"[0-9]+")
_TWO_DIGITS_RE = re.compile(r"[0-9]{2}")


def parse_duration(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    s = text.strip()
    if not s:
        raise ValueError("empty duration")
    if ":" in s:
        return _parse_clock(s)
    return _parse_units(s)


def _parse_units(s: str) -> int:
    total = 0
    prev_order = -1
    seen = set()
    for token in s.split():
        match = _TOKEN_RE.fullmatch(token)
        if match is None:
            raise ValueError("invalid unit part")
        number_text, unit = match.groups()
        unit = unit.lower()
        order = _ORDER[unit]
        if order in seen:
            raise ValueError("repeated unit")
        if order <= prev_order:
            raise ValueError("units out of order")
        seen.add(order)
        prev_order = order
        total += int(number_text) * _SECONDS[unit]
    return total


def _parse_clock(s: str) -> int:
    parts = s.split(":")
    if len(parts) == 2:
        m_text, ss_text = parts
        if _DIGITS_RE.fullmatch(m_text) is None:
            raise ValueError("invalid minutes field")
        if _TWO_DIGITS_RE.fullmatch(ss_text) is None:
            raise ValueError("invalid seconds field")
        seconds = int(ss_text)
        if seconds > 59:
            raise ValueError("seconds out of range")
        return int(m_text) * 60 + seconds
    if len(parts) == 3:
        h_text, m_text, s_text = parts
        if _DIGITS_RE.fullmatch(h_text) is None:
            raise ValueError("invalid hours field")
        if _TWO_DIGITS_RE.fullmatch(m_text) is None:
            raise ValueError("invalid minutes field")
        if _TWO_DIGITS_RE.fullmatch(s_text) is None:
            raise ValueError("invalid seconds field")
        minutes = int(m_text)
        seconds = int(s_text)
        if minutes > 59 or seconds > 59:
            raise ValueError("clock fields out of range")
        return int(h_text) * 3600 + minutes * 60 + seconds
    raise ValueError("invalid clock form")


def format_duration(seconds: int) -> str:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    if seconds == 0:
        return "0s"
    parts = []
    remaining = seconds
    for unit in ("w", "d", "h", "m", "s"):
        component, remaining = divmod(remaining, _SECONDS[unit])
        if component:
            parts.append(f"{component}{unit}")
    return " ".join(parts)
