# task_b

## reasoning



## content

```python
import re
import math

_CELL_RE = re.compile(r'^([A-Za-z]+)(\d+)$')
_NUM_RE = re.compile(r'^-?\d+$')
_NUMBER_RE = re.compile(r'^\d+(\.\d+)?$')


class _Error:
    def __init__(self, msg):
        self.msg = msg


class Sheet:
    def __init__(self):
        self._cells = {}  # normalized name -> raw string

    @staticmethod
    def _norm(name):
        if not isinstance(name, str) or not name:
            raise ValueError("invalid cell name")
        m = _CELL_RE.match(name)
        if not m:
            raise ValueError("invalid cell name: %r" % (name,))
        letters, num = m.group(1), m.group(2)
        if num.startswith('0'):
            raise ValueError("invalid cell name: %r" % (name,))
        if int(num) < 1:
            raise ValueError("invalid cell name: %r" % (name,))
        return letters.upper() + num

    def set(self, cell, value):
        name = self._norm(cell)
        if value == "":
            self._cells.pop(name, None)
        else:
            self._cells[name] = value

    def get_raw(self, cell):
        name = self._norm(cell)
        return self._cells.get(name, "")

    def get(self, cell):
        name = self._norm(cell)
        return self._compute(name)

    # ---- internals ----

    def _compute(self, name):
        # Determine which cells are in cycles (or depend on cycles) using iterative DFS
        # over the reference graph. We build the dependency graph lazily.
        # For each cell, find its direct dependencies (cell references in its formula).
        # Then do iterative cycle detection.

        # Build dependency map for all cells that have formulas
        # We need to know references for each cell. Parse formula to extract references.
        # To avoid re-parsing, we cache references.

        # First, find all cells involved in cycles.
        # Use iterative DFS with coloring: WHITE=0, GRAY=1, BLACK=2
        # A node is in a cycle if we encounter a GRAY node during DFS.

        # We need to find which cells are in cycles or depend on cycle cells.
        # Approach:
        # 1. Build dependency graph (cell -> set of cells it references)
        # 2. Find all nodes that are in cycles (using iterative Tarjan or DFS)
        # 3. Find all nodes that depend on cycle nodes (reverse BFS from cycle nodes)

        # Step 1: Build dependency graph
        dep_graph = {}
        for n, raw in self._cells.items():
            if raw.startswith('='):
                refs = self._extract_refs(raw)
                dep_graph[n] = refs
            else:
                dep_graph[n] = set()

        # Step 2: Find nodes in cycles using iterative DFS
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {}
        for n in self._cells:
            color[n] = WHITE

        in_cycle = set()

        for start in list(self._cells.keys()):
            if color[start] != WHITE:
                continue
            # Iterative DFS
            stack = [(start, iter(dep_graph.get(start, set())))]
            color[start] = GRAY
            while stack:
                node, it = stack[-1]
                found_next = False
                for nxt in it:
                    if nxt not in self._cells:
                        continue
                    if color.get(nxt, WHITE) == GRAY:
                        # Found a cycle: all nodes from nxt to current in stack are in cycle
                        # Find nxt in stack
                        for i in range(len(stack) - 1, -1, -1):
                            if stack[i][0] == nxt:
                                for j in range(i, len(stack)):
                                    in_cycle.add(stack[j][0])
                                break
                        found_next = True
                        break
                    elif color.get(nxt, WHITE) == WHITE:
                        color[nxt] = GRAY
                        stack.append((nxt, iter(dep_graph.get(nxt, set()))))
                        found_next = True
                        break
                if not found_next:
                    color[node] = BLACK
                    stack.pop()

        # Step 3: Find all nodes that depend on cycle nodes (reverse edges)
        # Build reverse dependency graph
        rev_dep = {n: set() for n in self._cells}
        for n, refs in dep_graph.items():
            for r in refs:
                if r in self._cells:
                    rev_dep[r].add(n)

        # BFS from all cycle nodes through reverse edges
        cycle_dependents = set(in_cycle)
        queue = list(in_cycle)
        while queue:
            node = queue.pop()
            for dependent in rev_dep.get(node, set()):
                if dependent not in cycle_dependents:
                    cycle_dependents.add(dependent)
                    queue.append(dependent)

        # Now evaluate the requested cell
        if name in cycle_dependents:
            return "#CYCLE!"

        return self._eval_cell(name, set())

    def _eval_cell(self, name, visiting):
        if name in visiting:
            return "#CYCLE!"
        visiting.add(name)

        raw = self._cells.get(name, "")
        if raw == "" or name not in self._cells:
            visiting.discard(name)
            return None

        if not raw.startswith('='):
            # Literal value
            val = self._parse_literal(raw)
            visiting.discard(name)
            return val

        # Formula
        result = self._eval_formula(raw, visiting)
        visiting.discard(name)
        return result

    def _parse_literal(self, s):
        stripped = s.strip()
        if _NUM_RE.match(stripped):
            return int(stripped)
        try:
            f = float(stripped)
            if math.isfinite(f):
                return f
        except (ValueError, OverflowError):
            pass
        return s

    def _extract_refs(self, formula):
        """Extract all cell references from a formula string."""
        refs = set()
        # Find all cell references: letters followed by digits
        for m in re.finditer(r'([A-Za-z]+)(\d+)', formula):
            letters, num = m.group(1), m.group(2)
            if num.startswith('0'):
                continue
            refs.add(letters.upper() + num)
        return refs

    def _eval_formula(self, formula, visiting):
        # Parse and evaluate formula
        # formula starts with '='
        body = formula[1:]
        try:
            tokens = self._tokenize(body)
        except _ParseError:
            return "#ERROR!"

        try:
            val, pos = self._parse_expr(tokens, 0)
        except _ParseError:
            return "#ERROR!"

        if pos != len(tokens):
            return "#ERROR!"

        return val

    def _tokenize(self, s):
        tokens = []
        i = 0
        n = len(s)
        while i < n:
            c = s[i]
            if c.isspace():
                i += 1
                continue
            if c in '+-*/(),:':
                tokens.append(c)
                i += 1
            elif c.isdigit() or c == '.':
                # Number
                j = i
                while j < n and (s[j].isdigit() or s[j] == '.'):
                    j += 1
                num_str = s[i:j]
                tokens.append(('NUM', num_str))
                i = j
            elif c.isalpha():
                # Could be cell ref or function name
                j = i
                while j < n and (s[j].isalpha() or s[j].isdigit()):
                    j += 1
                word = s[i:j]
                # Check if it's a cell reference
                m = re.match(r'^([A-Za-z]+)(\d+)$', word)
                if m and not m.group(2).startswith('0'):
                    tokens.append(('CELL', m.group(1).upper() + m.group(2)))
                else:
                    # Check if it's a function name
                    upper = word.upper()
                    if upper in ('SUM', 'MIN', 'MAX', 'AVG'):
                        tokens.append(('FUNC', upper))
                    else:
                        # Could be a cell reference with more digits
                        # Actually, let's try to parse as cell ref
                        m2 = re.match(r'^([A-Za-z]+)(\d+)$', word)
                        if m2 and not m2.group(2).startswith('0'):
                            tokens.append(('CELL', m2.group(1).upper() + m2.group(2)))
                        else:
                            raise _ParseError("unknown identifier: %s" % word)
                i = j
            else:
                raise _ParseError("unexpected character: %r" % c)
        return tokens

    def _parse_expr(self, tokens, pos):
        # expr := term (("+" | "-") term)*
        val, pos = self._parse_term(tokens, pos)
        while pos < len(tokens) and tokens[pos] in ('+', '-'):
            op = tokens[pos]
            pos += 1
            right, pos = self._parse_term(tokens, pos)
            val = self._apply_binary(op, val, right)
            if isinstance(val, str) and val.startswith('#'):
                return val, pos
        return val, pos

    def _parse_term(self, tokens, pos):
        # term := unary (("*" | "/") unary)*
        val, pos = self._parse_unary(tokens, pos)
        while pos < len(tokens) and tokens[pos] in ('*', '/'):
            op = tokens[pos]
            pos += 1
            right, pos = self._parse_unary(tokens, pos)
            val = self._apply_binary(op, val, right)
            if isinstance(val, str) and val.startswith('#'):
                return val, pos
        return val, pos

    def _parse_unary(self, tokens, pos):
        # unary := "-" unary | "+" unary | primary
        if pos < len(tokens) and tokens[pos] == '-':
            pos += 1
            val, pos = self._parse_unary(tokens, pos)
            if isinstance(val, str) and val.startswith('#'):
                return val, pos
            if isinstance(val, (int, float)):
                return -val, pos
            return "#VALUE!", pos
        elif pos < len(tokens) and tokens[pos] == '+':
            pos += 1
            return self._parse_unary(tokens, pos)
        else:
            return self._parse_primary(tokens, pos)

    def _parse_primary(self, tokens, pos):
        # primary := NUMBER | CELL | FUNC "(" [arg ("," arg)*] ")" | "(" expr ")"
        if pos >= len(tokens):
            raise _ParseError("unexpected end of input")

        tok = tokens[pos]

        if tok == '(':
            pos += 1
            val, pos = self._parse_expr(tokens, pos)
            if pos >= len(tokens) or tokens[pos] != ')':
                raise _ParseError("expected ')'")
            pos += 1
            return val, pos

        if isinstance(tok, tuple) and tok[0] == 'NUM':
            num_str = tok[1]
            if '.' in num_str:
                return float(num_str), pos + 1
            else:
                return int(num_str), pos + 1

        if isinstance(tok, tuple) and tok[0] == 'CELL':
            cell_name = tok[1]
            return self._eval_cell(cell_name, set()), pos + 1

        if isinstance(tok, tuple) and tok[0] == 'FUNC':
            func_name = tok[1]
            pos += 1
            if pos >= len(tokens) or tokens[pos] != '(':
                raise _ParseError("expected '(' after function name")
            pos += 1
            args = []
            if pos < len(tokens) and tokens[pos] != ')':
                while True:
                    arg, pos = self._parse_arg(tokens, pos)
                    args.append(arg)
                    if pos < len(tokens) and tokens[pos] == ',':
                        pos += 1
                    else:
                        break
            if pos >= len(tokens) or tokens[pos] != ')':
                raise _ParseError("expected ')' after function args")
            pos += 1
            return self._eval_function(func_name, args), pos

        raise _ParseError("unexpected token: %r" % (tok,))

    def _parse_arg(self, tokens, pos):
        # arg := RANGE | expr
        # RANGE := CELL ":" CELL
        # We need to check if this is a range: CELL ":" CELL
        # A range is: a cell reference followed by ':' followed by another cell reference
        # But we need to be careful: the first part could be a cell, then ':', then another cell

        # Check if we have a CELL token
        if pos < len(tokens) and isinstance(tokens[pos], tuple) and tokens[pos][0] == 'CELL':
            first_cell = tokens[pos][1]
            # Check if next token is ':'
            if pos + 1 < len(tokens) and tokens[pos + 1] == ':':
                # Check if the token after ':' is a CELL
                if pos + 2 < len(tokens) and isinstance(tokens[pos + 2], tuple) and tokens[pos + 2][0] == 'CELL':
                    second_cell = tokens[pos + 2][1]
                    return ('RANGE', first_cell, second_cell), pos + 3

        # Otherwise, it's an expression
        return self._parse_expr(tokens, pos)

    def _apply_binary(self, op, left, right):
        # Check for errors
        if isinstance(left, str) and left.startswith('#'):
            return left
        if isinstance(right, str) and right.startswith('#'):
            return right

        # Convert None to 0
        if left is None:
            left = 0
        if right is None:
            right = 0

        # Check for text
        if isinstance(left, str) or isinstance(right, str):
            return "#VALUE!"

        try:
            if op == '+':
                return left + right
            elif op == '-':
                return left - right
            elif op == '*':
                return left * right
            elif op == '/':
                if right == 0:
                    return "#DIV/0!"
                return left / right
        except (TypeError, ZeroDivisionError):
            return "#VALUE!"

        return "#ERROR!"

    def _eval_function(self, func_name, args):
        # Process arguments: each is either ('RANGE', c1, c2) or a value
        numbers = []
        error = None

        for arg in args:
            if isinstance(arg, tuple) and arg[0] == 'RANGE':
                _, c1, c2 = arg
                # Get all cells in range
                cells = self._get_range_cells(c1, c2)
                for cell_name in cells:
                    val = self._eval_cell(cell_name, set())
                    if isinstance(val, str) and val.startswith('#'):
                        error = val
                        break
                    if val is None:
                        continue
                    if isinstance(val, (int, float)):
                        numbers.append(val)
                    # text is ignored in ranges
                if error:
                    return error
            else:
                # Expression argument
                val = arg
                if isinstance(val, str) and val.startswith('#'):
                    error = val
                    break
                if val is None:
                    continue
                if isinstance(val, (int, float)):
                    numbers.append(val)
                else:
                    return "#VALUE!"
        if error:
            return error

        if func_name == 'SUM':
            return sum(numbers)
        elif func_name == 'MIN':
            if not numbers:
                return 0
            return min(numbers)
        elif func_name == 'MAX':
            if not numbers:
                return 0
            return max(numbers)
        elif func_name == 'AVG':
            if not numbers:
                return "#DIV/0!"
            return sum(numbers) / len(numbers)
        else:
            return "#ERROR!"

    def _get_range_cells(self, c1, c2):
        """Get all cell names in the rectangle defined by c1 and c2."""
        col1, row1 = self._parse_cell(c1)
        col2, row2 = self._parse_cell(c2)

        min_col = min(col1, col2)
        max_col = max(col1, col2)
        min_row = min(row1, row2)
        max_row = max(row1, row2)

        cells = []
        for row in range(min_row, max_row + 1):
            for col in range(min_col, max_col + 1):
                cells.append(self._col_to_name(col) + str(row))
        return cells

    @staticmethod
    def _parse_cell(name):
        m = re.match(r'^([A-Za-z]+)(\d+)$', name)
        if not m:
            raise _ParseError("invalid cell name: %r" % (name,))
        letters = m.group(1).upper()
        row = int(m.group(2))
        col = 0
        for c in letters:
            col = col * 26 + (ord(c) - ord('A') + 1)
        return col, row

    @staticmethod
    def _col_to_name(col):
        """Convert 1-based column number to letters."""
        name = ''
        while col > 0:
            col, rem = divmod(col - 1, 26)
            name = chr(ord('A') + rem) + name
        return name


class _ParseError(Exception):
    pass
```
