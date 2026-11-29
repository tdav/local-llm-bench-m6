# task_b

## reasoning



## content

```python
import re
import math

_ERR = {
    "ERROR": "#ERROR!",
    "DIV0": "#DIV/0!",
    "VALUE": "#VALUE!",
    "CYCLE": "#CYCLE!",
}

_CELL_RE = re.compile(r'^[A-Za-z]+[1-9][0-9]*$')
_NUM_RE = re.compile(r'^-?\d+(\.\d+)?$')


def _norm_cell(name: str) -> str:
    if not isinstance(name, str) or not _CELL_RE.match(name):
        raise ValueError("invalid cell name: %r" % (name,))
    return name.upper()


def _col_to_num(col: str) -> int:
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - 64)
    return n


def _num_to_col(n: int) -> str:
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _split_cell(name: str):
    i = 0
    while name[i].isalpha():
        i += 1
    return name[:i], int(name[i:])


def _cells_in_range(a: str, b: str):
    ca, ra = _split_cell(a)
    cb, rb = _split_cell(b)
    c1 = _col_to_num(ca)
    c2 = _col_to_num(cb)
    if c1 > c2:
        c1, c2 = c2, c1
    if ra > rb:
        ra, rb = rb, ra
    for r in range(ra, rb + 1):
        for c in range(c1, c2 + 1):
            yield _num_to_col(c) + str(r)


class _Tok:
    __slots__ = ("kind", "val")

    def __init__(self, kind, val):
        self.kind = kind
        self.val = val


def _tokenize(s: str):
    toks = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
            continue
        if c in "+-*/(),:=":
            toks.append(_Tok(c, c))
            i += 1
            continue
        if c.isdigit() or c == '.':
            j = i
            while j < n and (s[j].isdigit() or s[j] == '.'):
                j += 1
            toks.append(_Tok("NUM", s[i:j]))
            i = j
            continue
        if c.isalpha():
            j = i
            while j < n and (s[j].isalnum() or s[j] == '_'):
                j += 1
            word = s[i:j]
            up = word.upper()
            if up in ("SUM", "MIN", "MAX", "AVG"):
                toks.append(_Tok("FUNC", up))
            elif _CELL_RE.match(word):
                toks.append(_Tok("CELL", word.upper()))
            else:
                toks.append(_Tok("IDENT", word))
            i = j
            continue
        raise ValueError("bad char")
    return toks


class _Parser:
    def __init__(self, toks):
        self.toks = toks
        self.i = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else None

    def next(self):
        t = self.peek()
        self.i += 1
        return t

    def expect(self, kind):
        t = self.next()
        if t is None or t.kind != kind:
            raise ValueError("expected %s" % kind)
        return t

    def parse_formula(self):
        self.expect("=")
        node = self.parse_expr()
        if self.i != len(self.toks):
            raise ValueError("trailing")
        return node

    def parse_expr(self):
        node = self.parse_term()
        while True:
            t = self.peek()
            if t and t.kind in ("+", "-"):
                self.next()
                rhs = self.parse_term()
                node = ("bin", t.val, node, rhs)
            else:
                break
        return node

    def parse_term(self):
        node = self.parse_unary()
        while True:
            t = self.peek()
            if t and t.kind in ("*", "/"):
                self.next()
                rhs = self.parse_unary()
                node = ("bin", t.val, node, rhs)
            else:
                break
        return node

    def parse_unary(self):
        t = self.peek()
        if t and t.kind in ("+", "-"):
            self.next()
            return ("unary", t.val, self.parse_unary())
        return self.parse_primary()

    def parse_primary(self):
        t = self.peek()
        if t is None:
            raise ValueError("unexpected end")
        if t.kind == "NUM":
            self.next()
            return ("num", t.val)
        if t.kind == "CELL":
            self.next()
            return ("cell", t.val)
        if t.kind == "FUNC":
            self.next()
            self.expect("(")
            args = []
            if self.peek() and self.peek().kind != ")":
                while True:
                    args.append(self.parse_arg())
                    t2 = self.peek()
                    if t2 and t2.kind == ",":
                        self.next()
                    else:
                        break
            self.expect(")")
            return ("call", t.val, args)
        if t.kind == "(":
            self.next()
            node = self.parse_expr()
            self.expect(")")
            return node
        raise ValueError("bad primary")

    def parse_arg(self):
        t = self.peek()
        if t and t.kind == "CELL":
            save = self.i
            self.next()
            if self.peek() and self.peek().kind == ":":
                self.next()
                t2 = self.next()
                if t2 and t2.kind == "CELL":
                    return ("range", t.val, t2.val)
                raise ValueError("bad range")
            self.i = save
            return ("expr", self.parse_expr())
        return ("expr", self.parse_expr())


class Sheet:
    def __init__(self):
        self._raw = {}
        self._parsed = {}

    def set(self, cell: str, value: str) -> None:
        c = _norm_cell(cell)
        if value == "":
            self._raw.pop(c, None)
            self._parsed.pop(c, None)
            return
        self._raw[c] = value
        if value.startswith("="):
            try:
                toks = _tokenize(value)
                node = _Parser(toks).parse_formula()
                self._parsed[c] = node
            except Exception:
                self._parsed[c] = None
        else:
            self._parsed[c] = None

    def get_raw(self, cell: str) -> str:
        return self._raw.get(_norm_cell(cell), "")

    def get(self, cell: str):
        c = _norm_cell(cell)
        # memoized evaluation with cycle detection
        state = {}  # cell -> 1 (visiting) or 2 (done)
        result = {}

        def value_of(cell):
            if cell in result:
                return result[cell]
            if state.get(cell) == 1:
                return _ERR["CYCLE"]
            state[cell] = 1
            raw = self._raw.get(cell)
            if raw is None:
                v = None
            elif raw.startswith("="):
                node = self._parsed.get(cell)
                if node is None:
                    v = _ERR["ERROR"]
                else:
                    v = self._eval(node, value_of)
            else:
                v = self._literal(raw)
            state[cell] = 2
            result[cell] = v
            return v

        return value_of(c)

    @staticmethod
    def _literal(s: str):
        t = s.strip()
        if re.fullmatch(r'-?\d+', t):
            return int(t)
        try:
            f = float(t)
            if math.isfinite(f):
                return f
        except ValueError:
            pass
        return s

    def _eval(self, node, value_of):
        kind = node[0]
        if kind == "num":
            s = node[1]
            if '.' in s:
                return float(s)
            return int(s)
        if kind == "cell":
            return value_of(node[1])
        if kind == "unary":
            op, sub = node[1], node[2]
            v = self._eval(sub, value_of)
            if isinstance(v, str) and v in _ERR.values():
                return v
            if isinstance(v, str):
                return _ERR["VALUE"]
            if v is None:
                v = 0
            if op == '-':
                return -v
            return v
        if kind == "bin":
            op, ln, rn = node[1], node[2], node[3]
            lv = self._eval(ln, value_of)
            if isinstance(lv, str) and lv in _ERR.values():
                return lv
            rv = self._eval(rn, value_of)
            if isinstance(rv, str) and rv in _ERR.values():
                return rv
            if isinstance(lv, str):
                return _ERR["VALUE"]
            if isinstance(rv, str):
                return _ERR["VALUE"]
            if lv is None:
                lv = 0
            if rv is None:
                rv = 0
            try:
                if op == '+':
                    return lv + rv
                if op == '-':
                    return lv - rv
                if op == '*':
                    return lv * rv
                if op == '/':
                    if rv == 0:
                        return _ERR["DIV0"]
                    return lv / rv
            except ZeroDivisionError:
                return _ERR["DIV0"]
            return _ERR["ERROR"]
        if kind == "call":
            fname, args = node[1], node[2]
            if fname not in ("SUM", "MIN", "MAX", "AVG"):
                return _ERR["ERROR"]
            nums = []
            for a in args:
                if a[0] == "range":
                    for cc in _cells_in_range(a[1], a[2]):
                        v = value_of(cc)
                        if isinstance(v, str) and v in _ERR.values():
                            return v
                        if isinstance(v, (int, float)) and not isinstance(v, bool):
                            nums.append(v)
                else:
                    v = self._eval(a[1], value_of)
                    if isinstance(v, str) and v in _ERR.values():
                        return v
                    if isinstance(v, str):
                        return _ERR["VALUE"]
                    if v is None:
                        v = 0
                    if isinstance(v, (int, float)) and not isinstance(v, bool):
                        nums.append(v)
            if fname == "SUM":
                return sum(nums)
            if fname == "MIN":
                return min(nums) if nums else 0
            if fname == "MAX":
                return max(nums) if nums else 0
            if fname == "AVG":
                if not nums:
                    return _ERR["DIV0"]
                return sum(nums) / len(nums)
            return _ERR["ERROR"]
        return _ERR["ERROR"]
```
