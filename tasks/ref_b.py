import math
import re

_CELL_RE = re.compile(r"([A-Z]+)([1-9][0-9]*)", re.ASCII)
_INT_RE = re.compile(r"-?[0-9]+", re.ASCII)


def _norm(cell):
    if not isinstance(cell, str):
        raise ValueError("cell name must be str")
    c = cell.upper()
    m = _CELL_RE.fullmatch(c)
    if not m:
        raise ValueError(f"invalid cell name {cell!r}")
    return c


def _col_num(letters):
    n = 0
    for ch in letters:
        n = n * 26 + (ord(ch) - 64)
    return n


def _col_name(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _split(cell):
    m = _CELL_RE.fullmatch(cell)
    return _col_num(m.group(1)), int(m.group(2))


class _Err(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


class _ParseError(Exception):
    pass


_TOKEN_RE = re.compile(r"\s*(?:([0-9]+(?:\.[0-9]+)?)|([A-Za-z]+[0-9]*)|(.))", re.ASCII)


def _tokenize(src):
    toks = []
    pos = 0
    while pos < len(src):
        m = _TOKEN_RE.match(src, pos)
        if not m:
            break
        pos = m.end()
        num, ident, op = m.groups()
        if num is not None:
            toks.append(("num", float(num) if "." in num else int(num)))
        elif ident is not None:
            if ident[-1].isdigit():
                up = ident.upper()
                if not _CELL_RE.fullmatch(up):
                    raise _ParseError("bad cell")
                toks.append(("cell", up))
            else:
                toks.append(("name", ident.upper()))
        elif op is not None:
            if op.isspace():
                continue
            if op not in "+-*/(),:":
                raise _ParseError("bad char")
            toks.append(("op", op))
    toks.append(("end", None))
    return toks


class _Parser:
    FUNCS = {"SUM", "MIN", "MAX", "AVG"}

    def __init__(self, src):
        self.toks = _tokenize(src)
        self.i = 0
        self.deps = []

    def peek(self, k=0):
        return self.toks[self.i + k]

    def take(self, kind=None, val=None):
        t = self.toks[self.i]
        if (kind and t[0] != kind) or (val is not None and t[1] != val):
            raise _ParseError(f"unexpected {t}")
        self.i += 1
        return t

    def parse(self):
        node = self.expr()
        self.take("end")
        return node

    def expr(self):
        node = self.term()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            node = ("bin", op, node, self.term())
        return node

    def term(self):
        node = self.unary()
        while self.peek() in (("op", "*"), ("op", "/")):
            op = self.take()[1]
            node = ("bin", op, node, self.unary())
        return node

    def unary(self):
        if self.peek() == ("op", "-"):
            self.take()
            return ("neg", self.unary())
        if self.peek() == ("op", "+"):
            self.take()
            return self.unary()
        return self.primary()

    def primary(self):
        kind, val = self.peek()
        if kind == "num":
            self.take()
            return ("num", val)
        if kind == "cell":
            self.take()
            self.deps.append(val)
            return ("cell", val)
        if kind == "name":
            self.take()
            if val not in self.FUNCS:
                raise _ParseError("unknown function")
            self.take("op", "(")
            args = []
            if self.peek() != ("op", ")"):
                args.append(self.arg())
                while self.peek() == ("op", ","):
                    self.take()
                    args.append(self.arg())
            self.take("op", ")")
            return ("func", val, args)
        if (kind, val) == ("op", "("):
            self.take()
            node = self.expr()
            self.take("op", ")")
            return node
        raise _ParseError("unexpected token")

    def arg(self):
        if self.peek()[0] == "cell" and self.peek(1) == ("op", ":"):
            a = self.take()[1]
            self.take()
            b = self.take("cell")[1]
            (c1, r1), (c2, r2) = _split(a), _split(b)
            cells = [
                f"{_col_name(c)}{r}"
                for c in range(min(c1, c2), max(c1, c2) + 1)
                for r in range(min(r1, r2), max(r1, r2) + 1)
            ]
            self.deps.extend(cells)
            return ("range", cells)
        return self.expr()


class Sheet:
    def __init__(self):
        self._raw = {}
        self._kind = {}  # cell -> ("const", value) | ("formula", ast, deps) | ("error", code)
        self._cache = {}

    def set(self, cell, value):
        c = _norm(cell)
        self._cache.clear()
        if value == "":
            self._raw.pop(c, None)
            self._kind.pop(c, None)
            return
        self._raw[c] = value
        if value.startswith("="):
            try:
                p = _Parser(value[1:])
                ast = p.parse()
                self._kind[c] = ("formula", ast, list(dict.fromkeys(p.deps)))
            except (_ParseError, IndexError):
                self._kind[c] = ("error", "#ERROR!")
            return
        s = value.strip()
        if _INT_RE.fullmatch(s):
            self._kind[c] = ("const", int(s))
            return
        try:
            f = float(s)
            if math.isfinite(f):
                self._kind[c] = ("const", f)
                return
        except ValueError:
            pass
        self._kind[c] = ("const", value)

    def get_raw(self, cell):
        return self._raw.get(_norm(cell), "")

    def get(self, cell):
        c = _norm(cell)
        self._compute(c)
        v = self._cache[c]
        return v.code if isinstance(v, _Err) else v

    def _deps(self, c):
        k = self._kind.get(c)
        return k[2] if k and k[0] == "formula" else []

    def _compute(self, root):
        if root in self._cache:
            return
        state = {}
        cyc = set()
        stack = [(root, iter(self._deps(root)))]
        path = [root]
        state[root] = 1
        order = []
        while stack:
            node, it = stack[-1]
            advanced = False
            for d in it:
                if d in self._cache:
                    if self._cache[d] is _CYCLE:
                        cyc.add(node)
                    continue
                st = state.get(d, 0)
                if st == 0:
                    state[d] = 1
                    stack.append((d, iter(self._deps(d))))
                    path.append(d)
                    advanced = True
                    break
                if st == 1:
                    idx = path.index(d)
                    cyc.update(path[idx:])
                elif d in cyc:
                    cyc.add(node)
            if advanced:
                continue
            stack.pop()
            path.pop()
            state[node] = 2
            if any(d in cyc for d in self._deps(node)):
                cyc.add(node)
            order.append(node)
        for node in order:
            if node in cyc:
                self._cache[node] = _CYCLE
            else:
                self._cache[node] = self._eval_cell(node)

    def _eval_cell(self, c):
        k = self._kind.get(c)
        if k is None:
            return None
        if k[0] == "const":
            return k[1]
        if k[0] == "error":
            return _Err(k[1])
        try:
            return self._eval(k[1])
        except _Err as e:
            return e

    def _val(self, c):
        v = self._cache[c]
        if isinstance(v, _Err):
            raise v
        return v

    def _eval(self, n):
        t = n[0]
        if t == "num":
            return n[1]
        if t == "cell":
            v = self._val(n[1])
            if v is None:
                return 0
            if isinstance(v, str):
                raise _Err("#VALUE!")
            return v
        if t == "neg":
            return -self._eval(n[1])
        if t == "bin":
            a = self._eval(n[2])
            b = self._eval(n[3])
            op = n[1]
            if op == "+":
                return a + b
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if b == 0:
                raise _Err("#DIV/0!")
            return a / b
        if t == "func":
            nums = []
            for arg in n[2]:
                if arg[0] == "range":
                    for c in arg[1]:
                        v = self._val(c)
                        if isinstance(v, (int, float)) and not isinstance(v, bool):
                            nums.append(v)
                else:
                    nums.append(self._eval(arg))
            name = n[1]
            if name == "SUM":
                return sum(nums)
            if name == "MIN":
                return min(nums) if nums else 0
            if name == "MAX":
                return max(nums) if nums else 0
            if not nums:
                raise _Err("#DIV/0!")
            return sum(nums) / len(nums)
        raise _Err("#ERROR!")


_CYCLE = _Err("#CYCLE!")
