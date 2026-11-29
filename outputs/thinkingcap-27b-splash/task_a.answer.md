# task_a

## reasoning



## content

```python
import re

_UNIT_SECONDS = {
    'w': 604800,
    'd': 86400,
    'h': 3600,
    'm': 60,
    's': 1,
}

_UNIT_ORDER = ['w', 'd', 'h', 'm', 's']

# Unit form: one or more parts <digits><unit>, optionally separated by whitespace
_UNIT_PART_RE = re.compile(r'^([0-9]+)([wWdDhHmMsS])$')
_UNIT_FORM_RE = re.compile(r'^([0-9]+[wWdDhHmMsS])(\s+[0-9]+[wWdDhHmMsS])*$')

# Clock form: H:MM:SS or M:SS
_CLOCK_HMS_RE = re.compile(r'^([0-9]+):([0-9]{2}):([0-9]{2})$')
_CLOCK_MS_RE = re.compile(r'^([0-9]+):([0-9]{2})$')


def parse_duration(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("input must be a string")

    text = text.strip()
    if not text:
        raise ValueError("empty string")

    # Try clock form first (contains colons)
    if ':' in text:
        m = _CLOCK_HMS_RE.match(text)
        if m:
            h = int(m.group(1))
            mm = int(m.group(2))
            ss = int(m.group(3))
            if mm > 59 or ss > 59:
                raise ValueError("out-of-range clock field")
            return h * 3600 + mm * 60 + ss

        m = _CLOCK_MS_RE.match(text)
        if m:
            mins = int(m.group(1))
            ss = int(m.group(2))
            if ss > 59:
                raise ValueError("out-of-range clock field")
            return mins * 60 + ss

        raise ValueError("invalid clock format")

    # Unit form
    if not _UNIT_FORM_RE.match(text):
        raise ValueError("invalid unit format")

    # Parse individual parts
    parts = text.split()
    total = 0
    seen_units = set()
    last_index = -1

    for part in parts:
        m = _UNIT_PART_RE.match(part)
        if not m:
            raise ValueError(f"invalid part: {part}")
        num = int(m.group(1))
        unit = m.group(2).lower()

        if unit in seen_units:
            raise ValueError(f"repeated unit: {unit}")

        idx = _UNIT_ORDER.index(unit)
        if idx <= last_index:
            raise ValueError(f"wrong unit order: {unit}")
        last_index = idx
        seen_units.add(unit)

        total += num * _UNIT_SECONDS[unit]

    return total


def format_duration(seconds: int) -> str:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("input must be an int")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")

    if seconds == 0:
        return "0s"

    parts = []
    remaining = seconds

    for unit in _UNIT_ORDER:
        secs = _UNIT_SECONDS[unit]
        count, remaining = divmod(remaining, secs)
        if count > 0:
            parts.append(f"{count}{unit}")

    return " ".join(parts)
```
