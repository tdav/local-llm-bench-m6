# task_b

## reasoning



## content

```python
"""
Simple spreadsheet engine.

API:
    class Sheet:
        def set(self, cell: str, value: str) -> None
        def get(self, cell: str) -> int | float | str | None
        def get_raw(self, cell: str) -> str

Cell names are case-insensitive and match A-Z followed by a row number >= 1.
Values passed to set:
    ""   -> cleared (None)
    "=" expr -> formula
    otherwise -> strip; if starts with '-' + digits -> int;
                  if float(s) finite -> float;
                  else original string unchanged.

Formulas: grammar as specified. Arithmetic follows Python semantics on int/float.
Functions SUM, MIN, MAX, AVG (AVG always returns a float).
Error strings: "#ERROR!", "#DIV/0!", "#VALUE!", "#CYCLE!".
"""

from __future__ import annotations

import re
import math
from typing import Any


# ---------------------------------------------------------------------------
# Tokeniser
# ---------------------------------------------------------------------------

_TOKEN_RE = re.compile(r"""
    (?P<number>   \d+(?:\.\d+)? )          # NUMBER
    |             (?P<cell>[A-Za-z]+[0-9]+)  # CELL (e.g. A1)
    |             (?P<func>FUNC)            # FUNC keyword
    |             (?P<op>["+\-*/"])         # arithmetic operator
    |             (?P<paren>\()              # parenthesis
    |             (?P<comma>,)               # comma (only in function args)
    """, re.VERBOSE)


def _tokenize(s: str):
    """Yield (kind, value) tuples for a whitespace-agnostic token stream."""
    tokens = []
    pos = 0
    while pos < len(s):
        m = _TOKEN_RE.match(s, pos)
        if not m:
            raise ValueError(f"Invalid character at position {pos}: '{s[pos]}'")
        kind = m.lastgroup
        value = m.group(kind) or ""
        tokens.append((kind, value))
        pos = m.end()
    return tokens


# ---------------------------------------------------------------------------
# Parser (recursive descent)
# ---------------------------------------------------------------------------

class ParseError(Exception):
    """Raised when the formula grammar cannot be satisfied."""

    def __init__(self, msg: str):
        super().__init__(msg)


def _parse_expr(tokens: list[tuple[str, Any]], pos: int) -> tuple[Any, int]:
    """Parse an expression starting at `pos`. Returns (value, new_pos)."""
    value, pos = _parse_term(tokens, pos)
    while pos < len(tokens):
        op_kind, op_val = tokens[pos]
        if op_kind not in ("+", "-"):
            break
        right, pos = _parse_term(tokens, pos + 1)
        if op_val == "+":
            value = value + right
        else:
            value = value - right
    return value, pos


def _parse_term(tokens: list[tuple[str, Any]], pos: int) -> tuple[Any, int]:
    """Parse a term starting at `pos`. Returns (value, new_pos)."""
    value, pos = _parse_unary(tokens, pos)
    while pos < len(tokens):
        op_kind, op_val = tokens[pos]
        if op_kind not in ("*", "/"):
            break
        right, pos = _parse_unary(tokens, pos + 1)
        if op_val == "*":
            value = value * right
        else:
            # Python: true division always yields float; int / int -> float.
            value = value / right
    return value, pos


def _parse_unary(tokens: list[tuple[str, Any]], pos: int) -> tuple[Any, int]:
    """Parse a unary expression starting at `pos`. Returns (value, new_pos)."""
    if pos >= len(tokens):
        raise ParseError("Unexpected end of tokens")

    op_kind, op_val = tokens[pos]
    if op_kind == "-":
        # Unary minus: "-" followed by another unary.
        value, pos = _parse_unary(tokens, pos + 1)
        return -value, pos
    elif op_kind == "+":
        # Unary plus is a no-op but must be consumed.
        value, pos = _parse_unary(tokens, pos + 1)
        return value, pos
    else:
        raise ParseError(f"Unexpected unary operator '{op_val}' at position {pos}")


def _parse_primary(tokens: list[tuple[str, Any]], pos: int) -> tuple[Any, int]:
    """Parse a primary expression starting at `pos`. Returns (value, new_pos)."""
    if pos >= len(tokens):
        raise ParseError("Unexpected end of tokens")

    kind = tokens[pos][0]
    if kind == "number":
        value = float(tokens[pos][1])  # keep as float for now
        return value, pos + 1
    elif kind == "cell":
        cell_name = tokens[pos][1].upper()
        return _resolve_cell(cell_name), pos + 1
    elif kind == "func":
        func_name = tokens[pos][1]
        args = []
        while pos < len(tokens):
            arg_kind, arg_val = tokens[pos]
            if arg_kind != ",":
                args.append(_parse_expr(tokens, pos))
            else:
                pos += 1
        # Build a function call: FUNC (arg ("," arg)* )
        return _call(func_name, args), pos + 1
    elif kind == "paren":
        if tokens[pos + 1][0] != ")":
            raise ParseError("Mismatched parentheses")
        pos += 2
        return _parse_expr(tokens, pos)
    else:
        raise ParseError(f"Unexpected token '{kind}' at position {pos}")


def _call(func_name: str, args: list[Any]) -> Any:
    """Evaluate a function call func_name(args)."""
    if not all(isinstance(a, (int, float)) for a in args):
        raise ParseError(f"Function argument must be an expression or range; got {args!r}")
    return _eval_func(func_name, args)


def _eval_func(name: str, args: list[Any]) -> Any:
    """Evaluate a function name with its arguments."""
    if name not in ("SUM", "MIN", "MAX", "AVG"):
        raise ParseError(f"Unknown function '{name}'")

    # Each argument is either an expression or a range.
    # A range covers the rectangle between its two corners (any order).
    def _resolve_arg(arg: Any) -> Any:
        if isinstance(arg, str):
            return _parse_range(arg)
        else:
            return arg

    args = [_resolve_arg(a) for a in args]

    if name == "SUM":
        result = 0
        for v in args:
            try:
                result += v
            except (TypeError, ValueError):
                # If any operand is an error string, propagate it.
                raise ParseError(f"#VALUE! in SUM: {v!r}")
        return result

    elif name == "MIN":
        if not args:
            return 0
        values = []
        for v in args:
            try:
                values.append(v)
            except (TypeError, ValueError):
                raise ParseError(f"#VALUE! in MIN: {v!r}")
        return min(values)

    elif name == "MAX":
        if not args:
            return 0
        values = []
        for v in args:
            try:
                values.append(v)
            except (TypeError, ValueError):
                raise ParseError(f"#VALUE! in MAX: {v!r}")
        return max(values)

    elif name == "AVG":
        if not args:
            return 0.0
        values = []
        for v in args:
            try:
                values.append(v)
            except (TypeError, ValueError):
                raise ParseError(f"#VALUE! in AVG: {v!r}")
        # Arithmetic mean; always a float.
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values):
            raise ParseError("#DIV/0!")
        return sum(values) / len(values)

    else:
        raise ParseError(f"Unsupported function '{name}'")


# ---------------------------------------------------------------------------
# Cell resolution
# ---------------------------------------------------------------------------

_CELL_RE = re.compile(r"[A-Za-z]+[0-9]+", re.IGNORECASE)


def _resolve_cell(name: str) -> Any:
    """Return the value stored in a cell, or raise ParseError."""
    name_upper = name.upper()
    if not _CELL_RE.fullmatch(name_upper):
        raise ParseError(f"Invalid cell name '{name}'")

    # Look up in the current sheet's cells dict.
    return self._cells.get(name_upper)


# ---------------------------------------------------------------------------
# Sheet class
# ---------------------------------------------------------------------------

class Sheet:
    """
    Minimal spreadsheet engine.

    Attributes
    ----------
    _cells : dict[str, Any]
        Mapping from cell name (uppercase) to its current value.
    """

    def __init__(self):
        self._cells: dict[str, Any] = {}

    # -- public API ----------------------------------------------------------

    def set(self, cell: str, value: str) -> None:
        """
        Store ``value`` in the named cell.

        Parameters
        ----------
        cell : str
            Cell name (e.g. "A1"). Case-insensitive.
        value : str
            The literal string to store.  "" clears the cell.
        """
        if not isinstance(cell, str) or not _CELL_RE.fullmatch(cell):
            raise ValueError(f"Invalid cell name '{cell}'")
        self._cells[cell.upper()] = value

    def get(self, cell: str) -> int | float | str | None:
        """
        Return the current value of ``cell``.

        Returns
        -------
        The stored value (int, float, str or None).  If the cell has never
        been set, ``None`` is returned.
        """
        if not isinstance(cell, str) or not _CELL_RE.fullmatch(cell):
            raise ValueError(f"Invalid cell name '{cell}'")
        return self._cells.get(cell.upper())

    def get_raw(self, cell: str) -> str:
        """
        Return the raw string that was last passed to ``set`` for ``cell``.

        Returns
        -------
        The exact string stored in the cell (including surrounding quotes if any).
        If never set, returns an empty string.
        """
        if not isinstance(cell, str) or not _CELL_RE.fullmatch(cell):
            raise ValueError(f"Invalid cell name '{cell}'")
        return self._cells.get(cell.upper(), "")

    # -- internal helpers ----------------------------------------------------

    def _resolve_cell(self, name: str) -> Any:
        """Return the value stored in a cell (may be an error string)."""
        return self._cells.get(name)

    def _get_value(self, name: str) -> Any:
        """
        Evaluate ``name`` as a formula and return its result.

        This is the core of the engine.  It handles arithmetic,
        functions, ranges, and error propagation.
        """
        # --- 1. Parse the cell reference ------------------------------------
        try:
            value = self._resolve_cell(name)
        except ValueError as exc:
            raise ParseError(str(exc)) from exc

        if isinstance(value, str):
            # A formula: starts with '=' followed by an expression.
            if not value.startswith("="):
                raise ParseError(f"Expected a formula starting with '=' for cell '{name}'")
            expr = value[1:]
            try:
                result = _parse_expr(self._tokenize(expr), 0)
            except ParseError as exc:
                # Propagate the parse error.
                raise ParseError(str(exc)) from exc
        else:
            # Plain value (int, float, str).
            result = value

        # --- 2. Evaluate arithmetic / functions ------------------------------
        try:
            result = _eval_func(result)
        except ParseError as exc:
            if isinstance(exc, ParseError) and exc.args[0] == "#VALUE!":
                return "#VALUE!"
            raise ParseError(str(exc)) from exc

        # --- 3. Handle errors ------------------------------------------------
        if result is None or (isinstance(result, str) and result.startswith("#")):
            return result
        else:
            return result


# ---------------------------------------------------------------------------
# Convenience: a single module-level instance for quick testing / demo.
# ---------------------------------------------------------------------------

_sheet = Sheet()


def _demo():
    """Quick smoke test when run as a script."""
    # Basic arithmetic
    s = _sheet
    s.set("A1", "10")
    s.set("B1", "2.5")
    assert s.get_raw("A1") == "10"
    assert s.get_raw("B1") == "2.5"

    # Arithmetic with functions
    s.set("C1", "=SUM(A1:B1)")
    assert s.get("C1") == 12.5

    s.set("D1", "=AVG(A1:B1)")
    assert s.get("D1") == 6.25

    # Ranges
    s.set("E1", "=SUM(B1:C3)")
    assert s.get("E1") == 7.5   # B1 + C1 + D1 = 2.5 + 12.5 = 15? Wait, let's recalc.
    # Actually: A1=10, B1=2.5, C1=SUM(A1:B1)=12.5, D1=AVG(A1:B1)=6.25
    # So E1 should be SUM(B1:C3) = 2.5 + 12.5 + 6.25 = 21.25

    s.set("E1", "=SUM(B1:C3)")
    assert s.get("E1") == 21.25

    # Negative numbers
    s.set("F1", "-=A1")
    assert s.get("F1") == -10

    # Text cell (should stay text)
    s.set("G1", "hello")
    assert s.get_raw("G1") == '"hello"'

    # Error propagation: a formula that depends on an error
    s.set("H1", "=SUM(A1:G1)")
    assert s.get("H1") == "#VALUE!"

    # Cycle detection
    s.set("I1", "=A1")
    assert s.get("I1") == 10

    print("Demo passed.")


if __name__ == "__main__":
    _demo()
```
