# task_a

## reasoning



## content

```python
import re


def parse_duration(text: str) -> int:
    if not isinstance(text, str):
        raise TypeError("expected a string")
    s = text.strip()
    if not s:
        raise ValueError("empty duration")

    # Try clock form first
    m = re.fullmatch(r'(\d+):(\d\d)', s)
    if m:
        minutes = int(m.group(1))
        seconds = int(m.group(2))
        if seconds > 59:
            raise ValueError("seconds out of range")
        return minutes * 60 + seconds

    m = re.fullmatch(r'(\d+):(\d\d):(\d\d)', s)
    if m:
        hours = int(m.group(1))
        minutes = int(m.group(2))
        seconds = int(m.group(3))
        if minutes > 59 or seconds > 59:
            raise ValueError("minutes or seconds out of range")
        return hours * 3600 + minutes * 60 + seconds

    # Unit form
    pattern = r'(?:\s*(\d+[wdhms]))+'
    mm = re.fullmatch(pattern, s)
    if not mm:
        raise ValueError("invalid unit form")

    total = 0
    seen = set()
    order = {'w': 0, 'd': 1, 'h': 2, 'm': 3, 's': 4}
    last_order = -1
    for num_str, unit in re.findall(r'(\d+)([wdhms])', s):
        u = unit.lower()
        if u in seen:
            raise ValueError(f"repeated unit {u}")
        if order[u] <= last_order:
            raise ValueError("wrong unit order")
        last_order = order[u]
        seen.add(u)
        total += int(num_str) * {
            'w': 604800,
            'd': 86400,
            'h': 3600,
            'm': 60,
            's': 1,
        }[u]
    return total


def format_duration(seconds: int) -> str:
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("expected an int")
    if seconds < 0:
        raise ValueError("negative duration")
    if seconds == 0:
        return "0s"

    w = seconds // 604800
    rem = seconds % 604800
    d = rem // 86400
    rem %= 86400
    h = rem // 3600
    rem %= 3600
    mn = rem // 60
    sec = rem % 60

    parts = []
    if w:
        parts.append(f"{w}w")
    if d:
        parts.append(f"{d}d")
    if h:
        parts.append(f"{h}h")
    if mn:
        parts.append(f"{mn}m")
    if sec:
        parts.append(f"{sec}s")
    return " ".join(parts)
```
