import math
import re

_CELL_RE = re.compile(r"[A-Za-z]+[1-9][0-9]*")

_INT_RE = re.compile(r"-?[0-9]+$")

_NUMBER_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?")

_TOK_RE = re.compile(r"\s*(?:(?P<num>[0-9]+(?:\.[0-9]+)?)|(?P<cell>[A-Za-z]+[0-9]+)|(?P<op>[+\-*/(),:]))")


class _Err(str):
    pass


def _normalize_cell(cell):
    if not isinstance(cell, str):
        raise ValueError("invalid cell")
    m = _CELL_RE.fullmatch(cell.strip())
    if not m:
        raise ValueError("invalid cell")
    return cell.strip().upper()


def _parse_plain(raw):
    s = raw.strip()
    if _INT_RE.match(s):
        return int(s)
    try:
        v = float(s)
    except ValueError:
        return raw
    if not math.isfinite(v):
        return raw
    return v


# ---------- AST ----------
class _Num:
    __slots__ = ("value",)
    def __init__(self, value): self.value = value
    def children(self): return []

class _Cell:
    __slots__ = ("name",)
    def __init__(self, name): self.name = name.upper()
    def children(self): return [self.name]

class _Unary:
    __slots__ = ("op", "node")
    def __init__(self, op, node): self.op, self.node = op, node
    def children(self): return self.node.children()

class _Binary:
    __slots__ = ("op", "left", "right")
    def __init__(self, op, left, right): self.op, self.left, self.right = op, left, right
    def __init__(self, *a, **k): pass
    def children(self): return self.left.children() + self.right.children()

class _Func:
    __slots__ = ("name", "args")
    def __init__(self, name, args): self.name, self.args = name, args
    def children(self):
        out = []
        for a in self.args:
            if isinstance(a, _Range):
                out.extend(a.children())
            else:
                out.extend(a.children())
        return out

class _Range:
    __slots__ = ("a", "b")
    def __init__(self, a, b): self.a, self.b = a, b
    def children(self): return [self.a, self.b]

class _ParseError(Exception):
    pass


class _Parser:
    def __init__(self, text):
        self.text = text
        self.pos = 0
        self.tokens = []
        self._tokenize()

    def _tokenize(self):
        i = 0
        n = len(self.text)
        while i < n:
            ch = self.text[i]
            if ch.isspace():
                i += 1
                continue
            m = _TOKEN_RE_FUNCTIONAL.match(self.text, i)
            if not m:
                raise _ParseError()
            self.tokens.append(m.group(0))
            i = m.end()
        self.tokens.append("<eof>")

    def peek(self):
        return self.tokens[self.pos]

    def next(self):
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def expect(self, t):
        if self.peek() != t:
            raise _ParseError()
        self.pos += 1

    def parse(self):
        node = self.parse_expr()
        if self.peek() != "<eof>":
            raise _ParseError()
        return node

    def parse_expr(self):
        node = self.parse_term()
        while self.peek() in ("+", "-"):
            op = self.next()
            rhs = self.parse_term()
            node = _Binary(op, node, rhs)
        return node

    def parse_term(self):
        node = self.parse_unary()
        while self.peek() in ("*", "/"):
            op = self.next()
            rhs = self.parse_unary()
            node = _Binary(op, node, rhs)
        return node

    def parse_unary(self):
        t = self.peek()
        if t == "-":
            self.next()
            return _Unary("-", self.parse_unary())
        if t == "+":
            self.next()
            return _Unary("+", self.parse_unary())
        return self.parse_primary()

    def parse_primary(self):
        t = self.next()
        if t == "(":
            node = self.parse_expr()
            self.expect(")")
            return node
        if t == ")" or t == "<eof>" or t == "," or t == ":":
            raise _ParseError()
        # number?
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", t):
            if "." in t:
                return _Num(float(t))
            return _Num(int(t))
        # cell name?
        if re.fullmatch(r"[A-Za-z]+[0-9]+", t):
            name = t.upper()
            m = _CELL_RE.fullmatch(name)
            if not m:
                raise _ParseError()
            # range handling is done at argument level; a cell here is just a cell
            if self.peek() == ":":
                raise _ParseError()  # range outside arg position
            # function call? (cell like name followed by '(' is not valid)
            return _Cell(name)
        if re.fullmatch(r"[A-Za-z]+", t):
            fname = t.upper()
            self.expect("(")
            args = self.parse_args(fname)
            return _Func(fname, args)
        raise _ParseError()

    def parse_args(self, fname):
        args = []
        if self.peek() == ")":
            self.next()
            return args
        while True:
            arg = self.parse_arg()
            args.append(arg)
            if self.peek() == ",":
                self.next()
                continue
            if self.peek() == ")":
                self.next()
                return args
            raise _ParseError()

    def parse_arg(self):
        # range allowed only as argument
        if re.fullmatch(r"[A-Za-z]+[0-9]+", self.peek()) and self.peek_next() == ":":
            a = self.next().upper()
            self.expect(":")
            b = self.next()
            if not re.fullmatch(r"[A-Za-z]+[0-9]+", b):
                raise _ParseError()
            b = b.upper()
            if not _CELL_RE.fullmatch(a) or not _CELL_RE.fullmatch(b):
                raise _ParseError()
            return _Range(a, b)
        return self.parse_expr()

    def peek_next(self):
        if self.pos + 1 < len(self.tokens):
            return self.tokens[self.pos + 1]
        return "<eof>"


