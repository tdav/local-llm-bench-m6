# task_b

## reasoning



## content

```python
import re
import math


class Sheet:
    _NAME_RE = re.compile(r"^[A-Za-z]+\d+$")
    _NUM_RE = re.compile(r"^\d+(\.\d+)?$")

    def __init__(self):
        self._cells = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def set(self, cell: str, value: str) -> None:
        name = self._normalize(cell)
        if value == "":
            self._cells.pop(name, None)
        else:
            self._cells[name] = value

    def get(self, cell: str):
        name = self._normalize(cell)
        return self._compute(name)

    def get_raw(self, cell: str) -> str:
        name = self._normalize(cell)
        return self._cells.get(name, "")

    # ------------------------------------------------------------------
    # Cell-name helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _normalize(cell: str) -> str:
        if not isinstance(cell, str) or not Sheet._NAME_RE.match(cell):
            raise ValueError("invalid cell name: %r" % (cell,))
        letters = cell[:-1].upper()
        row = int(cell[-1])
        if row < 1:
            raise ValueError("invalid cell name: %r" % (cell,))
        return letters + str(row)

    @staticmethod
    def _name_to_rc(name: str):
        m = re.match(r"^([A-Z]+)(\d+)$", name)
        col = 0
        for ch in m.group(1):
            col = col * 26 + (ord(ch) - 64)
        row = int(m.group(2))
        return row, col

    @staticmethod
    def _rc_to_name(row: int, col: int) -> str:
        s = ""
        c = col
        while True:
            s = chr(65 + (c - 1) % 26) + s
            c = (c - 1) // 26
            if c == 0:
                break
        return s + str(row)

    # ------------------------------------------------------------------
    # Tokenizer
    # ------------------------------------------------------------------
    @staticmethod
    def _tokenize(text: str):
        tokens = []
        i = 0
        n = len(text)
        while i < n:
            c = text[i]
            if c.isspace():
                i += 1
                continue
            if c in "+-*/(),:":
                tokens.append(c)
                i += 1
                continue
            if c.isdigit():
                j = i
                while j < n and text[j].isdigit():
                    j += 1
                if j < n and text[j] == "." and j + 1 < n and text[j + 1].isdigit():
                    j += 1
                    while j < n and text[j].isdigit():
                        j += 1
                tokens.append(("NUMBER", text[i:j]))
                i = j
                continue
            if c.isalpha():
                j = i
                while j < n and text[j].isalpha():
                    j += 1
                word = text[i:j]
                up = word.upper()
                if up in ("SUM", "MIN", "MAX", "AVG"):
                    tokens.append(("FUNC", up))
                else:
                    letters = word[: len(word)]
                    rest = ""
                    k = j
                    while k < n and text[k].isdigit():
                        rest += text[k]
                        k += 1
                    if rest:
                        try:
                            cn = Sheet._normalize(word + rest)
                            tokens.append(("CELL", cn))
                        except ValueError:
                            tokens.append(("BAD", word + rest))
                        i = k
                    else:
                        tokens.append(("BAD", word))
                    continue
                i = j
                continue
            raise ValueError("bad char")
        return tokens

    # ------------------------------------------------------------------
    # Parser -> AST
    # ------------------------------------------------------------------
    class _Parser:
        def __init__(self, tokens):
            self.toks = tokens
            self.pos = 0

        def peek(self):
            if self.pos < len(self.toks):
                return self.toks[self.pos]
            return None

        def next(self):
            tok = self.peek()
            self.pos += 1
            return tok

        def expect_op(self, op):
            t = self.next()
            if t != op:
                raise ValueError("expected %s" % op)

        def parse_expr(self):
            val = self.parse_term()
            while True:
                t = self.peek()
                if t == "+":
                    self.next()
                    rhs = self.parse_term()
                    val = ("bin", "+", val, rhs)
                elif t == "-":
                    self.next()
                    rhs = self.parse_term()
                    val = ("bin", "-", val, rhs)
                else:
                    break
            return val

        def parse_term(self):
            val = self.parse_unary()
            while True:
                t = self.peek()
                if t == "*":
                    self.next()
                    rhs = self.parse_unary()
                    val = ("bin", "*", val, rhs)
                elif t == "/":
                    self.next()
                    rhs = self.parse_unary()
                    val = ("bin", "/", val, rhs)
                else:
                    break
            return val

        def parse_unary(self):
            t = self.peek()
            if t == "-":
                self.next()
                return ("neg", self.parse_unary())
            if t == "+":
                self.next()
                return self.parse_unary()
            return self.parse_primary()

        def parse_primary(self):
            t = self.next()
            if t is None:
                raise ValueError("unexpected end")
            kind = t[0] if isinstance(t, tuple) else t
            if kind == "NUMBER":
                s = t[1]
                if "." in s:
                    return ("num", float(s))
                return ("num", int(s))
            if kind == "CELL":
                return ("cell", t[1])
            if kind == "FUNC":
                fn = t[1]
                self.expect_op("(")
                args = []
                if self.peek() != ")":
                    while True:
                        args.append(self.parse_arg())
                        t2 = self.next()
                        if t2 == ",":
                            continue
                        if t2 == ")":
                            break
                        raise ValueError("expected , or )")
                else:
                    self.expect_op(")")
                return ("func", fn, args)
            if kind == "(":
                e = self.parse_expr()
                self.expect_op(")")
                return e
            raise ValueError("unexpected token")

        def parse_arg(self):
            first = self.peek()
            fk = first[0] if isinstance(first, tuple) else first
            if fk == "CELL":
                cell = self.next()[1]
                nxt = self.next()
                if nxt != ":":
                    raise ValueError("range syntax")
                second = self.next()
                if not (isinstance(second, tuple) and second[0] == "CELL"):
                    raise ValueError("range syntax")
                return ("range", cell, second[1])
            return self.parse_expr()

    @classmethod
    def _parse_formula(cls, raw: str):
        toks = cls._tokenize(raw)
        p = cls._Parser(toks)
        ast = p.parse_expr()
        if p.pos != len(p.toks):
            raise ValueError("trailing garbage")
        return ast

    # ------------------------------------------------------------------
    # Evaluation with cycle detection
    # ------------------------------------------------------------------
    def _compute(self, root: str):
        state = {}
        visited = set()
        on_stack = set()
        stack = [root]
        result = None
        while stack:
            node = stack[-1]
            st = state.get(node)
            if st is None:
                state[node] = "visiting"
                visited.add(node)
                on_stack.add(node)
                raw = self._cells.get(node, "")
                if raw.startswith("="):
                    try:
                        ast = self._parse_formula(raw[1:])
                    except Exception:
                        state[node] = "#ERROR!"
                        visited.discard(node)
                        on_stack.discard(node)
                        stack.pop()
                        result = state[node]
                        continue
                    deps = self._deps(ast)
                    children = []
                    for d in deps:
                        if d in on_stack:
                            state[node] = "#CYCLE!"
                            visited.discard(node)
                            on_stack.discard(node)
                            stack.pop()
                            result = state[node]
                            break
                        if d not in state:
                            children.append(d)
                    if children:
                        stack.extend(children)
                    else:
                        val = self._eval_ast(ast, state)
                        state[node] = val
                        visited.discard(node)
                        on_stack.discard(node)
                        stack.pop()
                        result = state[node]
                else:
                    state[node] = self._literal_value(raw)
                    visited.discard(node)
                    on_stack.discard(node)
                    stack.pop()
                    result = state[node]
            else:
                stack.pop()
        return state.get(root)

    @classmethod
    def _deps(cls, ast):
        out = set()
        stack = [ast]
        while stack:
            a = stack.pop()
            if isinstance(a, tuple):
                tag = a[0]
                if tag == "cell":
                    out.add(a[1])
                elif tag == "func":
                    for arg in a[2]:
                        stack.append(arg)
                elif tag == "range":
                    out.add(a[1])
                    out.add(a[2])
                elif tag in ("bin", "neg"):
                    for x in a[1:]:
                        if isinstance(x, tuple):
                            stack.append(x)
        return out

    def _literal_value(self, raw: str):
        if raw == "":
            return None
        if raw.startswith("="):
            return raw
        s = raw.strip()
        if re.fullmatch(r"-?\d+", s):
            return int(s)
        try:
            f = float(s)
        except (ValueError, OverflowError):
            return raw
        if math.isfinite(f):
            return f
        return raw

    def _eval_ast(self, ast, state):
        if isinstance(ast, tuple):
            tag = ast[0]
            if tag == "num":
                return ast[1]
            if tag == "cell":
                v = state.get(ast[1])
                if v is None:
                    return 0
                if isinstance(v, str) and v.startswith("#"):
                    return v
                if isinstance(v, (int, float)):
                    return v
                return "#VALUE!"
            if tag == "neg":
                v = self._eval_ast(ast[1], state)
                if isinstance(v, str) and v.startswith("#"):
                    return v
                return -v
            if tag == "bin":
                op = ast[1]
                l = self._eval_ast(ast[2], state)
                if isinstance(l, str) and l.startswith("#"):
                    return l
                r = self._eval_ast(ast[3], state)
                if isinstance(r, str) and r.startswith("#"):
                    return r
                try:
                    if op == "+":
                        return l + r
                    if op == "-":
                        return l - r
                    if op == "*":
                        return l * r
                    if op == "/":
                        if r == 0:
                            return "#DIV/0!"
                        return l / r
                except Exception:
                    return "#ERROR!"
                return "#ERROR!"
            if tag == "func":
                fn = ast[1]
                args = ast[2]
                nums = []
                for a in args:
                    if isinstance(a, tuple) and a[0] == "range":
                        c1 = self._name_to_rc(a[1])
                        c2 = self._name_to_rc(a[2])
                        rmin = min(c1[0], c2[0])
                        rmax = max(c1[0], c2[0])
                        colmin = min(c1[1], c2[1])
                        colmax = max(c1[1], c2[1])
                        for r in range(rmin, rmax + 1):
                            for c in range(colmin, colmax + 1):
                                nm = self._rc_to_name(r, c)
                                v = state.get(nm)
                                if v is None:
                                    continue
                                if isinstance(v, str) and v.startswith("#"):
                                    return v
                                if isinstance(v, (int, float)):
                                    nums.append(v)
                    else:
                        v = self._eval_ast(a, state)
                        if isinstance(v, str) and v.startswith("#"):
                            return v
                        if isinstance(v, (int, float)):
                            nums.append(v)
                if fn == "SUM":
                    return sum(nums)
                if fn == "MIN":
                    return min(nums) if nums else 0
                if fn == "MAX":
                    return max(nums) if nums else 0
                if fn == "AVG":
                    if not nums:
                        return "#DIV/0!"
                    return sum(nums) / len(nums)
                return "#ERROR!"
        return ast
```
