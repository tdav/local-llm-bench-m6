# task_b

## reasoning



## content

```python
"""A small spreadsheet engine supporting formulas, ranges, and cycles."""

import math
import re


class _Cell:
    __slots__ = ("raw", "value")

    def __init__(self):
        self.raw = ""
        self.value = None


class Sheet:
    def __init__(self):
        self._cells = {}          # normalized name -> _Cell
        self._formula_cells = set()  # names whose raw starts with '='
        self._deps = {}         # formula cell -> list of referenced cells (normalized)
        self._reverse = {}      # cell -> list of formula cells that reference it

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize(name):
        if not isinstance(name, str) or not name:
            raise ValueError("invalid cell name")
        m = re.fullmatch(r"([A-Za-z]+)([1-9][0-9]*)", name)
        if not m:
            raise ValueError("invalid cell name")
        return m.group(1).upper() + m.group(2)

    def set(self, cell, value):
        key = self._normalize(cell)
        old_raw = self._get_cell(key).raw
        self._update_deps(key, old_raw, value)
        c = self._get_cell(key)
        c.raw = value
        c.value = None

    def get(self, cell):
        key = self._normalize(cell)
        c = self._get_cell(key)
        if key in self._formula_cells:
            return self._eval_formula(key)
        return c.value

    def get_raw(self, cell):
        key = self._normalize(cell)
        return self._get_cell(key).raw

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _get_cell(self, key):
        if key not in self._cells:
            self._cells[key] = _Cell()
        return self._cells[key]

    def _update_deps(self, key, old_raw, new_raw):
        # Remove old references from reverse maps
        if old_raw.startswith("="):
            for ref in self._deps.get(key, []):
                lst = self._reverse.get(ref)
                if lst is not None:
                    try:
                        lst.remove(key)
                    except ValueError:
                        pass
            self._formula_cells.discard(key)
            self._deps.pop(key, None)
        # Add new references
        if new_raw.startswith("="):
            refs = self._extract_refs(new_raw)
            self._deps[key] = refs
            self._formula_cells.add(key)
            for ref in refs:
                self._reverse.setdefault(ref, []).append(key)

    @staticmethod
    def _extract_refs(formula):
        """Return sorted unique list of normalized cell names referenced by a formula."""
        body = formula[1:]
        # Strip function calls to avoid matching digits inside them as cell names.
        # We'll do a simple approach: remove FUNC(...) patterns first.
        cleaned = re.sub(r'\b(SUM|MIN|MAX|AVG)\s*\([^)]*\)', '', body, flags=re.I)
        # Also strip numbers so they don't interfere
        cleaned = re.sub(r'\d+(?:\.\d+)?', '', cleaned)
        # Now find all valid cell references
        refs = set()
        for m in re.finditer(r'([A-Za-z]+)([1-9][0-9]*)', cleaned):
            refs.add(m.group(1).upper() + m.group(2))
        return sorted(refs)

    def _eval_formula(self, key):
        """Evaluate the formula at `key` with cycle detection via iterative DFS."""
        # Build dependency graph for evaluation
        # We need to detect cycles and evaluate dependencies bottom-up.
        # Use an iterative topological sort on the subgraph reachable from key.
        
        # First, collect all cells involved (key and its transitive dependencies)
        # and check for cycles using iterative DFS with explicit stack.
        
        visited = set()       # fully processed
        in_stack = set()      # currently being explored
        result_cache = {}     # cell -> computed value
        
        # Iterative DFS for cycle detection and evaluation
        # State: (cell, state) where state tracks what we're doing
        # We use a worklist approach.
        
        def eval_cell_iterative(start_key):
            """Iteratively evaluate start_key, handling cycles."""
            # We'll use an explicit stack for DFS
            # Each entry: (cell, phase)
            # phase 0: entering (check cycle)
            # phase 1: after children evaluated, compute this cell's value
            
            stack = [(start_key, 0)]
            in_stack_set = set()
            done = set()
            
            while stack:
                cell, phase = stack.pop()
                
                if phase == 0:
                    if cell in done:
                        continue
                    if cell in in_stack_set:
                        # Cycle detected - mark all cells in current cycle path
                        # Actually, we need to handle this differently.
                        # Let's use a different approach: detect cycles first, then evaluate.
                        pass
                    
                    if cell in in_stack_set:
                        # This means we found a back edge -> cycle
                        # All cells in the cycle should be #CYCLE!
                        # But we need to identify which cells are in the cycle.
                        # For simplicity, mark cell as cycle and propagate.
                        # However, the spec says every cell in a cycle AND every cell
                        # that depends on a cycle cell gets #CYCLE!.
                        # Let me restructure: first detect if there's any cycle in the
                        # dependency graph reachable from start_key.
                        # If yes, determine which cells are in cycles or depend on cycles.
                        # Then evaluate non-cycle cells normally.
                        # This is complex. Let me use a simpler approach:
                        # 
                        # Approach: 
                        # 1. Find all cells reachable from start_key.
                        # 2. Detect cycles in this subgraph.
                        # 3. Cells in cycles or depending on cycles -> #CYCLE!
                        # 4. Evaluate remaining cells in topological order.
                        
                        # Since this is getting complex with the iterative approach,
                        # let me restructure the entire evaluation.
                        raise RuntimeError("internal error: unexpected cycle state")
                    
                    in_stack_set.add(cell)
                    stack.append((cell, 1))  # return marker
                    
                    # Push children in reverse order so they're processed first
                    children = self._deps.get(cell, [])
                    for child in reversed(children):
                        if child not in done:
                            stack.append((child, 0))
                            
                else:  # phase == 1
                    in_stack_set.discard(cell)
                    done.add(cell)
                    
                    if cell in result_cache:
                        continue
                    
                    if cell in self._formula_cells:
                        val = self._compute_formula_value(cell, result_cache)
                    else:
                        c = self._get_cell(cell)
                        val = c.value
                    
                    result_cache[cell] = val
            
            return result_cache.get(start_key)
        
        # Better approach: two-pass
        # Pass 1: detect cycles in the subgraph reachable from key
        # Pass 2: evaluate non-cycle cells in topological order
        
        # Collect reachable cells
        reachable = set()
        stack = [key]
        while stack:
            cur = stack.pop()
            if cur in reachable:
                continue
            reachable.add(cur)
            for dep in self._deps.get(cur, []):
                if dep not in reachable:
                    stack.append(dep)
        
        # Detect cycles using iterative Tarjan or simple DFS with coloring
        WHITE, GRAY, BLACK = 0, 1, 2
        color = {c: WHITE for c in reachable}
        cycle_cells = set()
        
        # Iterative DFS for cycle detection
        for start in reachable:
            if color[start] != WHITE:
                continue
            stack = [(start, iter(self._deps.get(start, [])))]
            color[start] = GRAY
            path = [start]
            
            while stack:
                node, it = stack[-1]
                advanced = False
                for dep in it:
                    if dep not in reachable:
                        continue
                    if color[dep] == GRAY:
                        # Found a cycle: all nodes from dep to current node in path
                        idx = path.index(dep)
                        cycle_cells.update(path[idx:])
                        break
                    elif color[dep] == WHITE:
                        color[dep] = GRAY
                        path.append(dep)
                        stack.append((dep, iter(self._deps.get(dep, []))))
                        advanced = True
                        break
                if advanced:
                    continue
                # No more children
                stack.pop()
                path.pop()
                color[node] = BLACK
        
        # Cells that are in cycles or depend on cycle cells
        # A cell depends on a cycle cell if any of its (transitive) deps include a cycle cell.
        # More precisely: a cell X has #CYCLE! if X is in a cycle OR X depends (directly or indirectly) on a cycle cell.
        # Equivalently: X has #CYCLE! if there exists a cycle cell C such that C is reachable from X in the dependency graph.
        
        # Compute: for each cell in reachable, does it reach any cycle cell?
        # Reverse dependency: build reverse edges within reachable
        rev_deps = {c: set() for c in reachable}
        for c in reachable:
            for d in self._deps.get(c, []):
                if d in reachable:
                    rev_deps[d].add(c)
        
        # BFS/DFS from each cycle cell through reverse edges to find all cells that depend on it
        cycle_dependents = set(cycle_cells)
        queue = list(cycle_cells)
        while queue:
            cur = queue.pop()
            for parent in rev_deps.get(cur, []):
                if parent not in cycle_dependents:
                    cycle_dependents.add(parent)
                    queue.append(parent)
        
        # Now evaluate non-cycle-dependent cells in topological order
        # Only consider cells that are NOT in cycle_dependents
        evaluable = {c for c in reachable if c not in cycle_dependents}
        
        # Topological sort on evaluable cells (only considering edges between evaluable cells)
        in_degree = {c: 0 for c in evaluable}
        for c in evaluable:
            for d in self._deps.get(c, []):
                if d in evaluable:
                    in_degree[c] += 1
        
        from collections import deque
        q = deque([c for c in evaluable if in_degree[c] == 0])
        topo_order = []
        while q:
            cur = q.popleft()
            topo_order.append(cur)
            for d in self._deps.get(cur, []):
                if d in evaluable:
                    in_degree[d] -= 1
                    if in_degree[d] == 0:
                        q.append(d)
        
        # Evaluate in topological order
        cache = {}
        for c in topo_order:
            if c in self._formula_cells:
                cache[c] = self._compute_formula_value(c, cache)
            else:
                cache[c] = self._get_cell(c).value
        
        # Assign cycle errors
        for c in cycle_dependents:
            cache[c] = "#CYCLE!"
        
        return cache.get(key)
    
    def _compute_formula_value(self, cell_key, cache):
        """Compute the value of a formula cell given cached values of its dependencies."""
        raw = self._get_cell(cell_key).raw
        if not raw.startswith("="):
            return raw
        try:
            tokens = self._tokenize(raw[1:])
            if tokens is None:
                return "#ERROR!"
            pos = [0]
            val = self._parse_expr(tokens, pos, cache)
            if pos[0] != len(tokens):
                return "#ERROR!"
            return val
        except _ParseError:
            return "#ERROR!"
        except _DivZero:
            return "#DIV/0!"
        except _ValueError_ as e:
            return "#VALUE!"
        except _CycleError:
            return "#CYCLE!"

    def _tokenize(self, s):
        """Tokenize formula body (without leading '='). Returns list of tokens or None on error."""
        tokens = []
        i = 0
        n = len(s)
        while i < n:
            ch = s[i]
            if ch.isspace():
                i += 1
                continue
            if ch in '+-*/(),':
                tokens.append(ch)
                i += 1
                continue
            if ch.isdigit() or ch == '.':
                j = i
                has_dot = False
                while j < n and (s[j].isdigit() or (s[j] == '.' and not has_dot)):
                    if s[j] == '.':
                        has_dot = True
                    j += 1
                token_str = s[i:j]
                # Validate number format
                if token_str == '.' or token_str == '':
                    return None
                parts = token_str.split('.')
                if len(parts) > 2:
                    return None
                if len(parts) == 2 and (parts[0] == '' or parts[1] == ''):
                    # Allow .5? The grammar says digits ["." digits], so both sides need digits.
                    # Actually "digits [. digits]" means at least one digit before optional dot.
                    # So ".5" is invalid, "5." might be valid? Let's say digits must be present.
                    # Grammar: NUMBER := digits ["." digits]
                    # So "5." would have empty digits after dot -> invalid per strict reading.
                    # But Python float("5.") works. Let's be strict: require digits on both sides if dot present.
                    if parts[0] == '' or parts[1] == '':
                        return None
                # Check for leading zeros in integer part? The grammar just says digits.
                # We'll accept it as a number token.
                tokens.append(('NUM', token_str))
                i = j
                continue
            if ch.isalpha():
                j = i
                while j < n and s[j].isalpha():
                    j += 1
                word = s[i:j]
                upper = word.upper()
                if upper in ('SUM', 'MIN', 'MAX', 'AVG'):
                    tokens.append(('FUNC', upper))
                else:
                    # Could be a cell reference
                    # Cell reference: letters followed by digits
                    k = j
                    while k < n and s[k].isdigit():
                        k += 1
                    if k == j:
                        # No digits follow, so this is an unknown identifier -> error
                        return None
                    # Check for leading zeros in row number
                    row_str = s[j:k]
                    if len(row_str) > 1 and row_str[0] == '0':
                        return None
                    # Validate the full cell name
                    cell_name = word + row_str
                    try:
                        norm = self._normalize(cell_name)
                    except ValueError:
                        return None
                    tokens.append(('CELL', norm))
                    i = k
                    continue
            return None
        return tokens

    def _parse_expr(self, tokens, pos, cache):
        """Parse expression: term (("+" | "-") term)*"""
        left = self._parse_term(tokens, pos, cache)
        while pos[0] < len(tokens) and tokens[pos[0]] in ('+', '-'):
            op = tokens[pos[0]]
            pos[0] += 1
            right = self._parse_term(tokens, pos, cache)
            if isinstance(left, str) and left.startswith('#'):
                return left
            if isinstance(right, str) and right.startswith('#'):
                return right
            left = self._apply_binary(op, left, right)
        return left

    def _parse_term(self, tokens, pos, cache):
        """Parse term: unary (("*" | "/") unary)*"""
        left = self._parse_unary(tokens, pos, cache)
        while pos[0] < len(tokens) and tokens[pos[0]] in ('*', '/'):
            op = tokens[pos[0]]
            pos[0] += 1
            right = self._parse_unary(tokens, pos, cache)
            if isinstance(left, str) and left.startswith('#'):
                return left
            if isinstance(right, str) and right.startswith('#'):
                return right
            left = self._apply_binary(op, left, right)
        return left

    def _parse_unary(self, tokens, pos, cache):
        """Parse unary: "-" unary | "+" unary | primary"""
        if pos[0] < len(tokens) and tokens[pos[0]] in ('-', '+'):
            op = tokens[pos[0]]
            pos[0] += 1
            val = self._parse_unary(tokens, pos, cache)
            if isinstance(val, str) and val.startswith('#'):
                return val
            if op == '-':
                if isinstance(val, int):
                    return -val
                elif isinstance(val, float):
                    return -val
                else:
                    raise _ValueError_()
            else:
                return val
        return self._parse_primary(tokens, pos, cache)

    def _parse_primary(self, tokens, pos, cache, allow_range=False):
        """Parse primary: NUMBER | CELL | FUNC(...) | "(" expr ")" | RANGE (if allowed)"""
        if pos[0] >= len(tokens):
            raise _ParseError()
        
        tok = tokens[pos[0]]
        
        if tok[0] == 'NUM':
            pos[0] += 1
            num_str = tok[1]
            if '.' in num_str:
                return float(num_str)
            else:
                return int(num_str)
        
        if tok[0] == 'CELL':
            cell_key = tok[1]
            pos[0] += 1
            # Check if next token is ':' for range (only if allow_range)
            if allow_range and pos[0] < len(tokens) and tokens[pos[0]] == ':':
                pos[0] += 1
                # Expect another CELL
                if pos[0] >= len(tokens) or tokens[pos[0]][0] != 'CELL':
                    raise _ParseError()
                end_key = tokens[pos[0]][1]
                pos[0] += 1
                return ('RANGE', cell_key, end_key)
            # Get cell value
            if cell_key in cache:
                return cache[cell_key]
            # Should not happen in normal flow since we evaluate in topo order
            # But for safety, compute it
            if cell_key in self._formula_cells:
                # This shouldn't happen if we're doing proper topo sort
                # Fall back to recursive-ish evaluation (should be rare)
                val = self._eval_single_non_cycle(cell_key, cache)
                cache[cell_key] = val
                return val
            return self._get_cell(cell_key).value
        
        if tok[0] == 'FUNC':
            func_name = tok[1]
            pos[0] += 1
            if pos[0] >= len(tokens) or tokens[pos[0]] != '(':
                raise _ParseError()
            pos[0] += 1  # consume '('
            
            args = []
            if pos[0] < len(tokens) and tokens[pos[0]] != ')':
                while True:
                    arg = self._parse_arg(tokens, pos, cache)
                    args.append(arg)
                    if pos[0] < len(tokens) and tokens[pos[0]] == ',':
                        pos[0] += 1
                        continue
                    break
            
            if pos[0] >= len(tokens) or tokens[pos[0]] != ')':
                raise _ParseError()
            pos[0] += 1  # consume ')'
            
            return self._apply_function(func_name, args, cache)
        
        if tok == '(':
            pos[0] += 1
            val = self._parse_expr(tokens, pos, cache)
            if pos[0] >= len(tokens) or tokens[pos[0]] != ')':
                raise _ParseError()
            pos[0] += 1
            return val
        
        raise _ParseError()

    def _parse_arg(self, tokens, pos, cache):
        """Parse an argument: RANGE | expr"""
        # Try to parse as range first: CELL ":" CELL
        if pos[0] < len(tokens) and tokens[pos[0]][0] == 'CELL':
            save_pos = pos[0]
            cell1 = tokens[pos[0]][1]
            pos[0] += 1
            if pos[0] < len(tokens) and tokens[pos[0]] == ':':
                pos[0] += 1
                if pos[0] < len(tokens) and tokens[pos[0]][0] == 'CELL':
                    cell2 = tokens[pos[0]][1]
                    pos[0] += 1
                    return ('RANGE', cell1, cell2)
            # Not a range, restore position
            pos[0] = save_pos
        
        # Parse as expression
        return self._parse_expr(tokens, pos, cache)

    def _apply_binary(self, op, left, right):
        if op == '+':
            return left + right
        elif op == '-':
            return left - right
        elif op == '*':
            return left * right
        elif op == '/':
            if right == 0:
                raise _DivZero()
            return left / right
        raise _ParseError()

    def _apply_function(self, func_name, args, cache):
        # Resolve arguments: each is either a number, an error string, or a RANGE tuple
        resolved_args = []
        for arg in args:
            if isinstance(arg, tuple) and arg[0] == 'RANGE':
                _, start, end = arg
                nums, err = self._resolve_range(start, end, cache)
                if err is not None:
                    return err
                resolved_args.extend(nums)
            else:
                if isinstance(arg, str) and arg.startswith('#'):
                    return arg
                resolved_args.append(arg)
        
        if func_name == 'SUM':
            if not resolved_args:
                return 0
            total = 0
            for v in resolved_args:
                if isinstance(v, str) and v.startswith('#'):
                    return v
                total += v
            return total
        elif func_name == 'MIN':
            if not resolved_args:
                return 0
            result = resolved_args[0]
            if isinstance(result, str) and result.startswith('#'):
                return result
            for v in resolved_args[1:]:
                if isinstance(v, str) and v.startswith('#'):
                    return v
                if v < result:
                    result = v
            return result
        elif func_name == 'MAX':
            if not resolved_args:
                return 0
            result = resolved_args[0]
            if isinstance(result, str) and result.startswith('#'):
                return result
            for v in resolved_args[1:]:
                if isinstance(v, str) and v.startswith('#'):
                    return v
                if v > result:
                    result = v
            return result
        elif func_name == 'AVG':
            if not resolved_args:
                return "#DIV/0!"
            total = 0
            count = 0
            for v in resolved_args:
                if isinstance(v, str) and v.startswith('#'):
                    return v
                total += v
                count += 1
            if count == 0:
                return "#DIV/0!"
            return total / count
        else:
            return "#ERROR!"

    def _resolve_range(self, start_key, end_key, cache):
        """Resolve a range to a list of numbers, or return an error."""
        # Parse coordinates
        def parse_coords(key):
            m = re.match(r'([A-Z]+)([0-9]+)$', key)
            col_str = m.group(1)
            row = int(m.group(2))
            col = 0
            for ch in col_str:
                col = col * 26 + (ord(ch) - ord('A') + 1)
            return col, row
        
        col1, row1 = parse_coords(start_key)
        col2, row2 = parse_coords(end_key)
        
        min_col = min(col1, col2)
        max_col = max(col1, col2)
        min_row = min(row1, row2)
        max_row = max(row1, row2)
        
        nums = []
        for r in range(min_row, max_row + 1):
            for c in range(min_col, max_col + 1):
                # Convert column number to letter(s)
                col_letters = ''
                temp_c = c
                while temp_c > 0:
                    temp_c -= 1
                    col_letters = chr(ord('A') + (temp_c % 26)) + col_letters
                    temp_c //= 26
                cell_name = col_letters + str(r)
                norm = self._normalize(cell_name)
                
                if norm in cache:
                    val = cache[norm]
                else:
                    if norm in self._formula_cells:
                        val = self._eval_single_non_cycle(norm, cache)
                        cache[norm] = val
                    else:
                        val = self._get_cell(norm).value
                
                if val is None:
                    continue  # empty cell
                if isinstance(val, str) and val.startswith('#'):
                    return [], val
                if isinstance(val, (int, float)):
                    nums.append(val)
                # text cells are ignored
        
        return nums, None

    def _eval_single_non_cycle(self, cell_key, cache):
        """Evaluate a single formula cell assuming no cycles (for fallback)."""
        raw = self._get_cell(cell_key).raw
        if not raw.startswith("="):
            return raw
        try:
            tokens = self._tokenize(raw[1:])
            if tokens is None:
                return "#ERROR!"
            pos = [0]
            val = self._parse_expr(tokens, pos, cache)
            if pos[0] != len(tokens):
                return "#ERROR!"
            return val
        except _ParseError:
            return "#ERROR!"
        except _DivZero:
            return "#DIV/0!"
        except _ValueError_:
            return "#VALUE!"
        except _CycleError:
            return "#CYCLE!"


class _ParseError(Exception):
    pass


class _DivZero(Exception):
    pass


class _ValueError_(Exception):
    pass


class _CycleError(Exception):
    pass
