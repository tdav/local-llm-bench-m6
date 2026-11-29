import math
import re

class Sheet:
    def __init__(self):
        self._raw = {}  # normalized cell name -> raw string
        self._parse_cache = {}  # raw string -> (ast, deps) or (None, ())
        self._err_set = ("#ERROR!", "#DIV/0!", "#VALUE!", "#CYCLE!")

    # ---------- cell names ----------
    _NAME_RE = re.compile(r'^([A-Za-z]+)([0-9]+)$')

    def _norm(self, cell):
        if not isinstance(cell, str):
            raise ValueError("invalid cell name")
        m = self._NAME_RE.match(cell)
        if not m:
            raise ValueError("invalid cell name")
        col = m.group(1).upper()
        row_s = m.group(2)
        if len(row_s) > 1 and row_s[0] == '0':
            raise ValueError("invalid cell name")
        row = int(row_s)
        if row < 1:
            raise ValueError("invalid cell name")
        return col + row_s

    # ---------- value parsing ----------
    _INT_RE = re.compile(r'^-?[0-9]+$')

    def _parse_value(self, value):
        s = value.strip()
        m = self._INT_RE.match(s)
        if m:
            return int(s)
        try:
            f = float(s)
        except ValueError:
            return value
        if math.isfinite(f):
            return f
        return value

    # ---------- formulas ----------
    _TOKEN_RE = re.compile(r'^\s*(?:([0-9]+(?:\.[0-9]+)?)|([A-Za-z]+[0-9]*)|([+\-*/(),:]))')

    def _tokenize(self, s):
        toks = []
        i = 0
        n = len(s)
        while i < n:
            m = self._TOKEN_RE.match(s, i)
            if not m:
                raise ValueError("bad token")
            i = m.end()
            num, id_, op = m.group(1), m.group(2), m.group(3)
            if num is not None:
                toks.append(('num', num))
            elif id_ is not None:
                toks.append(('id', id_))
            else:
                toks.append(('op', op))
        if not toks:
            raise ValueError("empty formula")
        return toks

    def _parse_formula(self, raw):
        # raw starts with '='
        body = raw[1:]
        try:
            toks = self._tokenize(body)
        except ValueError:
            return None, ()
        self._parse_tokens = toks
        self._parse_pos = 0
        try:
            node = self._parse_expr()
            if self._parse_pos != len(toks):
                raise ValueError("trailing garbage")
            return node, self._deps_of(node)
        except ValueError:
            return None, ()

    def _deps_of(self, node):
        kind = node[0]
        if kind == 'cell':
            return (node[1],)
        if kind == 'neg':
            return self._deps_of(node[1])
        if kind == 'bin':
            return self._deps_of(node[2]) + self._deps_of(node[3])
        if kind == 'range':
            return self._range_cells(node[1], node[2])
        if kind == 'call':
            out = []
            for arg in node[2]:
                out.extend(self._deps_of(arg))
            return tuple(out)
        return ()

    @staticmethod
    def _col_to_idx(col):
        idx = 0
        for ch in col:
            idx = idx * 26 + (ord(ch) - ord('A') + 1)
        return idx

    @staticmethod
    def _idx_to_col(idx):
        s = ''
        while idx > 0:
            idx, r = divmod(idx - 1, 26)
            s = chr(ord('A') + r) + s
        return s

    def _range_cells(self, a, b):
        m1 = self._NAME_RE.match(a)
        m2 = self._NAME_RE.match(b)
        c1 = self._col_to_idx(m1.group(1))
        c2 = self._col_to_idx(m2.group(1))
        r1 = int(m1.group(2))
        r2 = int(m2.group(2))
        lo_c, hi_c = min(c1, c2), max(c1, c2)
        lo_r, hi_r = min(r1, r2), max(r1, r2)
        cells = []
        for r in range(lo_r, hi_r + 1):
            for c in range(lo_c, hi_c + 1):
                cells.append(self._idx_to_col(c) + str(r))
        return tuple(cells)

    def _peek(self):
        toks = self._parse_tokens
        i = self._parse_pos
        if i >= len(toks):
            return None
        return toks[i]

    def _next(self):
        toks = self._parse_tokens
        i = self._parse_pos
        if i >= len(toks):
            raise ValueError("unexpected end")
        self._parse_pos = i + 1
        return toks[i]

    def _expect_op(self, op):
        tok = self._next()
        if tok != ('op', op):
            raise ValueError("expected %s" % op)

    def _parse_expr(self):
        node = self._parse_term()
        while True:
            tok = self._peek()
            if tok == ('op', '+'):
                self._next()
                node = ('bin', '+', node, self._parse_term())
            elif tok == ('op', '-'):
                self._next()
                node = ('bin', '-', node, self._parse_term())
            else:
                return node

    def _parse_term(self):
        node = self._parse_unary()
        while True:
            tok = self._peek()
            if tok == ('op', '*'):
                self._next()
                node = ('bin', '*', node, self._parse_unary())
            elif tok == ('op', '/'):
                self._next()
                node = ('bin', '/', node, self._parse_unary())
            else:
                return node

    def _parse_unary(self):
        tok = self._peek()
        if tok == ('op', '-'):
            self._next()
            return ('neg', self._parse_unary())
        if tok == ('op', '+'):
            self._next()
            return self._parse_unary()
        return self._parse_primary()

    def _parse_primary(self):
        tok = self._peek()
        if tok is None:
            raise ValueError("unexpected end")
        if tok[0] == 'num':
            self._next()
            raw = tok[1]
            if '.' in raw:
                return ('num', float(raw))
            return ('num', int(raw))
        if tok[0] == 'id':
            name = tok[1]
            cm = re.match(r'^([A-Za-z]+)([0-9]+)$', name)
            if cm:
                self._next()
                try:
                    return ('cell', self._norm(name))
                except ValueError:
                    raise ValueError("invalid cell")
            # bare function name
            self._next()
            if self._peek() != ('op', '('):
                raise ValueError("bare identifier")
            func = name.upper()
            if func not in ('SUM', 'MIN', 'MAX', 'AVG'):
                raise ValueError("unknown function")
            self._next()  # '('
            args = []
            if self._peek() == ('op', ')'):
                self._next()
                return ('call', func, tuple(args))
            while True:
                args.append(self._parse_arg())
                tok = self._peek()
                if tok == ('op', ','):
                    self._next()
                    continue
                if tok == ('op', ')'):
                    self._next()
                    return ('call', func, tuple(args))
                raise ValueError("expected , or )")
        if tok == ('op', '('):
            self._next()
            node = self._parse_expr()
            self._expect_op(')')
            return node
        raise ValueError("unexpected token")

    def _parse_arg(self):
        tok = self._peek()
        if tok is None:
            raise ValueError("unexpected end")
        if tok[0] == 'id':
            cm = re.match(r'^([A-Za-z]+)([0-9]+)$', tok[1])
            if cm:
                toks = self._parse_tokens
                i = self._parse_pos
                if (i + 1) < len(toks) and toks[i + 1] == ('op', ':'):
                    self._next()  # cell
                    try:
                        c1 = self._norm(tok[1])
                    except ValueError:
                        raise ValueError("invalid cell")
                    self._next()  # ':'
                    tok2 = self._next()
                    if tok2[0] != 'id':
                        raise ValueError("expected cell")
                    cm2 = re.match(r'^([A-Za-z]+)([0-9]+)$', tok2[1])
                    if not cm2:
                        raise ValueError("expected cell")
                    try:
                        c2 = self._norm(tok2[1])
                    except ValueError:
                        raise ValueError("invalid cell")
                    return ('range', c1, c2)
        return self._parse_expr()

    def _get_parsed(self, raw):
        val = self._parse_cache.get(raw, None)
        if val is _MISSING:
            val = self._parse_formula(raw)
            self._parse_cache[raw] = val
        return val

    def _deps_and_ast(self, raw):
        return self._get_parsed(raw)

    # sentinel
    _MISSING = object()

    # ---------- internal evaluation ----------
    class _Err:
        __slots__ = ('code',)
        def __init__(self, code):
            self.code = code

    def _err(self, code):
        return self._Err(code)

    def _is_err(self, v):
        return isinstance(v, self._Err)

    def _value_of_cell(self, name, memo, cycle_set):
        if name in cycle_set:
            return self._err('#CYCLE!')
        if name in memo:
            return memo[name]
        return self._err('#ERROR!')  # unreachable

    def _eval_num(self, v):
        return v

    def _eval_ast(self, node, memo, cycle_set):
        kind = node[0]
        if kind == 'num':
            return node[1]
        if kind == 'cell':
            return self._value_of_cell(node[1], memo, cycle_set)
        if kind == 'neg':
            v = self._eval_ast(node[1], memo, cycle_set)
            if self._is_err(v):
                return v
            if v is None:
                v = 0
            if isinstance(v, str):
                return self._err('#VALUE!')
            return -v
        if kind == 'bin':
            _, op, lnode, rnode = node
            l = self._eval_ast(lnode, memo, cycle_set)
            if self._is_err(l):
                return l
            r = self._eval_ast(rnode, memo, cycle_set)
            if self._is_err(r):
                return r
            if l is None:
                l = 0
            if r is None:
                r = 0
            if isinstance(l, str) or isinstance(r, str):
                return self._err('#VALUE!')
            try:
                if op == '+':
                    return l + r
                if op == '-':
                    return l - r
                if op == '*':
                    return l * r
                if op == '/':
                    if r == 0:
                        return self._err('#DIV/0!')
                    return l / r
            except Exception:
                return self._err('#ERROR!')
        if kind == 'call':
            _, func, args = node
            vals = []
            for arg in args:
                if arg[0] == 'range':
                    nums = []
                    for cell in self._range_cells(arg[1], arg[2]):
                        v = self._value_of_cell(cell, memo, cycle_set)
                        if self._is_err(v):
                            return v
                        if v is None:
                            continue
                        if isinstance(v, str):
                            continue
                        nums.append(v)
                    vals.append(nums)
                else:
                    v = self._eval_ast(arg, memo, cycle_set)
                    if self._is_err(v):
                        return v
                    if v is None:
                        vals.append(0)
                    elif isinstance(v, str):
                        return self._err('#VALUE!')
                    else:
                        vals.append([v])
            # aggregate
            flat = []
            for group in vals:
                flat.extend(group)
            try:
                if func == 'SUM':
                    return sum(flat)
                if func == 'MIN':
                    return min(flat) if flat else 0
                if func == 'MAX':
                    return max(flat) if flat else 0
                if func == 'AVG':
                    if not flat:
                        return self._err('#DIV/0!')
                    return sum(flat) / len(flat)
            except Exception:
                return self._err('#ERROR!')
        return self._err('#ERROR!')

    # public API
    def set(self, cell, value):
        name = self._norm(cell)
        raw = value
        if raw is None:
            raw = ''
        if raw == '':
            self._raw.pop(name, None)
            return
        self._raw[name] = raw

    def get_raw(self, cell):
        name = self._norm(cell)
        return self._raw.get(name, '')

    def _compute_all(self, start):
        raw = self._raw.get(start, None)
        cycle_set = set()
        memo = {}
        # state machines
        state = {}
        in_path = set()
        path = []
        order = []
        # guard for missing start (still reachable)
        state[start] = 'visiting'
        in_path.add(start)
        path.append(start)
        stack = [(start, iter(self._deps_of_cell(start)))]
        while stack:
            node, it = stack[-1]
            child = None
            for c in it:
                if state.get(c) == 'done':
                    continue
                child = c
                break
            if child is None:
                stack.pop()
                in_path.remove(node)
                path.pop()
                state[node] = 'done'
                order.append(node)
                continue
            st = state.get(child)
            if st == 'visiting':
                idx = path.index(child)
                cycle_nodes = set(path[idx:])
                cycle_set.update(cycle_nodes)
                continue
            if st == 'done':
                continue
            # unvisited
            state[child] = 'visiting'
            in_path.add(child)
            path.append(child)
            stack.append((child, iter(self._deps_of_cell(child))))

        for node in order:
            memo[node] = self._compute_value(node, memo, cycle_set)
        return memo.get(start)

    def _deps_of_cell(self, name):
        raw = self._raw.get(name, None)
        if raw is None or raw == '' or not raw.startswith('='):
            return ()
        ast, deps = self._get_parsed(raw)
        if ast is None:
            return ()
        return deps

    def _compute_value(self, name, memo, cycle_set):
        if name in cycle_set:
            return self._err('#CYCLE!')
        raw = self._raw.get(name, None)
        if raw is None or raw == '':
            return None
        if raw.startswith('='):
            ast, _ = self._get_parsed(raw)
            if ast is None:
                return self._err('#ERROR!')
            return self._eval_ast(ast, memo, cycle_set)
        v = self._parse_value(raw)
        if isinstance(v, _Err_class_placeholder):
            return v
        return v

    def get(self, cell):
        name = self._norm(cell)
        value = self._compute_all(name)
        if isinstance(value, self._Err):
            return value.code
        return value

_Err_class_placeholder = object  # never matched; placeholder guard
