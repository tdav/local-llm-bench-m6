Write a single self-contained Python 3 module (standard library only) that implements the two functions below. Reply with the complete module in ONE ```python code block. No explanations outside the code block are needed.

## `parse_duration(text: str) -> int`

Returns the total number of seconds. Leading and trailing whitespace is ignored. Two input forms are accepted:

1. **Unit form**: one or more parts `<number><unit>`, optionally separated by whitespace (e.g. `"1h30m"`, `"2d 4h"`, `"45S"`, `"1w 0d 3s"`).
   - `<number>` is one or more ASCII digits (leading zeros allowed). No sign, no decimal point, no whitespace between the number and its unit.
   - Units (case-insensitive): `w` = 604800 s, `d` = 86400 s, `h` = 3600 s, `m` = 60 s, `s` = 1 s.
   - Each unit may appear at most once, and units must appear in the order w, d, h, m, s (some may be skipped).
2. **Clock form**: `H:MM:SS` or `M:SS`.
   - `H` and `M` are one or more ASCII digits. `MM` and `SS` are exactly two digits.
   - In `H:MM:SS`, `MM` must be 00–59 and `SS` must be 00–59. In `M:SS`, `M` may be any non-negative integer (e.g. `"90:00"` = 5400) and `SS` must be 00–59.
   - Examples: `"1:30:00"` → 5400, `"0:05"` → 5, `"100:00:00"` → 360000.

Anything else raises `ValueError`: empty or whitespace-only string, negative or decimal numbers, unknown units, repeated units, wrong unit order, a number without a unit, a unit without a number, out-of-range clock fields, wrong number of clock digits, mixed forms, non-ASCII digits, and non-`str` input (raise `ValueError` or `TypeError` for non-strings).

## `format_duration(seconds: int) -> str`

The inverse of the unit form: returns `"0s"` for 0; otherwise the non-zero components in the order w, d, h, m, s, each written as `<number><unit>` in lowercase and joined by a single space. Examples: 5400 → `"1h 30m"`, 694861 → `"1w 1d 1h 1m 1s"`, 59 → `"59s"`, 604800 → `"1w"`.

Raises `ValueError` for negative numbers, and `TypeError` for anything that is not an `int` (note: `bool` is not accepted, it must raise `TypeError`).

`parse_duration(format_duration(n)) == n` must hold for every non-negative int `n`.
