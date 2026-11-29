# task_a

## reasoning



## content

```python
import re
import string

__all__ = ["parse_duration", "format_duration"]

_UNIT_SECONDS = {
    "w": 604800,
    "d": 86400,
    "h": 3600,
    "m": 60,
    "s": 1,
}
_UNIT_ORDER = ["w", "d", "h", "m", "s"]

# Unit form: one or more <number><unit>, optionally separated by whitespace.
_UNIT_PART = re.compile(r"(\d+)([A-Za-z])")


def parse_duration(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("text must be a str")

    s = text.strip()
    if not s:
        raise ValueError("empty duration")

    # Reject non-ASCII digits and other invalid characters early.
    # Allowed characters: ASCII digits, ASCII letters, colons, whitespace.
    allowed = set(string.digits + string.ascii_letters + ": \t\n\r")
    for ch in s:
        if ch not in allowed:
            raise ValueError(f"invalid character: {ch!r}")

    # Determine form: clock form contains a colon.
    if ":" in s:
        return _parse_clock(s)
    return _parse_unit(s)


def _parse_clock(s: str) -> int:
    parts = s.split(":")
    if len(parts) == 3:
        h, mm, ss = parts
        if not h.isdigit() or not mm.isdigit() or not ss.isdigit():
            raise ValueError("clock fields must be digits")
        if len(mm) != 2 or len(ss) != 2:
            raise ValueError("MM and SS must be exactly two digits")
        mm_v = int(mm)
        ss_v = int(ss)
        if mm_v > 59 or ss_v > 59:
            raise ValueError("clock field out of range")
        return int(h) * 3600 + mm_v * 60 + ss_v
    elif len(parts) == 2:
        m, ss = parts
        if not m.isdigit() or not ss.isdigit():
            raise ValueError("clock fields must be digits")
        if len(ss) != 2:
            raise ValueError("SS must be exactly two digits")
        ss_v = int(ss)
        if ss_v > 59:
            raise ValueError("clock field out of range")
        return int(m) * 60 + ss_v
    else:
        raise ValueError("invalid clock form")


def _parse_unit(s: str) -> int:
    # Find all parts.
    matches = list(_UNIT_PART.finditer(s))
    if not matches:
        raise ValueError("no unit parts found")

    # Ensure the entire string is consumed by the parts (with optional whitespace between).
    # Reconstruct: each match must be contiguous with only whitespace between them.
    pos = 0
    for m in matches:
        if m.start() != pos:
            # There must be only whitespace between previous end and this start.
            gap = s[pos:m.start()]
            if gap.strip() != "":
                raise ValueError("invalid characters between parts")
        pos = m.end()
    if pos != len(s):
        tail = s[pos:]
        if tail.strip() != "":
            raise ValueError("trailing invalid characters")

    total = 0
    seen = set()
    last_idx = -1
    for m in matches:
        num_str, unit_char = m.group(1), m.group(2)
        unit = unit_char.lower()
        if unit not in _UNIT_SECONDS:
            raise ValueError(f"unknown unit: {unit_char!r}")
        if unit in seen:
            raise ValueError(f"repeated unit: {unit!r}")
        idx = _UNIT_ORDER.index(unit)
        if idx <= last_idx:
            raise ValueError("units out of order")
        last_idx = idx
        seen.add(unit)
        total += int(num_str) * _UNIT_SECONDS[unit]
    return total


def format_duration(seconds: int) -> str:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")

    if seconds == 0:
        return "0s"

    parts = []
    for unit in _UNIT_ORDER:
        secs = _UNIT_SECONDS[unit]
        if seconds % secs == 0 or unit == "s":
            val = seconds // secs
            if val > 0:
                parts.append(f"{val}{unit}")
            seconds -= val * secs
        else:
            val = seconds // secs
            if val > 0:
                parts.append(f"{val}{unit}")
            seconds -= val * secs

    return " ".join(parts)
```
