import re

_UNITS = [("w", 604800), ("d", 86400), ("h", 3600), ("m", 60), ("s", 1)]
_UNIT_RE = re.compile(
    r"(?:([0-9]+)w\s*)?(?:([0-9]+)d\s*)?(?:([0-9]+)h\s*)?(?:([0-9]+)m\s*)?(?:([0-9]+)s)?",
    re.IGNORECASE | re.ASCII,
)
_CLOCK3 = re.compile(r"([0-9]+):([0-9]{2}):([0-9]{2})", re.ASCII)
_CLOCK2 = re.compile(r"([0-9]+):([0-9]{2})", re.ASCII)


def parse_duration(text):
    if not isinstance(text, str):
        raise TypeError("text must be str")
    t = text.strip()
    if not t:
        raise ValueError("empty")
    m = _CLOCK3.fullmatch(t)
    if m:
        h, mm, ss = map(int, m.groups())
        if mm > 59 or ss > 59:
            raise ValueError("out of range")
        return h * 3600 + mm * 60 + ss
    m = _CLOCK2.fullmatch(t)
    if m:
        mm, ss = map(int, m.groups())
        if ss > 59:
            raise ValueError("out of range")
        return mm * 60 + ss
    m = _UNIT_RE.fullmatch(t)
    if not m or not any(m.groups()) or t[-1].isspace():
        raise ValueError("bad duration")
    return sum(int(g) * mult for g, (_, mult) in zip(m.groups(), _UNITS) if g)


def format_duration(seconds):
    if type(seconds) is not int:
        raise TypeError("int required")
    if seconds < 0:
        raise ValueError("negative")
    if seconds == 0:
        return "0s"
    parts = []
    for unit, mult in _UNITS:
        q, seconds = divmod(seconds, mult)
        if q:
            parts.append(f"{q}{unit}")
    return " ".join(parts)
