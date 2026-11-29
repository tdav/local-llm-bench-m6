# task_b

## reasoning



## content

```python
import re
import math

_CELL_RE = re.compile(r'^[A-Za-z]+[1-9][0-9]*$')
_INT_RE = re.compile(r'^-?[0-9]+$')
_TOKEN_RE = re.compile(
    r'\s*(?:(?P<num>\d+(?:\.\d+)?)'
    r'|(?P<cell>[A-Za-z]+[1-9][0-9]*)'
    r'|(?P<func>[A-Za-z]+)'
    r'|(?P<op>[+\-*/(),:]))'
)

_ERRORS = {'#ERROR!', '#DIV/0!', '#VALUE!', '#CYCLE!'}


def _norm(name):
    return name.upper()


def _valid_cell(name):
    return bool(_CELL_RE.match(name))


def _col_to_num(col):
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - ord('A') + 1)
    return n


def _split_cell(name):
    i = 0
    while name[i].isalpha():
        i += 1
    return name[:i], int(name[i:])


def _iter_range(c1, c2):
    col1, row1 = _split_cell(c1)
    col2, row2 = _split_cell(c2)
    cn1, cn2 = _col_to_num(col1), _col_to_num(col2)
    rmin, rmax = min(row1, row2), max(row1, row2)
    for r in range(rmin, rmax + 1):
        for cn in range(min(cn1, cn2), max(cn1, cn2) + 1):
            # convert col num back to letters
            s = ''
            v = cn
            while v > 0:
                v, rem = divmod(v - 1, 26)
                s = chr(ord('A') + rem) + s
            yield s + str(r)


class _Parser:
    def __init__(self, s):
        self.tokens = []
        i = 0
        n = len(s)
        while i < n:
            m = _TOKEN_RE.match(s, i)
            if not m or m.end() == i:
                raise ValueError('parse')
            i = m.end()
            if m.group('num') is not None:
                self.tokens.append(('num', m.group('num')))
            elif m.group('cell') is not None:
                self.tokens.append(('cell', m.group('cell')))
            elif m.group('func') is not None:
                self.tokens.append(('func', m.group('func')))
            else:
                self.tokens.append(('op', m.group('op')))
        self.pos = 0

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return (None, None)

    def next(self):
        t = self.peek()
        self.pos += 1
        return t

    def expect_op(self, ch):
        t = self.next()
        if t != ('op', ch):
            raise ValueError('parse')

    def parse_expr(self):
        val = self.parse_term()
        while True:
            t = self.peek()
            if t == ('op', '+') or t == ('op', '-'):
                self.next()
                rhs = self.parse_term()
                val = self._arith(val, rhs, t[1])
            else:
                break
        return val

    def parse_term(self):
        val = self.parse_unary()
        while True:
            t = self.peek()
            if t == ('op', '*') or t == ('op', '/'):
                self.next()
                rhs = self.parse_unary()
                val = self._arith(val, rhs, t[1])
            else:
                break
        return val

    def parse_unary(self):
        t = self.peek()
        if t == ('op', '-'):
            self.next()
            return self._neg(self.parse_unary())
        if t == ('op', '+'):
            self.next()
            return self.parse_unary()
        return self.parse_primary()

    def parse_primary(self):
        t = self.peek()
        kind, val = t
        if kind == 'num':
            self.next()
            if '.' in val:
                return float(val)
            return int(val)
        if kind == 'cell':
            self.next()
            return ('cell', val.upper())
        if kind == 'func':
            self.next()
            fn = val.upper()
            self.expect_op('(')
            args = []
            if self.peek() != ('op', ')'):
                while True:
                    args.append(self.parse_arg())
                    t2 = self.peek()
                    if t2 == ('op', ','):
                        self.next()
                    elif t2 == ('op', ')'):
                        break
                    else:
                        raise ValueError('parse')
            self.expect_op(')')
            return ('func', fn, args)
        if kind == 'op' and val == '(':
            self.next()
            e = self.parse_expr()
            self.expect_op(')')
            return e
        raise ValueError('parse')

    def parse_arg(self):
        # try range: CELL ':' CELL
        t = self.peek()
        if t[0] == 'cell':
            c1 = t[1].upper()
            # look ahead for ':'
            if self.pos + 1 < len(self.tokens) and self.tokens[self.pos + 1] == ('op', ':'):
                self.next()  # consume cell
                self.next()  # consume ':'
                t2 = self.next()
                if t2[0] != 'cell':
                    raise ValueError('parse')
                c2 = t2[1].upper()
                return ('range', c1, c2)
        return self.parse_expr()

    def _arith(self, a, b, op):
        if isinstance(a, str) and a in _ERRORS:
            return a
        if isinstance(b, str) and b in _ERRORS:
            return b
        if not isinstance(a, (int, float)):
            return '#VALUE!'
        if not isinstance(b, (int, float)):
            return '#VALUE!'
        try:
            if op == '+':
                return a + b
            if op == '-':
                return a - b
            if op == '*':
                return a * b
            if op == '/':
                if b == 0:
                    return '#DIV/0!'
                return a / b
        except Exception:
            return '#ERROR!'
        return '#ERROR!'

    def _neg(self, v):
        if isinstance(v, str) and v in _ERRORS:
            return v
        if not isinstance(v, (int, float)):
            return '#VALUE!'
        return -v


class Sheet:
    def __init__(self):
        self._cells = {}
        self._cache = {}
        self._dirty = True

    def set(self, cell, value):
        if not _valid_cell(cell):
            raise ValueError('invalid cell name')
        name = _norm(cell)
        if value == '':
            self._cells.pop(name, None)
        else:
            self._cells[name] = value
        self._dirty = True

    def get_raw(self, cell):
        if not _valid_cell(cell):
            raise ValueError('invalid cell name')
        return self._cells.get(_norm(cell), '')

    def get(self, cell):
        if not _valid_cell(cell):
            raise ValueError('invalid cell name')
        name = _norm(cell)
        if self._dirty:
            self._rebuild()
            self._dirty = False
        return self._cache.get(name)

    def _rebuild(self):
        cells = self._cells
        # Build dependency graph: node -> list of nodes it depends on
        deps = {name: set() for name in cells}
        for name, val in cells.items():
            if val.startswith('='):
                self._collect_refs(val, deps[name])

    def _collect_refs(self, formula, out):
        # Tokenize and find cell references and ranges
        s = formula[1:]
        i = 0
        n = len(s)
        while i < n:
            m = _TOKEN_RE.match(s, i)
            if not m or m.end() == i:
                i += 1
                continue
            i = m.end()
            if m.group('cell') is not None:
                c = m.group('cell').upper()
                out.add(c)
                # check for range
                if i < n and s[i] == ':':
                    i += 1
                    m2 = _TOKEN_RE.match(s, i)
                    if m2 and m2.group('cell') is not None:
                        i = m2.end()
                        c2 = m2.group('cell').upper()
                        for ref in _iter_range(c, c2):
                            out.add(ref)
            elif m.group('func') is not None:
                # skip over function call to find args - but we already handle via tokens
                pass

    def _eval(self, name, visiting):
        if name in visiting:
            return '#CYCLE!'
        raw = self._cells.get(name)
        if raw is None:
            return None
        if not raw.startswith('='):
            return self._literal(raw)
        visiting.add(name)
        result = self._eval_formula(raw, visiting)
        visiting.discard(name)
        return result

    def _literal(self, s):
        t = s.strip()
        if _INT_RE.match(t):
            return int(t)
        try:
            f = float(t)
            if math.isfinite(f):
                return f
        except (ValueError, OverflowError):
            pass
        return s

    def _eval_formula(self, formula, visiting):
        try:
            parser = _Parser(formula[1:])
            result = parser.parse_expr()
            # ensure all tokens consumed
            if parser.pos != len(parser.tokens):
                return '#ERROR!'
        except Exception:
            return '#ERROR!'
        return self._resolve(result, visiting)

    def _resolve(self, node, visiting):
        if isinstance(node, (int, float)):
            return node
        if isinstance(node, str):
            return node
        if isinstance(node, tuple):
            if node[0] == 'cell':
                ref = node[1]
                if ref in visiting:
                    return '#CYCLE!'
                return self._eval(ref, visiting)
            if node[0] == 'func':
                _, fn, args = node
                return self._eval_func(fn, args, visiting)
            if node[0] == 'range':
                # range outside function is an error
                return '#ERROR!'
        return '#ERROR!'

    def _eval_func(self, fn, args, visiting):
        if fn not in ('SUM', 'MIN', 'MAX', 'AVG'):
            return '#ERROR!'
        numbers = []
        for arg in args:
            if isinstance(arg, tuple) and arg[0] == 'range':
                _, c1, c2 = arg
                for ref in _iter_range(c1, c2):
                    if ref in visiting:
                        return '#CYCLE!'
                    v = self._eval(ref, visiting)
                    if isinstance(v, str) and v in _ERRORS:
                        return v
                    if isinstance(v, (int, float)):
                        numbers.append(v)
                    # None and text ignored
            else:
                v = self._resolve(arg, visiting)
                if isinstance(v, str) and v in _ERRORS:
                    return v
                if isinstance(v, (int, float)):
                    numbers.append(v)
                elif v is None:
                    pass
                else:
                    return '#VALUE!'
        if fn == 'SUM':
            return sum(numbers)
        if fn == 'MIN':
            return min(numbers) if numbers else 0
        if fn == 'MAX':
            return max(numbers) if numbers else 0
        if fn == 'AVG':
            if not numbers:
                return '#DIV/0!'
            return sum(numbers) / len(numbers)
        return '#ERROR!'

    def _get_all(self):
        # Evaluate all cells, handling cycles
        cells = self._cells
        result = {}
        # First pass: identify cycles via DFS
        # Use iterative DFS to avoid recursion limit
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {name: WHITE for name in cells}
        cycle_nodes = set()

        for start in cells:
            if color[start] != WHITE:
                continue
            stack = [(start, iter(self._deps_of(start)))]
            color[start] = GRAY
            path = [start]
            while stack:
                node, it = stack[-1]
                advanced = False
                for dep in it:
                    if dep not in cells:
                        continue
                    if color[dep] == GRAY:
                        # found a cycle
                        # mark all nodes in cycle
                        idx = path.index(dep) if dep in path else 0
                        for n in path[idx:]:
                            cycle_nodes.add(n)
                    elif color[dep] == WHITE:
                        color[dep] = GRAY
                        path.append(dep)
                        stack.append((dep, iter(self._deps_of(dep))))
                        advanced = True
                        break
                if not advanced:
                    color[node] = BLACK
                    stack.pop()
                    path.pop()

        # Any node that depends on a cycle node also gets CYCLE
        # Propagate: if a node depends on a cycle node, it's affected
        affected = set(cycle_nodes)
        changed = True
        while changed:
            changed = False
            for name in cells:
                if name in affected:
                    continue
                for dep in self._deps_of(name):
                    if dep in affected:
                        affected.add(name)
                        changed = True
                        break

        # Now evaluate all cells iteratively using topological order where possible
        # For nodes in affected, result is #CYCLE!
        # For others, evaluate in dependency order

        # Build reverse deps (who depends on me)
        rdeps = {name: set() for name in cells}
        for name in cells:
            for dep in self._deps_of(name):
                if dep in rdeps:
                    rdeps[dep].add(name)

        # Evaluate: use a worklist approach
        # A node is ready when all its deps are evaluated
        evaluated = {}
        ready = []
        in_queue = set()

        for name in cells:
            if name in affected:
                evaluated[name] = '#CYCLE!'
                continue
            deps_in_cells = [d for d in self._deps_of(name) if d in cells]
            if not deps_in_cells:
                ready.append(name)
                in_queue.add(name)

        # Process ready nodes
        import heapq
        # Use a simple list-based queue
        queue = list(ready)
        while queue:
            name = queue.pop(0)
            if name in evaluated:
                continue
            # Check if all deps are evaluated
            all_done = True
            for dep in self._deps_of(name):
                if dep in cells and dep not in evaluated:
                    all_done = False
                    break
            if not all_done:
                continue
            # Evaluate this node
            evaluated[name] = self._eval_no_cycle(name)
            # Check dependents
            for dependent in rdeps.get(name, []):
                if dependent not in affected and dependent not in evaluated:
                    if dependent not in in_queue:
                        in_queue.add(dependent)
                        queue.append(dependent)

        # Any remaining unevaluated nodes (shouldn't happen if no cycles)
        for name in cells:
            if name not in evaluated:
                if name in affected:
                    evaluated[name] = '#CYCLE!'
                else:
                    # Fallback: evaluate directly
                    evaluated[name] = self._eval_no_cycle(name)

        self._cache = evaluated

    def _deps_of(self, name):
        raw = self._cells.get(name)
        if raw is None or not raw.startswith('='):
            return set()
        out = set()
        self._collect_refs(raw, out)
        return out

    def _eval_no_cycle(self, name):
        raw = self._cells.get(name)
        if raw is None:
            return None
        if not raw.startswith('='):
            return self._literal(raw)
        # Evaluate formula, resolving cells from cache where possible
        try:
            parser = _Parser(raw[1:])
            result = parser.parse_expr()
            if parser.pos != len(parser.tokens):
                return '#ERROR!'
        except Exception:
            return '#ERROR!'
        return self._resolve_cached(result)

    def _resolve_cached(self, node):
        if isinstance(node, (int, float)):
            return node
        if isinstance(node, str):
            return node
        if isinstance(node, tuple):
            if node[0] == 'cell':
                ref = node[1]
                if ref in self._cache:
                    return self._cache[ref]
                # Cell not in cache (not set), treat as None
                return None
            if node[0] == 'func':
                _, fn, args = node
                return self._eval_func_cached(fn, args)
            if node[0] == 'range':
                return '#ERROR!'
        return '#ERROR!'

    def _eval_func_cached(self, fn, args):
        if fn not in ('SUM', 'MIN', 'MAX', 'AVG'):
            return '#ERROR!'
        numbers = []
        for arg in args:
            if isinstance(arg, tuple) and arg[0] == 'range':
                _, c1, c2 = arg
                for ref in _iter_range(c1, c2):
                    if ref in self._cache:
                        v = self._cache[ref]
                    else:
                        v = None
                    if isinstance(v, str) and v in _ERRORS:
                        return v
                    if isinstance(v, (int, float)):
                        numbers.append(v)
            else:
                v = self._resolve_cached(arg)
                if isinstance(v, str) and v in _ERRORS:
                    return v
                if isinstance(v, (int, float)):
                    numbers.append(v)
                elif v is None:
                    pass
                else:
                    return '#VALUE!'
        if fn == 'SUM':
            return sum(numbers)
        if fn == 'MIN':
            return min(numbers) if numbers else 0
        if fn == 'MAX':
            return max(numbers) if numbers else 0
        if fn == 'AVG':
            if not numbers:
                return '#DIV/0!'
            return sum(numbers) / len(numbers)
        return '#ERROR!'
```
