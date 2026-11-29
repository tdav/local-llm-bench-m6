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

_PART_RE = re.compile(r'([0-9]+)([a-zA-Z])')


def parse_duration(text):
    if not isinstance(text, str):
        raise TypeError('text must be a string')
    s = text.strip()
    if not s:
        raise ValueError('empty string')

    # Clock form: 1 or 2 colons
    colon_count = s.count(':')
    if colon_count == 2:
        parts = s.split(':')
        if len(parts) != 3:
            raise ValueError('invalid clock form')
        h_str, mm_str, ss_str = parts
        if not (re.fullmatch(r'[0-9]+', h_str) and re.fullmatch(r'[0-9]{2}', mm_str) and re.fullmatch(r'[0-9]{2}', ss_str)):
            raise ValueError('invalid clock form')
        mm = int(mm_str)
        ss = int(ss_str)
        if mm > 59 or ss > 59:
            raise ValueError('clock field out of range')
        return int(h_str) * 3600 + mm * 60 + ss
    if colon_count == 1:
        parts = s.split(':')
        if len(parts) != 2:
            raise ValueError('invalid clock form')
        m_str, ss_str = parts
        if not (re.fullmatch(r'[0-9]+', m_str) and re.fullmatch(r'[0-9]{2}', ss_str)):
            raise ValueError('invalid clock form')
        ss = int(ss_str)
        if ss > 59:
            raise ValueError('clock field out of range')
        return int(m_str) * 60 + ss
    if colon_count > 2:
        raise ValueError('invalid clock form')

    # Unit form: optional spaces between parts
    idx = 0
    length = len(s)
    total = 0
    last_order = -1
    seen = set()
    while idx < length:
        if s[idx] == ' ':
            # skip spaces, but require not at end
            j = idx
            while j < length and s[j] == ' ':
                j += 1
            if j >= length:
                raise ValueError('trailing whitespace')
            idx = j
            continue
        m = _PART_RE.match(s, idx)
        if not m:
            raise ValueError('invalid unit form')
        num_str, unit = m.group(1), m.group(2).lower()
        order = 'wdhms'.index(unit)
        if order <= last_order:
            raise ValueError('unit out of order or repeated')
        seen.add(unit)
        last_order = order
        total += int(num_str) * _UNIT_SECONDS[unit]
        idx = m.end()
    return total


def format_duration(seconds):
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError('seconds must be an int')
    if seconds < 0:
        raise ValueError('seconds must be non-negative')
    if seconds == 0:
        return '0s'
    remaining = seconds
    parts = []
    for unit, value in (('w', 604800), ('d', 86400), ('h', 3600), ('m', 60), ('s', 1)):
        q, remaining = divmod(remaining, value)
        if q:
            parts.append(f'{q}{unit}')
    return ' '.join(parts)
```
