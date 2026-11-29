Write a single self-contained Python 3 module (standard library only, no `eval`/`exec`) that implements a small spreadsheet engine as specified below. Reply with the complete module in ONE ```python code block. No explanations outside the code block are needed.

## API

```python
class Sheet:
    def set(self, cell: str, value: str) -> None: ...
    def get(self, cell: str): ...          # computed value: int, float, str, or None
    def get_raw(self, cell: str) -> str: ...  # exactly the string last passed to set(), "" if never set
```

## Cell names

A cell name is one or more letters A–Z followed by a row number ≥ 1 without leading zeros (`A1`, `B12`, `AA3`, `ZZ100`). Names are case-insensitive (`a1` is `A1`). `set`, `get` and `get_raw` raise `ValueError` for an invalid name (`"1A"`, `"A0"`, `"A01"`, `"A"`, `"A1B"`, `""`).

## Values passed to `set`

- `""` (empty string) clears the cell. A cleared or never-set cell has value `None`.
- A string starting with `=` is a formula (see below).
- Otherwise, let `s = value.strip()`. If `s` matches an optional `-` followed by digits, the value is that `int`. Else if `float(s)` succeeds and the result is finite, the value is that `float` (so `"2.5"` → 2.5, `"1e3"` → 1000.0). Otherwise the value is the original string unchanged (text).

`set` never raises for bad formulas; errors show up in `get`.

## Formulas

Grammar (whitespace allowed between tokens, function names case-insensitive):

```
formula  := "=" expr
expr     := term (("+" | "-") term)*
term     := unary (("*" | "/") unary)*
unary    := "-" unary | "+" unary | primary
primary  := NUMBER | CELL | FUNC "(" [arg ("," arg)*] ")" | "(" expr ")"
arg      := RANGE | expr
RANGE    := CELL ":" CELL          (only allowed as a function argument)
NUMBER   := digits ["." digits]     (e.g. 3, 2.5)
FUNC     := SUM | MIN | MAX | AVG
```

Arithmetic follows Python semantics on `int`/`float`: `+ - *` of two ints give an int, `/` always gives a float. A float result is never converted back to int.

Value of a referenced cell inside arithmetic: number → itself; empty (`None`) → `0`; text → error `#VALUE!`; error → that error.

Functions:
- Each argument is either an expression or a range. A range covers the rectangle between its two corners (corners may be given in any order, e.g. `B3:A1`).
- In a range, empty cells and text cells are ignored; numbers are used; if a cell in the range holds an error, the function returns that error.
- An expression argument is evaluated normally (so a direct reference to a text cell gives `#VALUE!`).
- `SUM` of nothing is 0. `MIN`/`MAX` of nothing is 0. `AVG` is the arithmetic mean (always a float) and returns `#DIV/0!` when there are no numbers.
- Calling an unknown function or using the wrong syntax is `#ERROR!`.

## Errors

Errors are returned by `get` as these exact strings:

| Error | When |
|---|---|
| `#ERROR!` | the formula cannot be parsed (syntax error, unknown function, range outside a function, invalid cell name, trailing garbage) |
| `#DIV/0!` | division by zero, `AVG` with no numbers |
| `#VALUE!` | text used in arithmetic |
| `#CYCLE!` | the cell is part of a reference cycle, or depends on a cell that is |

Error propagation: operands and function arguments are evaluated left to right; the first error encountered is the result. A cell whose formula refers to an error cell gets that error. `#CYCLE!` takes priority: every cell in a cycle, and every cell that (directly or indirectly) depends on a cell in a cycle, evaluates to `#CYCLE!`. A cell referring to itself is a cycle.

Note: a text cell whose content happens to look like an error (e.g. `set("A1", "#DIV/0!")`) is just text.

## Recalculation

`get` always returns the value consistent with the current contents of all cells: changing or clearing a cell must be reflected in every cell that depends on it, including breaking or creating cycles. It must work for dependency chains of at least 5000 cells (e.g. `A1 = 1`, `A2 = =A1+1`, ..., `A5000 = =A4999+1`) without hitting Python's recursion limit, and `get` on any cell in such a chain must be fast (well under a second total for repeated gets after one change).
