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

_UNIT_PART_RE = re.compile(r'^(\d+)([a-zA-Z])$')
_CLOCK_RE = re.compile(r'^(\d+):(\d{2})(?::(\d{2}))?$')


def parse_duration(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("text must be a str")

    text = text.strip()
    if not text:
        raise ValueError("empty duration")

    # Try clock form first if it contains a colon
    if ':' in text:
        m = _CLOCK_RE.match(text)
        if not m:
            raise ValueError(f"invalid clock form: {text!r}")
        first = m.group(1)
        second = m.group(2)
        third = m.group(3)

        if third is not None:
            # H:MM:SS
            h = int(first)
            mm = int(second)
            ss = int(third)
            if mm > 59 or ss > 59:
                raise ValueError(f"out-of-range clock fields: {text!r}")
            return h * 3600 + mm * 60 + ss
        else:
            # M:SS
            minutes = int(first)
            ss = int(second)
            if ss > 59:
                raise ValueError(f"out-of-range clock fields: {text!r}")
            return minutes * 60 + ss

    # Unit form
    # Split into parts. Each part must be <number><unit> with no whitespace inside.
    # Parts are separated by whitespace.
    parts = text.split()
    if not parts:
        raise ValueError("empty duration")

    total = 0
    seen_units = set()
    last_index = -1

    for part in parts:
        m = _UNIT_PART_RE.match(part)
        if not m:
            raise ValueError(f"invalid unit part: {part!r}")
        num_str, unit_char = m.group(1), m.group(2).lower()
        if unit_char not in _UNIT_SECONDS:
            raise ValueError(f"unknown unit: {unit_char!r}")
        if unit_char in seen_units:
            raise ValueError(f"repeated unit: {unit_char!r}")
        unit_index = _UNIT_ORDER.index(unit_char)
        if unit_index <= last_index:
            raise ValueError(f"wrong unit order: {unit_char!r}")
        last_index = unit_index
        seen_units.add(unit_char)
        total += int(num_str) * _UNIT_SECONDS[unit_char]

    return total


def format_duration(seconds: int) -> str:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("seconds must be non-negative")

    if seconds == 0:
        return "0s"

    remaining = seconds
    components = []
    for unit in _UNIT_ORDER:
        secs_per_unit = _UNIT_SECONDS[unit]
        if remaining >= secs_per_unit:
            count = remaining // secs_per_unit
            remaining %= secs_per_unit
            components.append(f"{count}{unit}")

    return " ".join(components)
```
