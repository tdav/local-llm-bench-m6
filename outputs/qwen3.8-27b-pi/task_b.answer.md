# task_b

## reasoning



## content

```python
import re
import math

_CELL_RE = re.compile(r'^([A-Za-z]+)([0-9]+)$')
_INT_RE = re.compile(r'^-?[0-9]+$')


class _CellRef:
    __slots__ = ('col', 'row')

    def __init__(self, col, row):
        self.col = col
        self.row = row

    @staticmethod
    def col_to_idx(s):
        n = 0
        for c in s:
            n = n * 26 + (ord(c.upper()) - ord('A') + 1)
        return n

    @staticmethod
    def idx_to_col(n):
        s = ''
        while n > 0:
            n -= 1
            s = chr(ord('A') + (n % 26)) + s
            n //= 26
        return s

    @classmethod
    def parse(cls, name):
        m = _CELL_RE.match(name)
        if not m:
            raise ValueError('invalid cell name: %r' % name)
        col_s, row_s = m.group(1), m.group(2)
        if row_s.startswith('0'):
            raise ValueError('invalid cell name: %r' % name)
        row = int(row_s)
        if row < 1:
            raise ValueError('invalid cell name: %r' % name)
        col = cls.col_to_idx(col_s)
        return cls(col, row)

    def key(self):
        return (self.col, self.row)

    def __repr__(self):
        return '%s%d' % (self.idx_to_col(self.col), self.row)


class _Err:
    __slots__ = ('msg',)

    def __init__(self, msg):
        self.msg = msg

    def __repr__(self):
        return self.msg


ERR_ERROR = _Err('#ERROR!')
ERR_DIV0 = _Err('#DIV/0!')
ERR_VALUE = _Err('#VALUE!')
ERR_CYCLE = _Err('#CYCLE!')


def _is_err(v):
    return isinstance(v, _Err)


def _num_or_zero(v):
    if v is None:
        return 0
    if _is_err(v):
        return v
    if isinstance(v, (int, float)):
        return v
    return ERR_VALUE


class _Token:
    __slots__ = ('kind', 'val')

    def __init__(self, kind, val):
        self.kind = kind
        self.val = val


def _tokenize(s):
    tokens = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
            continue
        if c.isdigit() or c == '.':
            j = i
            seen_dot = False
            while j < n and (s[j].isdigit() or (s[j] == '.' and not seen_dot)):
                if s[j] == '.':
                    seen_dot = True
                j += 1
            tokens.append(_Token('NUM', s[i:j]))
            i = j
        elif c.isalpha() or c == '_':
            j = i
            while j < n and (s[j].isalnum() or s[j] == '_'):
                j += 1
            tokens.append(_Token('ID', s[i:j]))
            i = j
        elif c in '+-*/(),:=':
            tokens.append(_Token('OP', c))
            i += 1
        else:
            raise ValueError('bad char')
    return tokens


class _Parser:
    def __init__(self, tokens):
        self.toks = tokens
        self.pos = 0

    def peek(self):
        if self.pos < len(self.toks):
            return self.toks[self.pos]
        return None

    def next(self):
        t = self.peek()
        if t is None:
            raise ValueError('unexpected end')
        self.pos += 1
        return t

    def expect_op(self, op):
        t = self.next()
        if t.kind != 'OP' or t.val != op:
            raise ValueError('expected %r' % op)

    def parse_expr(self):
        v = self.parse_term()
        while True:
            t = self.peek()
            if t is not None and t.kind == 'OP' and t.val in ('+', '-'):
                self.next()
                r = self.parse_term()
                if _is_err(v):
                    v = v
                elif _is_err(r):
                    v = r
                else:
                    lv = _num_or_zero(v)
                    rv = _num_or_zero(r)
                    if _is_err(lv):
                        v = lv
                    elif _is_err(rv):
                        v = rv
                    elif t.val == '+':
                        v = lv + rv
                    else:
                        v = lv - rv
            else:
                break
        return v

    def parse_term(self):
        v = self.parse_unary()
        while True:
            t = self.peek()
            if t is not None and t.kind == 'OP' and t.val in ('*', '/'):
                self.next()
                r = self.parse_unary()
                if _is_err(v):
                    v = v
                elif _is_err(r):
                    v = r
                else:
                    lv = _num_or_zero(v)
                    rv = _num_or_zero(r)
                    if _is_err(lv):
                        v = lv
                    elif _is_err(rv):
                        v = rv
                    elif t.val == '*':
                        v = lv * rv
                    else:
                        if rv == 0:
                            v = ERR_DIV0
                        else:
                            v = lv / rv
            else:
                break
        return v

    def parse_unary(self):
        t = self.peek()
        if t is not None and t.kind == 'OP' and t.val in ('+', '-'):
            self.next()
            v = self.parse_unary()
            if _is_err(v):
                return v
            if t.val == '-':
                return -v
            return v
        return self.parse_primary()

    def parse_primary(self):
        t = self.peek()
        if t is None:
            raise ValueError('unexpected end')
        if t.kind == 'OP' and t.val == '(':
            self.next()
            v = self.parse_expr()
            self.expect_op(')')
            return v
        if t.kind == 'NUM':
            self.next()
            s = t.val
            if '.' in s:
                return float(s)
            return int(s)
        if t.kind == 'ID':
            self.next()
            # could be function or cell
            nxt = self.peek()
            if nxt is not None and nxt.kind == 'OP' and nxt.val == '(':
                fname = t.val.upper()
                if fname not in ('SUM', 'MIN', 'MAX', 'AVG'):
                    return ERR_ERROR
                self.next()  # consume (
                args = []
                if self.peek() is not None and self.peek().kind == 'OP' and self.peek().val == ')':
                    self.next()
                else:
                    while True:
                        arg = self.parse_arg()
                        args.append(arg)
                        t2 = self.peek()
                        if t2 is not None and t2.kind == 'OP' and t2.val == ',':
                            self.next()
                            continue
                        break
                self.expect_op(')')
                return self._call_fn(fname, args)
            else:
                # cell reference
                try:
                    ref = _CellRef.parse(t.val)
                except ValueError:
                    return ERR_ERROR
                return ('cell', ref)
        raise ValueError('unexpected token')

    def parse_arg(self):
        # RANGE := CELL ":" CELL  or  expr
        # We need to detect if this is a range: CELL ':' CELL
        t = self.peek()
        if t is not None and t.kind == 'ID':
            # try to parse as cell, then check for ':'
            save = self.pos
            try:
                cell_tok = self.next()
                ref1 = _CellRef.parse(cell_tok.val)
                nxt = self.peek()
                if nxt is not None and nxt.kind == 'OP' and nxt.val == ':':
                    self.next()
                    cell_tok2 = self.next()
                    ref2 = _CellRef.parse(cell_tok2.val)
                    return ('range', ref1, ref2)
                else:
                    # not a range, it's just a cell expr
                    self.pos = save
                    return self.parse_expr()
            except ValueError:
                self.pos = save
                return self.parse_expr()
        return self.parse_expr()

    def _call_fn(self, fname, args):
        # evaluate args, collect numbers
        nums = []
        for a in args:
            if isinstance(a, tuple) and a[0] == 'range':
                _, r1, r2 = a
                cmin = min(r1.col, r2.col)
                cmax = max(r1.col, r2.col)
                rmin = min(r1.row, r2.row)
                rmax = max(r1.row, r2.row)
                for c in range(cmin, cmax + 1):
                    for r in range(rmin, rmax + 1):
                        v = self._get_cell_val(_CellRef(c, r))
                        if _is_err(v):
                            return v
                        if isinstance(v, (int, float)):
                            nums.append(v)
            elif isinstance(a, tuple) and a[0] == 'cell':
                v = self._get_cell_val(a[1])
                if _is_err(v):
                    return v
                if isinstance(v, (int, float)):
                    nums.append(v)
                elif v is None:
                    pass
                else:
                    return ERR_VALUE
            else:
                v = a
                if _is_err(v):
                    return v
                if isinstance(v, (int, float)):
                    nums.append(v)
                elif v is None:
                    pass
                else:
                    return ERR_VALUE
        if fname == 'SUM':
            return sum(nums)
        elif fname == 'MIN':
            if not nums:
                return 0
            return min(nums)
        elif fname == 'MAX':
            if not nums:
                return 0
            return max(nums)
        elif fname == 'AVG':
            if not nums:
                return ERR_DIV0
            return sum(nums) / len(nums)
        return ERR_ERROR

    def _get_cell_val(self, ref):
        # This is a placeholder; actual evaluation is done by the Sheet
        # The parser produces an AST-like structure; we'll restructure.
        raise NotImplementedError


# We need a different approach: parse into an AST, then evaluate with the Sheet.

class _AST:
    pass


class _Num(_AST):
    __slots__ = ('val',)

    def __init__(self, val):
        self.val = val


class _Cell(_AST):
    __slots__ = ('ref',)

    def __init__(self, ref):
        self.ref = ref


class _BinOp(_AST):
    __slots__ = ('op', 'l', 'r')

    def __init__(self, op, l, r):
        self.op = op
        self.l = l
        self.r = r


class _UnaryOp(_AST):
    __slots__ = ('op', 'v')

    def __init__(self, op, v):
        self.op = op
        self.v = v


class _FuncCall(_AST):
    __slots__ = ('name', 'args')

    def __init__(self, name, args):
        self.name = name
        self.args = args


class _Range(_AST):
    __slots__ = ('r1', 'r2')

    def __init__(self, r1, r2):
        self.r1 = r1
        self.r2 = r2


def _parse_formula(s):
    """Parse a formula string (starting with '=') into an AST.
    Returns AST or raises ValueError."""
    if not s.startswith('='):
        raise ValueError('not a formula')
    body = s[1:]
    tokens = _tokenize(body)
    p = _Parser2(tokens)
    ast = p.parse_expr()
    if p.pos != len(tokens):
        raise ValueError('trailing garbage')
    return ast


class _Parser2:
    def __init__(self, tokens):
        self.toks = tokens
        self.pos = 0

    def peek(self):
        if self.pos < len(self.toks):
            return self.toks[self.pos]
        return None

    def next(self):
        t = self.peek()
        if t is None:
            raise ValueError('unexpected end')
        self.pos += 1
        return t

    def expect_op(self, op):
        t = self.next()
        if t.kind != 'OP' or t.val != op:
            raise ValueError('expected %r' % op)

    def parse_expr(self):
        v = self.parse_term()
        while True:
            t = self.peek()
            if t is not None and t.kind == 'OP' and t.val in ('+', '-'):
                self.next()
                r = self.parse_term()
                v = _BinOp(t.val, v, r)
            else:
                break
        return v

    def parse_term(self):
        v = self.parse_unary()
        while True:
            t = self.peek()
            if t is not None and t.kind == 'OP' and t.val in ('*', '/'):
                self.next()
                r = self.parse_unary()
                v = _BinOp(t.val, v, r)
            else:
                break
        return v

    def parse_unary(self):
        t = self.peek()
        if t is not None and t.kind == 'OP' and t.val in ('+', '-'):
            self.next()
            v = self.parse_unary()
            return _UnaryOp(t.val, v)
        return self.parse_primary()

    def parse_primary(self):
        t = self.peek()
        if t is None:
            raise ValueError('unexpected end')
        if t.kind == 'OP' and t.val == '(':
            self.next()
            v = self.parse_expr()
            self.expect_op(')')
            return v
        if t.kind == 'NUM':
            self.next()
            s = t.val
            if '.' in s:
                return _Num(float(s))
            return _Num(int(s))
        if t.kind == 'ID':
            self.next()
            nxt = self.peek()
            if nxt is not None and nxt.kind == 'OP' and nxt.val == '(':
                fname = t.val.upper()
                if fname not in ('SUM', 'MIN', 'MAX', 'AVG'):
                    raise ValueError('unknown function')
                self.next()  # consume (
                args = []
                if self.peek() is not None and self.peek().kind == 'OP' and self.peek().val == ')':
                    self.next()
                else:
                    while True:
                        arg = self.parse_arg()
                        args.append(arg)
                        t2 = self.peek()
                        if t2 is not None and t2.kind == 'OP' and t2.val == ',':
                            self.next()
                            continue
                        break
                self.expect_op(')')
                return _FuncCall(fname, args)
            else:
                try:
                    ref = _CellRef.parse(t.val)
                except ValueError:
                    raise ValueError('invalid cell name in formula')
                return _Cell(ref)
        raise ValueError('unexpected token')

    def parse_arg(self):
        t = self.peek()
        if t is not None and t.kind == 'ID':
            save = self.pos
            try:
                cell_tok = self.next()
                ref1 = _CellRef.parse(cell_tok.val)
                nxt = self.peek()
                if nxt is not None and nxt.kind == 'OP' and nxt.val == ':':
                    self.next()
                    cell_tok2 = self.next()
                    ref2 = _CellRef.parse(cell_tok2.val)
                    return _Range(ref1, ref2)
                else:
                    self.pos = save
                    return self.parse_expr()
            except ValueError:
                self.pos = save
                return self.parse_expr()
        return self.parse_expr()


def _eval_ast(ast, sheet, visiting):
    """Evaluate an AST node. Returns int, float, str, None, or _Err."""
    if isinstance(ast, _Num):
        return ast.val
    if isinstance(ast, _Cell):
        return sheet._eval_cell(ast.ref, visiting)
    if isinstance(ast, _BinOp):
        lv = _eval_ast(ast.l, sheet, visiting)
        if _is_err(lv):
            return lv
        rv = _eval_ast(ast.r, sheet, visiting)
        if _is_err(rv):
            return rv
        ln = _num_or_zero(lv)
        if _is_err(ln):
            return ln
        rn = _num_or_zero(rv)
        if _is_err(rn):
            return rn
        if ast.op == '+':
            return ln + rn
        elif ast.op == '-':
            return ln - rn
        elif ast.op == '*':
            return ln * rn
        else:  # /
            if rn == 0:
                return ERR_DIV0
            return ln / rn
    if isinstance(ast, _UnaryOp):
        v = _eval_ast(ast.v, sheet, visiting)
        if _is_err(v):
            return v
        if ast.op == '-':
            return -v
        return v
    if isinstance(ast, _FuncCall):
        nums = []
        for arg in ast.args:
            if isinstance(arg, _Range):
                cmin = min(arg.r1.col, arg.r2.col)
                cmax = max(arg.r1.col, arg.r2.col)
                rmin = min(arg.r1.row, arg.r2.row)
                rmax = max(arg.r1.row, arg.r2.row)
                for c in range(cmin, cmax + 1):
                    for r in range(rmin, rmax + 1):
                        v = sheet._eval_cell(_CellRef(c, r), visiting)
                        if _is_err(v):
                            return v
                        if isinstance(v, (int, float)):
                            nums.append(v)
            else:
                v = _eval_ast(arg, sheet, visiting)
                if _is_err(v):
                    return v
                if isinstance(v, (int, float)):
                    nums.append(v)
                elif v is None:
                    pass
                else:
                    return ERR_VALUE
        if ast.name == 'SUM':
            return sum(nums)
        elif ast.name == 'MIN':
            if not nums:
                return 0
            return min(nums)
        elif ast.name == 'MAX':
            if not nums:
                return 0
            return max(nums)
        elif ast.name == 'AVG':
            if not nums:
                return ERR_DIV0
            return sum(nums) / len(nums)
        return ERR_ERROR
    raise ValueError('unknown AST node')


class Sheet:
    def __init__(self):
        self._cells = {}  # key -> raw string

    def _normalize_name(self, cell):
        if not isinstance(cell, str):
            raise ValueError('cell must be str')
        ref = _CellRef.parse(cell)
        return ref

    def set(self, cell: str, value: str) -> None:
        ref = self._normalize_name(cell)
        key = ref.key()
        if value == "
