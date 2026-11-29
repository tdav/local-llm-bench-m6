# task_a

## reasoning



## content

```python
"""
Module: duration.py

Provides two functions:
    parse_duration(text) -> int
        Parses a human-readable duration string into total seconds.
    format_duration(seconds) -> str
        Formats an integer number of seconds back into the canonical unit form.
"""

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

UNIT_ORDER = ("w", "d", "h", "m", "s")
UNIT_TO_SECONDS = {
    "w": 604800,
    "d": 86400,
    "h": 3600,
    "m": 60,
    "s": 1,
}

# ---------------------------------------------------------------------------
# parse_duration
# ---------------------------------------------------------------------------

def parse_duration(text: str) -> int:
    """
    Convert a duration string into total seconds.

    Accepted forms (case-insensitive):
        * Unit form: one or more parts ``<number><unit>`` separated by whitespace.
          <number> is ASCII digits only, no sign, no decimal point.
          Units are w, d, h, m, s in that order; each may appear at most once.

        * Clock form: ``H:MM:SS`` or ``M:SS``.
          H and M are one or more ASCII digits. MM/SS must be exactly two digits.
          In ``H:MM:SS``, MM is 00–59 and SS is 00–59; in ``M:SS`` only SS has a range.

    Raises ValueError for:
        * empty / whitespace-only input,
        * non-string input (TypeError),
        * negative or decimal numbers,
        * unknown units,
        * repeated units,
        * wrong unit order,
        * missing number/unit pairs,
        * out-of-range clock fields,
        * wrong digit counts in clock form.

    Raises TypeError for:
        * non-string input that is not ``str`` (e.g. int, float).

    Examples
    --------
        >>> parse_duration("1h30m")
        5400
        >>> parse_duration("2d 4h")
        7200
        >>> parse_duration("45S")
        45
        >>> parse_duration("1w 0d 3s")
        604803
        >>> parse_duration("H:30:00")
        1800
        >>> parse_duration("90:00")
        5400
    """
    if not isinstance(text, str):
        raise TypeError(f"Expected str, got {type(text).__name__}")

    text = text.strip()
    if not text:
        raise ValueError("Empty or whitespace-only string")

    # ---- Clock form detection ------------------------------------------------
    # A clock form contains exactly one colon.
    if ":" in text:
        parts = text.split(":")
        if len(parts) == 2 and all(p.isdigit() for p in parts):
            h_str, m_str = parts
            if len(h_str) != 1 or not h_str.isdigit():
                raise ValueError(f"Invalid hour part: {h_str!r}")
            if len(m_str) != 2 or not m_str.isdigit():
                raise ValueError(f"Invalid minute part: {m_str!r}")

            # Validate ranges
            h = int(h_str)
            m = int(m_str)

            if h < 0:
                raise ValueError("Negative hour in clock form")
            if m > 59:
                raise ValueError(f"Minute out of range (max 59): {m}")
            if m < 0 or m > 59:
                raise ValueError(f"Minute out of range (min 0, max 59): {m}")

            return h * 3600 + m

        # Try three-part form H:MM:SS
        parts = text.split(":")
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            h_str, mm_str, ss_str = parts
            if not (len(h_str) == 1 or len(h_str) > 1 and h_str.isdigit()) \
                    or not (len(mm_str) == 2 and mm_str.isdigit()) \
                    or not (len(ss_str) == 2 and ss_str.isdigit()):
                raise ValueError(f"Invalid clock form: {text!r}")

            # Validate ranges
            h = int(h_str)
            if h < 0:
                raise ValueError("Negative hour in clock form")
            mm = int(mm_str)
            ss = int(ss_str)

            if mm > 59 or mm < 0:
                raise ValueError(f"Minute out of range (max 59): {mm}")
            if ss > 59 or ss < 0:
                raise ValueError(f"Second out of range (max 59): {ss}")

            return h * 3600 + mm * 60 + ss

    # ---- Unit form -----------------------------------------------------------
    tokens = text.split()
    if len(tokens) != len(UNIT_ORDER):
        raise ValueError(
            f"Expected exactly {len(UNIT_ORDER)} unit parts, got {len(tokens)}"
        )

    total = 0
    for token in tokens:
        # Must be a number immediately followed by an allowed unit.
        if not re.fullmatch(r"\d+", token):
            raise ValueError(f"Invalid token: {token!r}")
        num_str, unit = token.split()
        if len(num_str) != 1 or not num_str.isdigit():
            raise ValueError(f"Number must be a single ASCII digit: {num_str!r}")

        if unit.lower() not in UNIT_TO_SECONDS:
            raise ValueError(f"Unknown unit: {unit!r}")
        total += int(num_str) * UNIT_TO_SECONDS[unit.lower()]

    return total


# ---------------------------------------------------------------------------
# format_duration
# ---------------------------------------------------------------------------

def format_duration(seconds: int) -> str:
    """
    Convert an integer number of seconds into the canonical unit form.

    The output is a string like ``"1h 30m"``. Zero is rendered as ``"0s"``.
    Components are emitted in order w, d, h, m, s; each component is written
    as ``<number><unit>`` (lowercase) and joined by a single space.

    Raises TypeError for non-integer input (bool is explicitly rejected).

    Examples
    --------
        >>> format_duration(0)
        '0s'
        >>> format_duration(5400)
        '1h 30m'
        >>> format_duration(694861)
        '1w 1d 1h 1m 1s'
        >>> format_duration(59)
        '59s'
    """
    if not isinstance(seconds, int):
        raise TypeError(f"Expected int, got {type(seconds).__name__}")

    # Handle zero
    if seconds == 0:
        return "0s"

    result = []
    for unit in UNIT_ORDER:
        secs = seconds // UNIT_TO_SECONDS[unit]
        if secs > 0:
            result.append(f"{secs}{unit.lower()}")

    return " ".join(result)


# ---------------------------------------------------------------------------
# Self-test (executed only when run as a script)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import sys

    test_cases = [
        ("1h30m", 5400),
        ("2d 4h", 7200),
        ("45S", 45),
        ("1w 0d 3s", 604803),
        ("H:30:00", 1800),
        ("90:00", 5400),
        ("100:00:00", 360000),
        ("0:05", 5),
        ("1:59:59", 3599),
    ]

    for text, expected in test_cases:
        got = parse_duration(text)
        assert got == expected, f"parse_duration({text!r}) = {got}, expected {expected}"
        assert format_duration(got) == str(expected), (
            f"format_duration({got}) = {format_duration(got)!r}, "
            f"expected {str(expected)!r}"
        )

    # Edge cases
    edge_cases = [
        ("", ValueError),
        ("   ", ValueError),
        (123, TypeError),
        ("1.5h", ValueError),
        ("-2m", ValueError),
        ("w", ValueError),  # missing number
        ("2w", ValueError),  # repeated unit
        ("h w", ValueError),  # wrong order
        ("1x", ValueError),   # unknown unit
        ("1a", ValueError),   # unknown unit
        ("1h30m extra", ValueError),
        ("H:60:00", ValueError),  # minute out of range
        ("90:61", ValueError),    # second out of range
        ("0.5s", ValueError),     # decimal number
        ("-1h", ValueError),      # negative
        ("1w2d", ValueError),     # missing separator between unit and number
    ]

    for inp, exc in edge_cases:
        try:
            parse_duration(inp)
            assert False, f"parse_duration({inp!r}) should have raised"
        except exc:
            pass

    print("All tests passed.")
```