# Tokenizer regex helper (must match the tokenization logic in _Parser._tokenize)
_TOKEN_RE_FUNCTIONAL = re.compile(
    r"[0-9]+(?:\.[0-9]+)?|[A-Za-z]+[0-9]+|[A-Za-z]+|[+\-*/(),:]"
)


def _parse_formula(body):
    """Parse the part after '='. Returns AST or None on error."""
    if body.lstrip().startswith("="):
        body = body.lstrip()[1:]
    parser = _Parser(body)
    try:
        return parser.parse()
    except _ParseError:
        return None


# ---------- Realistic evaluation ----------

def _make_ast_cache():
    return {}


class Sheet:
    def __init__(self):
        self._raw = {}          # normalized cell -> raw string (last set())
        self._cache = {}        # normalized cell -> computed internal value
        self._deps = {}         # normalized cell -> set of direct dep cells
        self._reverse = {}      # dep cell -> set of dependent cells
        self._ast_cache = {}    # normalized cell -> (raw, ast)

    # ---- public API ----
    def set(self, cell, value):
        cn = _normalize_cell(cell)
        if not isinstance(value, str):
            raise TypeError("value must be a string")
        self._invalidate(cn)
        if value == "":
            self._raw.pop(cn, None)
            return
        self._raw[cn] = value

    def get(self, cell):
        cn = _normalize_cell(cell)
        self._ensure(cn)
        internal = self._cache.get(cn, None)
        return self._public(internal)

    def get_raw(self, cell):
        cn = _normalize_cell(cell)
        return self._raw.get(cn, "")

    # ---- internals ----
    def _invalidate(self, cn):
        seen = set()
        stack = [cn]
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen.add(c)
            for parent in list(self._reverse.get(c, ())):
                stack.append(parent)
            # clear cache/deps for this cell
            for dep in list(self._deps.get(c, ())):
                rev = self._reverse.get(dep)
                if rev is not None:
                    rev.discard(c)
                    if not rev:
                        del self._reverse[dep]
            self._deps.pop(c, None)
            self._cache.pop(c, None)
            self._ast_cache.pop(c, None)

    def _set_cache(self, cn, value, deps):
        # remove old reverse links
        for dep in list(self._deps.get(cn, ())):
            rev = self._reverse.get(dep)
            if rev is not None:
                rev.discard(cn)
                if not rev:
                    del self._reverse[dep]
        self._deps.pop(cn, None)
        if deps:
            self._deps[cn] = set(deps)
            for dep in deps:
                rev = self._reverse.setdefault(dep, set())
                rev.add(cn)
        self._cache[cn] = value

    def _get_ast(self, cn, raw):
        entry = self._ast_cache.get(cn)
        if entry is not None and entry[0] == raw:
            return entry[1]
        ast = _parse_formula(raw[1:]) if raw.startswith("=") else None
        self._ast_cache[cn] = (raw, ast)
        return ast

    def _ensure(self, root):
        if root in self._cache:
            return
        frames = [{"cell": root, "raw": None, "ast": None, "deps": None, "idx": 0}]
        in_path = {root}
        while frames:
            frame = frames[-1]
            cell = frame["cell"]
            if frame["deps"] is None:
                raw = self._raw.get(cell, "")
                frame["raw"] = raw
                if raw == "":
                    self._set_cache(cell, None, set())
                    frames.pop()
                    in_path.discard(cell)
                    continue
                if raw.startswith("="):
                    ast = self._get_ast(cell, raw)
                    if ast is None:
                        self._set_cache(cell, _Err("#ERROR!"), set())
                        frames.pop()
                        in_path.discard(cell)
                        continue
                    deps = list(dict.fromkeys(ast.children()))
                    frame["ast"] = ast
                    frame["deps"] = deps
                    frame["idx"] = 0
                    continue
                plain = _parse_plain(raw)
                self._set_cache(cell, plain, set())
                frames.pop()
                in_path.discard(cell)
                continue
            # process deps
            if frame["idx"] < len(frame["deps"]):
                dep = frame["deps"][frame["idx"]]
                frame["idx"] += 1
                if dep in self._cache:
                    continue
                if dep in in_path:
                    # cycle: every cell on the path is part of/depends on the cycle
                    for fr in frames:
                        c = fr["cell"]
                        ast = fr.get("ast")
                        if ast is not None:
                            self._set_cache(c, _Err("#CYCLE!"), list(dict.fromkeys(ast.children())))
                        else:
                            self._set_cache(c, _Err("#CYCLE!"), set())
                    return
                frames.append({"cell": dep, "raw": None, "ast": None, "deps": None, "idx": 0})
                in_path.add(dep)
                continue
            # all deps done: evaluate
            ast = frame["ast"]
            val = self._eval_ast(ast)
            self._set_cache(cell, val, set(frame["deps"]))
            frames.pop()
            in_path.discard(cell)

    def _eval_ast(self, node):
        if isinstance(node, _Num):
            return node.value
        if isinstance(node, _Cell):
            v = self._cache.get(node.name)
            if isinstance(v, _Err):
                return v
            if isinstance(v, str):
                return _Err("#VALUE!")
            if v is None:
                return 0
            return v
        if isinstance(node, _Unary):
            v = self._eval_ast(node.node)
            if isinstance(v, _Err):
                return v
            if isinstance(v, str):
                return _Err("#VALUE!")
            if node.op == "-":
                return -v
            return v
        if isinstance(node, _Binary):
            left = self._eval_ast(node.left)
            if isinstance(left, _Err):
                return left
            if isinstance(left, str):
                return _Err("#VALUE!")
            right = self._eval_ast(node.right)
            if isinstance(right, _Err):
                return right
            if isinstance(right, str):
                return _Err("#VALUE!")
            if node.op == "+":
                return left + right
            if node.op == "-":
                return left - right
            if node.op == "*":
                return left * right
            if node.op == "/":
                if right == 0:
                    return _Err("#DIV/0!")
                return left / right
            return _Err("#ERROR!")
        if isinstance(node, _Func):
            return self._eval_func(node)
        return _Err("#ERROR!")

    def _eval_func(self, node):
        fname = node.name
        if fname not in ("SUM", "MIN", "MAX", "AVG"):
            return _Err("#ERROR!")
        values = []
        for arg in node.args:
            if isinstance(arg, _Range):
                err = self._collect_range(arg, values)
                if err is not None:
                    return err
            else:
                v = self._eval_ast(arg)
                if isinstance(v, _Err):
                    return v
                if isinstance(v, str):
                    return _Err("#VALUE!")
                if v is None:
                    v = 0
                values.append(v)
        if fname == "SUM":
            total = 0
            for v in values:
                total += v
            return total
        if fname == "MIN":
            return min(values) if values else 0
        if fname == "MAX":
            return max(values) if values else 0
        if fname == "AVG":
            if not values:
                return _Err("#DIV/0!")
            return sum(values) / len(values)
        return _Err("#ERROR!")

    def _collect_range(self, rng, out):
        a = _parse_cell_for_range(rng.a)
        b = _parse_cell_for_range(rng.b)
        if a is None or b is None:
            return _Err("#ERROR!")
        min_col, min_row = min(a[0], b[0]), min(a[1], b[1])
        max_col, max_row = max(a[0], b[0]), max(a[1], b[1])
        for row in range(min_row, max_row + 1):
            for col in range(min_col, max_col + 1):
                ref = _col_name(col) + str(row)
                v = self._cache.get(ref)
                if isinstance(v, _Err):
                    return v
                if v is None:
                    continue
                if isinstance(v, str):
                    continue
                out.append(v)
        return None

    def _public(self, internal):
        if internal is None:
            return None
        if isinstance(internal, _Err):
            return str(internal)
        return internal


def _parse_cell_for_range(cell):
    m = _CELL_RE.fullmatch(cell)
    if not m:
        return None
    letters = m.group(0)
    m2 = re.match(r"([A-Za-z]+)([0-9]+)", letters)
    col_letters, row_digits = m2.group(1), m2.group(2)
    col = 0
    for ch in col_letters.upper():
        col = col * 26 + (ord(ch) - ord('A') + 1)
    return (col, int(row_digits))


def _col_name(col):
    letters = ""
    while col > 0:
        col, rem = divmod(col - 1, 26)
        letters = chr(ord('A') + rem) + letters
    return letters
