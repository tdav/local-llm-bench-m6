# task_a

## reasoning



## content

```python
import re

_UNIT_SECONDS = {'w': 604800, 'd': 86400, 'h': 3600, 'm': 60, 's': 1}
_ORDER = ['w', 'd', 'h', 'm', 's']

def parse_duration(text):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    s = text.strip()
    if not s:
        raise ValueError("empty input")
    if ':' in s:
        # Clock form
        parts = s.split(':')
        if len(parts) == 3:
            h_part, m_part, s_part = parts
            if not re.fullmatch(r'[0-9]+', h_part):
                raise ValueError("invalid hours")
            if not re.fullmatch(r'[0-9]{2}', m_part) or not re.fullmatch(r'[0-9]{2}', s_part):
                raise ValueError("invalid minutes/seconds")
            m_val = int(m_part); s_val = int(s_part)
            if m_val > 59 or s_val > 59:
                raise ValueError("clock component out of range")
            return int(h_part) * 3600 + m_val * 60 + s_val
        elif len(parts) == 2:
            m_part, s_part = parts
            if not re.fullmatch(r'[0-9]+', m_part):
                raise ValueError("invalid minutes")
            if not re.fullmatch(r'[0-9]{2}', s_part):
                raise ValueError("invalid seconds")
            s_val = int(s_part)
            if s_val > 59:
                raise ValueError("seconds out of range")
            return int(m_part) * 60 + s_val
        else:
            raise ValueError("invalid clock form")
    # Unit form
    tokens = s.split()
    total = 0
    prev_idx = -1
    for tok in tokens:
        m = re.fullmatch(r'([0-9]+)([A-Za-z])', tok)
        if not m:
            raise ValueError("invalid token")
        num = int(m.group(1))
        unit = m.group(2).lower()
        idx = _ORDER.index(unit)
        if idx <= prev_idx:
            raise ValueError("units out of order or repeated")
        prev_idx = idx
        total += num * _UNIT_SECONDS[unit]
    return total

def format_duration(seconds):
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("negative seconds")
    if seconds == 0:
        return "0s"
    parts = []
    remaining = seconds
    for unit in _ORDER:
        u = _UNIT_SECONDS[unit]
        val, remaining = divmod(remaining, u)
        if val:
            parts.append(f"{val}{unit}")
    return " ".join(parts)
```
