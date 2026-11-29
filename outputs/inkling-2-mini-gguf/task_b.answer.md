# task_b

## reasoning

We need to write a robust spreadsheet engine. Key challenges:

1. Parsing formulas with RANGE support.
2. Cycle detection with priority: every cell in a cycle and every cell that depends (directly or indirectly) on a cell in a cycle evaluates to #CYCLE!.
3. 5000-cell dependency chains without recursion limit — so iterative evaluation, or recursion with sys.setrecursionlimit... "without hitting Python's recursion limit" — must implement iteratively. Also get must be fast on repeated gets after one change — memoization with invalidation. But invalidation on set... simplest: cache per evaluation with dirty tracking.

Design:

- Sheet class holds `_raw` dict: cell -> string.
- Parsing: write a tokenizer/parser producing an AST.

Let's parse:

```
formula := "=" expr
expr := term (("+"|"-") term)*
term := unary (("*"|"/") unary)*
unary := "-" unary | "+" unary | primary
primary := NUMBER | CELL | FUNC "(" [arg ("," arg)*] ")" | "(" expr ")"
arg := RANGE | expr
RANGE := CELL ":" CELL
```

Grammar subtleties: RANGE only allowed as function argument. So arg parsing: parse a primary; if it's CELL and next token is ":", parse another cell; that's a range. Otherwise it's an expr. Need to be careful: `SUM(A1:A5)` — arg starts with CELL A1 then ":" then CELL A5. If it's not range, parse expr.

Parsing approach: tokenizer tokens: NUMBER, CELL, FUNC ident, operators + - * / ( ) , : and end. Actually CELL and FUNC both ident-like. A token is letters followed by digits as cell; letters followed by end as func. Or letters... `A1` is cell. `SUM` is func name.

Token types: NUM (digits [. digits]), IDENT (letters), then cell: letters + digits. Simplest: regex tokenization:

- `\s*` skip
- `\d+(\.\d+)?` → number (note NUMBER grammar: digits ["." digits]; what about ".5"? Not allowed. "5."? Not allowed. "1e3"? NUMBER := digits ["." digits] — no exponent! So "1e3" inside a formula... hmm, value parsing for plain strings allows float(s) like "1e3", but formula NUMBER is digits ["." digits]. So "=1e3" → parse error? "1" then "e3"? "e3" is letters+digits = cell E3! That would parse as `1 E3`... trailing garbage → #ERROR!. Fine.)
- `[A-Za-z]+[0-9]+` → cell
- `[A-Za-z]+` → ident (function name)
- operators: `+ - * / ( ) , :` 
- otherwise → error token.

Parser: recursive descent. But recursion depth on nested parens could be an issue — chains of 5000 cells is about reference chains, not expression nesting. Expression nesting recursion is bounded by formula size; a malicious 10000-deep nested paren formula could hit recursion limit. Could raise recursion limit proactively? The requirement says get must work for dependency chains ≥ 5000 without recursion limit. Depth-first dependency resolution must be iterative. Parsing recursion: nested expressions could exceed default limit. We can set recursion limit higher? "without hitting Python's recursion limit" — maybe just handle 5000-deep dependency chains iteratively. For parse recursion, we could also increase recursion limit to e.g. 100000 at module import? That's acceptable but the requirement says no recursion limit hit — for chains. Let's make evaluation iterative, and parse recursion modest. Could also raise recursion limit to a large number to be safe for parse. Setting `sys.setrecursionlimit` is standard library and allowed. But if formula has 100k nested parens, recursion still fails. That's an edge case; acceptable risk. Alternatively write parser iteratively — that's more work but robust. Let's do a reasonably robust approach: recursive descent but increase recursion limit at import to like 1e6? Actually sys.setrecursionlimit(100000) might make C stack overflow for pathological inputs. Hmm. 5000-deep chain requirement is about evaluation: cell A2 depends on A1 etc. If evaluation is done iteratively (e.g., with explicit stack and Kahn's algorithm), recursion isn't used. Parsing recursion happens per formula, formula nesting depth presumably small. I'll increase recursion limit moderately (e.g., 10000) and rely on iteration for dependencies.

Better: implement evaluation via iterative topological processing.

Approach 1: Memoized evaluation with explicit stack and cycle detection.

Each `get` computes lazily. Approach:

- On `set`, invalidate cache entirely (simple: clear memo dict). Recalculation from scratch each get. For a chain of 5000, first get is O(n). Repeated gets after change: we said "fast (well under a second total for repeated gets after one change)" — memoization within a get is fine since cache persists across gets until next set. So cache: `_cache: dict[cell, value]`. On set, clear cache. On get, compute value for cell with cycle detection.

Cycle detection with priority: #CYCLE! for every cell in a cycle and every cell that depends on a cell in a cycle. Implementation: compute for each cell its dependency graph. Doing full graph each get is O(N * cells). Number of cells could be large; chain of 5000 fine.

Simpler robust approach: iterative DFS with state marking.

Let's design `_evaluate(cell)`:

We need values for arbitrary cells. Memo dict per "epoch" (since last set). States: unvisited, in-progress (gray), done (black). Also "cycle" marker: cells involved in cycles.

Algorithm: Kahn-ish or DFS.

DFS approach:
- `_get(cell)`:
  - memo hit → return
  - memo state 'gray' → we're in a cycle; need to propagate #CYCLE!.
  
Classic approach: iterative or recursive DFS collecting values. Let's do recursive DFS but with sys.setrecursionlimit high enough, or iterative.

Alternative: two-phase iterative algorithm:

Phase A: compute dependency graph for all cells in cache? Or lazily.

Let's do lazy per-cell iterative resolution:

```
def _value(self, cell):
    # returns computed value
    if cell in self._done: return self._done[cell]
    # iterative
    ...
```

Need cycle detection. Let me think of a clean algorithm:

```
def _resolve(self, start):
    # returns dict of computed values for reachable cells
    stack = [start]
    ...
```

Simplest correct approach: compute a fully consistent assignment for all referenced cells following these rules:

Rules:
- A cell with no formula (or empty) → None.
- Cell with formula:
  - Parse (cache AST per cell).
  - Evaluate expression with left-to-right error propagation.
  - If evaluation encounters a reference to a cell that is currently being resolved (cycle) → #CYCLE!.
  - Cycles: "every cell in a cycle, and every cell that (directly or indirectly) depends on a cell in a cycle, evaluates to #CYCLE!". Note: a cell that references an error cell (non-cycle error) gets that error. But cycle vs other errors: #CYCLE! takes priority — "every cell in a cycle, and every cell that depends on a cell in a cycle evaluates to #CYCLE!". So even if a cell in a cycle would otherwise produce some error, it gets #CYCLE!.

Simplest robust algorithm given the small scale (≥5000 chain, but could be more): full recompute each get with an explicit worklist over all cells, not per-cell. Number of cells could be large but fine.

Algorithm (iterative, no recursion):

```
def _compute_all(self):
    # returns dict cell -> value for all cells
    # iterative DFS with state colors
```

Hmm, but computing all cells on each get when the graph is large: O(total). Chain of 5000, repeated gets are memoized after first get, so fine.

Let's design `_compute_all`:

- states: dict cell -> 0/1/2 (unvisited/gray/done)
- values: dict cell -> value
- For each cell in raw dict (or cells referenced), do iterative DFS.

Iterative DFS with cycle detection and post-processing:

```
for cell in list(self._raw):  # cells with raw content? including empty? empty -> None, no need
    ...
```

Actually simpler: process all cells in `self._raw` plus any cell referenced in formulas. Let me write a recursive-descent evaluation with an explicit stack that handles memoization via "chain" of frames.

Alternative cleaner approach: topological ordering with in-degree. The dependency graph: edges cell -> dependency (formula references). Directed edges from dependent to dependency. Cycles exist.

Kahn's algorithm on the directed graph where we follow references:
- For each cell, compute its set of referenced cells (dependencies). A cell's value depends only on its referenced cells (direct references and range cells... ranges: a formula referencing a range depends on all cells in range? The range covers a rectangle; cells in the range: dependencies include all cells in rectangle even if empty? An empty cell in the range: its value is None — affects SUM (ignored) etc. For dependency purposes: the cell's value depends on all cells in the range (if a cell in the range changes, sum changes). So dependencies = all cells in rectangle (clamped? ranges can be large... ZZ100 over rectangle — cell names are A-Z letters; rectangle could be enormous (e.g., A1:ZZ100 → ~15776 cells). That's fine but cap? Range of A1:ZZ100 covers 26*... letters up to ZZ, very large: columns AA..ZZ = 26*... Actually columns: A..Z (26), AA..AZ (26), BA..BZ (26)... ZZ100 → 702 columns * 100 rows ≈ 70200 cells. Large but manageable. Negative? Ranges cover rectangles from min corner to max corner in (col,row) space.

For performance and cycle correctness, including all empty cells in ranges as dependencies is needed for correctness (changing a cell in range changes the aggregate). But we can optimize: only cells referenced by formulas and cells in ranges in formulas. Fine.

Cycle detection via Kahn's on graph of all cells including empty range cells (empty cells are intermediate nodes with no formulas). That's straightforward.

Actually simpler and quite efficient: memoized evaluation with "in-progress" detection, but implemented iteratively. Let's do something like:

```
def _value(self, cell):
    # internal memo for this epoch
    while True:
        ...
```

A known technique for memoized recursive eval without recursion:

```
def _value(self, cell):
    # returns value
    path = []   # stack of frames for cycle detection
    cur = cell
    # walk down building path until we reach something computed or no formula
    while True:
        if cur in self._memo:
            break
        path.append(cur)
        # get deps of cur
        if not cur in self._raw or self._raw[cur] empty:
            self._memo[cur] = None
            break
        formula = self._raw[cur]
        deps = self._deps_of(cur)  # parse formula; if parse error, no deps
        if parse error:
            self._memo[cur] = '#ERROR!'
            break
        # find first dependency not memoized... 
```

Hmm, this walks down only to one dependency. Because expression evaluation needs all operands in order... Actually evaluating expressions: operands evaluated left-to-right, first error wins. For cycles: cycle detection needs to know if any dependency chain loops.

Alternative: compute cycle-affected set first (iterative DFS over the whole graph marking gray states), then evaluate in dependency order.

Let me do a global, clean algorithm:

```
def _compute(self):
    self._values = {}
    self._states = {}  # cell -> 'gray'/'done'
    # gather all cells: raw keys + referenced cells
    # build dependency map
```

Building full graph: for each cell with a formula, parse AST (cache parse per cell; only reparse when raw changes — we can cache parse results keyed by formula string). Extract referenced cells: direct CELL nodes + range rectangles (all cells in rectangle).

Then:

```
# iterative topological sort
import collections
deps = {cell: set(dependencies)}
# in-degree of each cell = number of dependencies? No—need dependents for Kahn, or do reverse DFS.
```

Cycle detection simplest with iterative DFS over dependency graph:

```
WHITE, GRAY, BLACK
for each cell:
    if BLACK: continue
    stack = [(cell, iter(deps[cell]))]
    path = []
    while stack:
        top node and dep iterator...
```

Standard iterative DFS:

```
state = {}
for start in all_cells:
    if state.get(start) == BLACK: continue
    stack = [start]
    path = []
    while stack:
        node = stack[-1]
        if state.get(node) == WHITE_SEEN? 
```

Let me use the standard "three color with iterator" approach:

```
state = {}
for start in all cells:
    if state.get(start): 
        continue
    stack = [(start, iter(deps.get(start, ())))]
    state[start] = GRAY
    while stack:
        node, it = stack[-1]
        advanced = False
        for dep in it:   # consume from iterator
            if state.get(dep) == WHITE or not present:
                state[dep] = GRAY
                stack.append((dep, iter(deps.get(dep, ()))))
                advanced = True
                break
            elif state.get(dep) == GRAY:
                # cycle detected; mark all GRAY on path? 
                # We need to mark all cells in the cycle AND cells depending on cycle cells.
            # if BLACK: fine
        if not advanced:
            stack.pop()
            state[node] = BLACK
```

The cycle marking: when we see dep with GRAY state, all GRAY cells on the current path from... Actually the cycle is the set of cells from the first occurrence of dep on the stack to the top. All cells GRAY that are on the current stack path are part of a cycle or depend on one. Standard approach: when a back edge to GRAY is found, mark all GRAY cells currently on the stack as "cycle-affected". But careful: cells on the path above the cycle node — they depend on the cycle, so they should be #CYCLE! as well. And then, the rest of the evaluation must propagate #CYCLE! to anything depending on them.

Simplify: after computing values via evaluation with cycle info, any cell that (transitively) depends on a cycle cell gets #CYCLE!.

Simplest robust method given small scale: do full iterative evaluation per get with full re-eval using repeated passes until stable? Too hacky.

Alternative clean approach: recursive-descent value computation with explicit stack, memoized, handling cycles via "in-progress" marks and propagation:

```
def _compute_all(self):
    values = {}
    def get(cell):  # recursive — replace with iterative
```

Let me just do iterative with a stack and cycle handling. Actually, maybe simplest to implement recursion for dependency resolution but ensure depth ≤ 5000+overhead by raising the recursion limit. The requirement: "It must work for dependency chains of at least 5000 cells ... without hitting Python's recursion limit". Raising recursion limit to, say, 200_000, may "hit Python's recursion limit" in the sense of getting a RecursionError if the limit is exceeded... The chain is 5000. Recursion depth 5000 (one frame per cell) — default recursion limit 1000 would fail. Setting `sys.setrecursionlimit(100000)` makes 5000-deep recursion work. Is that against the spirit? "without hitting Python's recursion limit" — I think intent is: implement iteratively, not via deep recursion. Safer to implement truly iteratively. Also, note that evaluation of an expression is per-cell, shallow.

Let me write a full-graph evaluation:

Plan:
1. Build parse cache: `self._ast` dict cell -> AST or None for parse failure (also cache per formula string? per cell is fine; reparse on set).
2. `_recompute()`: 
   - Collect all cells with raw content (non-empty strings) — call them "content cells". Plus cells referenced in formulas (direct + range cells). Empty cells referenced just resolve to None.
   - Compute dependency set for each content cell: direct referenced cells (from AST) + range rectangles.
   - Also need dependencies of... range cells that are empty have no formula, deps = empty.
   - Detect cycles: iterative DFS. Identify all cells in cycles and all cells that transitively depend on cycle cells.
   - Evaluate cells in topological order (Kahn) where all non-cycle-affected cells have deps evaluated. For cycle-affected cells → #CYCLE!.
   - For evaluation: each non-affected cell's formula evaluated using values of deps (and other referenced cells within expressions).

Implementation details for evaluation:

Expression evaluation needs to look up referenced cells' values. For ranges, iterate over rectangle cells, each looked up. Values of text cells: in range → ignored (text cells ignored); empty → ignored; error → that error returned ("if a cell in the range holds an error, the function returns that error"). 

Note: errors in range cells — should we propagate other errors like #CYCLE!? A cell in the range holds an error... #CYCLE! is an error. "if a cell in the range holds an error, the function returns that error." So range containing #CYCLE! cell → function returns #CYCLE!. But wait — the function cell itself depends on that cell; if the cell is part of a cycle, the function cell would already be #CYCLE! per the cycle rule ("every cell that depends on a cell in a cycle evaluates to #CYCLE!"). So consistent.

But what about a cell with an error in formula referencing a range that contains text — ignored. Fine.

Left-to-right evaluation: "operands and function arguments are evaluated left to right; the first error encountered is the result". So for `+`, evaluate left operand, then right; if left error, return it; if right error, return it. For function args in order: evaluate each argument (range or expr) left to right; first error wins. If an argument's expr value is an error, function returns that error.

Expression evaluation function: `_eval_expr(node, env)` where env provides cell value lookups. Returns value or error string. Let's represent errors as strings like "#ERROR!".

Values: int/float/str/None. Errors are str starting with '#'? Text could be "#FOO"? Text cells are plain strings, could look like "#DIV/0!" but are just text (per note). But once an error string appears in evaluation, it must propagate. Distinguish error values from text: text values are stored as plain values. Hmm — value from a cell that's text "#DIV/0!" — is that an error when referenced in arithmetic? Per spec: "text → error #VALUE!". A text cell's value is treated as text, so arithmetic on it gives #VALUE!. But in range evaluation, "text cells are ignored". Good — treat errors distinctly by prefix? If a text cell contains "#DIV/0!", when referenced in arithmetic it's text → #VALUE!. So errors must be represented distinctly from text. Use a sentinel: return a special object? Or use tuples? Simpler: represent errors as tuples ('ERR', '#DIV/0!') internally. Let's define `_ERR = '#...'`: internally, value is either normal value or `_Error` class? Simpler: represent errors internally as a frozen dataclass or just a string wrapped: e.g., internally the evaluation returns either (value, None) or (None, error)? Hmm.

Cleaner: internal representation: `Res = (value, error)`? Or a small class. Let's define a module-level sentinel: `class _Err: ...` with attribute code. Or use tuple `('ERROR', code)`.

Actually simplest: internal values that are errors are represented as a special class instance `_Error(code)`. `get` converts to `code` string. When such value is stored in cell cache, fine.

Text cells: if a text cell's content happens to look like an error (e.g. "#DIV/0!"), it's just text — so when evaluating a formula that references it in arithmetic, we look up its value: it's a text string "#DIV/0!". Must NOT be confused with actual error. Since actual errors are sentinel objects and text is plain str, this is unambiguous. 

But careful: `get` for a cell with text value "#DIV/0!" must return "#DIV/0!" as a string (it's text). And a cell with formula evaluating to error returns the error string. Both return strings; distinguish in `get` output handling: returned values from `_compute` for errors are error sentinels → get returns sentinel.code. Text cells are plain strings → returned as-is. 

Parsing results: parse errors → formula evaluates to "#ERROR!".

Value parsing (non-formula):
```
s = value.strip()
if s matches optional - followed by digits: int
else: try float(s); if finite: float
else: original string unchanged (unstripped)
```

Note: "optional - followed by digits" — `-` alone? "-" doesn't match "-?[0-9]+" so float("-") fails → text "-" (original unchanged). Something like "-1.5"? matches "-" digits? No, digits only: "-1" would match but "-1.5" doesn't ("-" then "1"? regex `-?[0-9]+$` — "-1.5" doesn't match $), then float("-1.5") = -1.5 → float. Also "+2"? Not matched by int regex (no optional +). float("+2") = 2.0 → 2.0. Hmm: "+2" → float 2.0. That's per spec: optional `-` only for int. Yes.

Also what about "2.5" → float 2.5. What about int-like "007"? "without leading zeros" is for cell names, not values. "007" → int 7? regex `-?[0-9]+` matches "007" → int 7. Fine.

Empty string clears cell.

`get(cell)` — returns computed value: int, float, str, or None. Errors are strings.

`get_raw(cell)` — exactly string last passed to set(), "" if never set. Note: set(cell, "") clears cell and records raw ""? "get_raw ... exactly the string last passed to set(), "" if never set". So if you set("A1", ""), get_raw returns ""? Hmm — " "" if never set". If set with "", last passed was "" → returns "". Either way returns "". So fine: store raw as "" and get_raw returns "".

Cell name parsing:
```
name: one or more letters (A-Z; case-insensitive) then digits ≥ 1, no leading zeros.
```
Validation: normalized case: uppercase letters + digits substring. Regex: `^([A-Z]+)([0-9]+)$`, then row = int(digits), and if str(row) != digits → invalid (leading zeros). Row ≥ 1 — since no leading zeros and digits are all digits, row≥1 automatically (digits "0" → "0" matches regex but row=0 → invalid). So: check letters non-empty (regex `[A-Za-z]+` ensures), digits non-empty, int(digits) >= 1, and digits == str(int(digits)) (no leading zeros). Also letters: must be ≤ some bound? No bound given. `A1B` has letter at end — `[A-Z]+[0-9]+$` after "A1B"? "A1B" → letters part can't include digits: "A" then "1B"? digits must match to end — "1B" doesn't match `[0-9]+$`. Invalid → ValueError. Good. "A01" → digits "01" → str(1) = "1" ≠ "01" → invalid. Good.

Internal representation: normalized cell "A1" (letters upper, digits as-is).

Row numbering: ≥ 1. Columns unlimited (ZZ100 fine). 

Formula AST:

```
number: ('num', value)
cell: ('cell', cellname)
range: ('range', cell_a, cell_b)
binary: ('bin', op, left, right)
unary: ('neg', node)  # unary minus; plus is identity (store as unary '+' or just elide)
call: ('call', fname, [args])
```

Arg node: either a range node or an expr node. Store as ('range', a, b) or expr node in args list. Distinguish: range args are ('range', a, b).

Parsing with cells: CELL token for "A1", FUNC token for plain ident. When parsing a primary and we see an ident that is a letters+digits token → cell. If we see a plain-letters ident followed by "(" → function call. If a plain-letters identifier that's not followed by "(" → error (invalid cell name / trailing). "SUM" as primary alone (not called) → error → #ERROR!.

Range detection in arg: when parsing an arg:
- peek token. If token is CELL and the token after it is ":", parse range: cell ":" cell.
- Else parse expr.

But also: range inside nested expr like `SUM((A1:A2)+1)`? Grammar says RANGE only allowed as function argument. `SUM((A1:A2))` → arg is "expr" → inside expr, primary "(" expr ")" → inside, CELL A1 then ":" ... `expr` after "(" parses term: unary → primary A1, then term continues: after primary A1, expect "*" or "/" — we see ":" → not; term ends; expr continues with "+"/"-" — we see ":" → not; primary (the closed paren context) — wait we're inside primary "(" expr ")" and then we see ":" after the expr → term loop doesn't consume, expr loop doesn't consume, primary returns expr... Actually "(" expr ")": after ")" we'd continue whatever context. The whole thing: `(` expr `)` — after expr parsed, expect ")". After "(A1:A2)" — expr parsing: term loop: primary returns CELL A1, then check "(" — no... Let me re-examine: primary "(" expr ")" parses: consume "(", parse expr; expr: term: unary: primary: CELL A1 (primary leaves ":"). term: sees ":" — not operator, exits. expr: sees ":" — not operator, exits. So expr = A1. Back in primary: expect ")" but see ":" → syntax error → #ERROR!. Good — range inside parenthesized expr is a syntax error. 

Tokenizer:

```
import re
token_re = re.compile(r'''
    \s*(?:(?P<number>\d+(?:\.\d+)?)|(?P<cell>[A-Za-z]+[0-9]+)|(?P<ident>[A-Za-z]+)|(?P<op>[+\-*/(),:]))
''', re.X)
```

Hmm, numbers: `\d+(\.\d+)?`. Also formula "3." ? Not matched — "3" then "." op? "." not in op set → tokenizer error → #ERROR! (syntax). Fine. "2.5." → number 2.5 then "." → error.

Whitespace between tokens allowed. Tokenizer:

```
def tokenize(s):
    tokens = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace(): i += 1; continue
        if c.isdigit():
            m = re.match(r'\d+(\.\d+)?', s[i:])
            tok = ('num', m.group(0))
            i += len(m.group(0)); continue
        if c.isalpha():
            m = re.match(r'[A-Za-z]+[0-9]*', s[i:])  # letters then optional digits
            ...
```

Better: match `[A-Za-z]+` then check: consume letters; then if next char is digit, consume digits → cell token else ident token.

```
m = re.match(r'[A-Za-z]+', s[i:])
letters = m.group(0)
j = i + len(letters)
k = j
while k < n and s[k].isdigit(): k += 1
if k > j:  # cell
    cell_tok = letters + s[j:k]
    # validate cell name? in parser
    tokens.append(('cell', cell_tok))
else:
    tokens.append(('ident', letters))
i = k
```

Wait: letters+digits — "A1B" → letters "A", digits "1", then "B" is letter — not part of token. Then next iteration: alpha "B" then digits none → ident "B". So "A1B" tokenizes as cell A1, ident B → parser: primary CELL A1, then term: sees ident B → not operator → expr returns; then trailing garbage → #ERROR!. Good (invalid cell name → #ERROR!). But wait: validation of cell name ("A0", "A01") — at parse time or eval time? Spec: invalid cell name → #ERROR!. Either works. At eval time we can produce #ERROR! — but validation at parse time is cleaner. Actually the spec lists "invalid cell name" under #ERROR! — could be detected at parse time. Let's parse: when primary sees 'cell' token, validate via `_parse_cell_name`; if invalid → raise ParseError. Good.

Operators: `+ - * / ( ) , :`.

Now the parse function:

```
class _Parser:
    def __init__(self, tokens): self.toks=tokens; self.pos=0
    def peek(self): return self.toks[self.pos] if self.pos < len else ('end', None)
    def next(self): ...
    def parse_formula(self):
        # expect '=' handled by caller
        node = self.parse_expr()
        if self.peek()[0] != 'end': raise ParseError
        return node
    def parse_expr(self):
        node = self.parse_term()
        while self.peek() in (+,-):
            op = self.next()
            rhs = self.parse_term()
            node = ('bin', op, node, rhs)
        return node
    def parse_term(self):
        node = self.parse_unary()
        while self.peek() in (* /):
            op = self.next()
            rhs = self.parse_unary()
            node = ('bin', op, node, rhs)
        return node
    def parse_unary(self):
        if peek == '-': next; return ('neg', self.parse_unary())
        if peek == '+': next; return self.parse_unary()
        return self.parse_primary()
    def parse_primary(self):
        tok = peek()
        if tok == ('num', ...): next; return ('num', float-or-int?)
        if tok == ('cell', name): next; return ('cell', name)
        if tok == ('ident', name):
            next
            if peek == '(':
                next
                args = []
                if peek != ')':
                    args.append(self.parse_arg())
                    while peek == ',':
                        next; args.append(self.parse_arg())
                if peek != ')': raise ParseError
                next  # consume )
                return ('call', name.upper(), args)
            else: raise ParseError  # bare identifier
        if peek == '(':
            next; node = parse_expr(); expect ')'; return node
        raise ParseError
    def parse_arg(self):
        if peek == ('cell', name) and self.toks[self.pos+1] == ('op', ':'):
            a = parse cell name
            expect ':'
            expect ('cell', b) — validate; if not cell → raise
            return ('range', a, b)
        return self.parse_expr()
```

Note: a range arg like `A1 : B2` with spaces: tokens CELL A1, op ':', CELL B2 — works. Validation of range cell names.

Numbers in AST: keep as string? Convert to int or float: if contains "." → float else int. "3" → 3 (int); "2.5" → 2.5.

Evaluation:

```
def _eval_node(node, lookup):
    # lookup(cellname) -> internal value (int/float/str/None/_Error)
    # returns internal value or _Error
    kind = node[0]
    if kind == 'num': return node[1]
    if kind == 'cell':
        v = lookup(node[1])
        return v  # cell values; number→itself, empty→0 (handle at use site), text→#VALUE!
    if kind == 'bin':
        op, l, r = ...
        lv = eval left; if error: return lv
        rv = eval right; if error: return rv
        if op == '+': return _arith(lv, rv, lambda a,b: a+b)
        ...
    if kind == 'neg':
        v = eval; if error return v
        coerse number: number→itself (int→int? "-" of int gives int); empty→0; text→#VALUE!; error→same
        return -v
    if kind == 'call': ...
```

Coercion for arithmetic:

```
def _num(v):  # returns number or _Error
    if isinstance(v, _Error): return v
    if v is None: return 0
    if isinstance(v, int) or isinstance(v, float): return v
    if isinstance(v, str): return _Error('#VALUE!')
```

Then `+ - *` of two ints give int. `/` always float. Apply: `lv, rv = coerce(...), ...; if either error return`; then op.

`neg`: coerce; if error return; return -v. For int, -3 → int. Fine.

Function evaluation:

```
def _call(name, args, lookup):
    if name not in {'SUM','MIN','MAX','AVG'}: return _Error('#ERROR!')
    # evaluate args left to right
    collected = []  # list of cells/values
    for arg in args:
        if arg[0] == 'range':
            # evaluate rectangle
            values = []
            for cell in rectangle_cells(arg):
                v = lookup(cell)
                if isinstance(v, _Error): return v
                if v is None: continue
                if isinstance(v, str): continue  # text ignored (note: errors are _Error, not str)
                values.append(v)
            collected.append(values list? or sentinel)
        else:
            v = eval arg
            if isinstance(v, _Error): return v
            # coerce: number→itself; empty→0; text→#VALUE!
            v = coerce_to_number_or_error(v)
            if error: return v
            coerce; append single-element list
    total = sum of all numbers (flatten)
    SUM: return sum? SUM of nothing is 0 — for ints, 0 int. Use sum(numbers) — int sum → int.
    MIN: min of nothing → 0. min over flattened.
    MAX: max of nothing → 0.
    AVG: if no numbers: #DIV/0!; else mean (always float): sum / count.
```

Wait: MIN/MAX/SUM over ints — should SUM of ints be int? "Arithmetic follows Python semantics on int/float: + - * of two ints give an int" — SUM of nothing is 0 (int). SUM of ints: sum of ints → int in Python. AVG is always float.

Errors in ranges: "if a cell in the range holds an error, the function returns that error" — first error encountered... which error? Range iteration order: iterate rectangle in some order (row-major? col-major?). "operands and function arguments are evaluated left to right" — within a range, which error if multiple? Ambiguous; choose deterministic order (e.g., row-major from top-left corner to bottom-right). If multiple errors, return the first. Note that if an argument is a range containing an error, error wins (the argument's value is the error). Since first-argument order left-to-right, first error encountered overall.

Also: range cells with formulas — their values computed via lookup. Range cell errors → function returns that error. Good.

But wait — should range cells include *empty* cells referenced as dependencies for cycle detection? Yes.

Now evaluation ordering / caching:

Recompute strategy: `get` → `_ensure_computed()`; store `self._values = {}` mapping cell → internal value; `self._computed_raw` maybe. On set: invalidate (`self._values = None`) — full recompute. For repeated gets after one change: first get computes everything (O(total)); subsequent gets hit cache. 

The requirement: "get on any cell in such a chain must be fast (well under a second total for repeated gets after one change)". So after one get, cache makes subsequent gets O(1). Total for repeated gets under a second — first get over 5000-chain is trivial.

Now compute algorithm details:

```
def _recompute(self):
    self._values = {}
    raw = self._raw
    # build graph of content cells (non-empty raw)
    content_cells = [c for c, v in raw.items() if v != '']
    # parse each content cell; get AST
    asts = {}
    for c in content_cells:
        raw_s = raw[c]
        if raw_s.startswith('='):
            ast = self._parse(raw_s)  # returns AST or None on error? better: raises -> catch
            asts[c] = ast  # None => parse error
        else:
            asts[c] = None  # non-formula
    # build dependency maps
    deps = {}
    referenced = set()
    for c in content_cells:
        deps[c] = set()
        if raw[c].startswith('='):
            ast = asts[c]
            if ast is not None:
                self._collect_deps(ast, deps[c])
    # also need deps for range-empt cells? empty cells: no formula
    # collect all referenced cells (including in ranges)
    all_cells = set(raw_keys) | union(deps values) — but deps already includes everything referenced; plus raw keys.
```

Hmm, but parse errors: "invalid cell name" → #ERROR!. A cell whose formula fails parse has no deps (can't extract reliably). We could collect cell references from the AST only if parse succeeded. But cycle detection: a parse-error cell has no dependencies, no cycles. Good. But there's a subtlety: what about cell references in a formula that fails to parse partway — e.g., `=A1+B2` with bad suffix — parse fails, cell → #ERROR!, no deps. Fine.

Collecting deps from AST:

```
def _collect_deps(node, out):
    kind = node[0]
    if kind == 'num': pass
    elif kind == 'cell': out.add(node[1])
    elif kind == 'range': add all cells in rectangle
    elif kind == 'bin': recurse left/right
    elif kind == 'neg': recurse
    elif kind == 'call': for args: recurse
```

Rectangle cells:

```
def _range_cells(a, b):
    # normalize corners: min col, min row, max col, max row
    cols = sorted([col_index(a), col_index(b)]), rows = sorted(...)
    for col in range(c_min, c_max+1):
        for row in range(r_min, r_max+1):
            yield from .. name
```

Order of iteration for value evaluation (first-error) — hmm, for a range rectangle, iterate in row-major or column-major? Doesn't matter much; choose col-major? Choose row-major (row outer, col inner)? Let's do: for row in rows: for col in cols: yield name. Order within a range: top-left to bottom-right row-major. Deterministic.

Cell name ↔ index: convert letters "AA" → 27 (A=1...Z=26, AA=27, AZ=52, BA=53...). Standard spreadsheet indexing: f(s) = sum(26^(len-1-i) * (ord(c)-ord('A')+1)).

```
def _col_to_index(letters):
    n = 0
    for ch in letters: n = n*26 + (ord(ch)-64)
    return n
def _index_to_col(n):
    s = ''
    while n: n, r = divmod(n-1, 26); s = chr(r+65) + s
    return s
```

Then cell name "A1" → letters "A", row 1.

Cycle detection: 

```
# three-color DFS over `deps` graph (only content cells have deps; referenced empty cells have no deps)
state = {}  # cell -> 1 gray, 2 black
cycle_cells = set()  # cells that are in a cycle
# For cycle detection: iterative DFS with explicit stack; detect back edges.
for start in list(deps.keys()):  # content cells
    if state.get(start) == 2: continue
    stack = [start]
    path = []  # stack of nodes in current DFS path
    # mark gray
    while stack:
        node = stack[-1]
        if state.get(node) != 1:
            state[node] = 1
            path.append(node)
        # process node's deps
        ...
```

Hmm, simpler: the standard approach — for each start, walk down keeping a stack; maintain dict from node to index in stack. 

Let me write a clean iterative DFS:

```
state = {}  # cell -> 'gray'/'black'
gray_path = []  # list of cells on current path (stack)
for start in all_nodes:
    if state.get(start): continue
    # new DFS
    cur = start
    path = []   # ordered list
    seen_in_path = set()
    # use stack-based
    stack = [start]
    state[start] = 'gray'
    path = [start]
    seen_in_path = {start}
    while stack:
        node = stack[-1]
        nxt = None
        for d in deps.get(node, ()):
            if state.get(d) == 'gray' and d in seen_in_path_via_stack? 
```

Problem: gray cells from earlier DFS segments... With the standard algorithm, at any point, the current path is `stack` (all cells on path). deps of node:
- if state[d] == 'black': skip (fully processed, no cycle)
- if state[d] == 'gray' and d is in current path (stack): cycle! The cycle = stack[index of d:]. Mark all those cells as cycle_cells. Also, we don't need to continue descending that path immediately — set the node processed... hmm.

Approach when cycle found: all cells in stack from index of d to end are cycle cells. Then... the rest of evaluation: everything else that depends on cycle cells gets #CYCLE!. We need to continue processing but handle the whole graph.

Simpler method: mark cells involved in cycles by finding strongly connected components! Graph is small. Tarjan/iterative SCC (Kosaraju). Then: cells in SCCs of size ≥ 2, or self-loops (a cell depending on itself, including through range?). Also "self-cycle": deps of a cell includes itself → SCC of size 1 with self-edge.

Then: #CYCLE! for all cells in cycles + all cells that transitively depend on any cycle cell. Compute via reverse reachability: start from cycle cells; walk reverse graph (dependents) to find all dependents. Those all get #CYCLE!.

Dependent graph: map dep -> set(dependents). Build from deps.

Empty cells in ranges: they have no deps; a cell in a range could itself reference... wait, range cells can be content cells too — a cell can be both a range member and a content cell. deps computed per content cell. Range membership doesn't create deps for empty cells. Empty cells have no formula, so their value is None (and no cycle involvement).

Wait: can an empty cell be part of a cycle? A cycle is a set of cells that reference each other — implies each has a formula referencing others. An empty cell has no formula, can't reference anything. But an empty cell in a range of a formula... that doesn't make the range member part of a cycle; the formula cell depends on the range cell, but the range cell doesn't depend back. Right.

SCC computation: iterative. Number of cells small enough (thousands). Use iterative Tarjan or Kosaraju or even simple 3-color with back edge detection.

Let's do iterative 3-color DFS to find all cells that are in cycles or depend on cycles — but careful: the "depend on" part via dependents requires reverse graph. Simpler: combine:

1. Build deps (cell -> set of cells).
2. Find all "cycle cells": SCC size ≥ 2 or self-loop. Compute via iterative Tarjan. Alternatively, simpler: find "bad" cells = cells that cannot be evaluated due to cycles, via simplification (Kahn): iteratively remove cells with no dependencies; remaining cells = cells in or depending on cycles. That's elegant!

Kahn: 
```
remaining = set(all content cells?) — actually all cells in graph = raw keys ∪ deps ∪ range cells?
```
Cells in ranges are in graph nodes but they don't have deps; they'd be removed first in Kahn. That's correct: empty cells have no formula, value None, dependency-free; they don't participate in cycles.

Let me define graph nodes = all cells that appear in `deps` (i.e., referenced from formulas) plus all content cells (raw keys). Actually deps values are sets of referenced cells (direct + range). Content cells = raw keys with content... Empty content cells (raw == "") aren't content; exclude.

Kahn iterative:
```
in_degree: cell -> number of deps among remaining content cells? 
```
Hmm, Kahn on DAG: a cell can be evaluated once all its deps are evaluated. Empty range cells are immediately "evaluated" (value None, no deps). So:

- Compute remaining[dep] for each cell: set of cells it depends on that have deps (or just: all referenced cells, each referenced cell's "deps" processed first).

Simplest robust implementation:

```
def _compute(self):
    # parse formulas, build deps
    content = {c: s for c, s in self._raw.items() if s != ''}
    asts = {c: self._parse(s) for c, s in content.items() if s.startswith('=')}
    # non-formula content cells: value = parse_plain
    deps = {}
    all_nodes = set(content)
    for c, s in content.items():
        if s.startswith('='):
            ast = asts[c]
            if ast is None:
                deps[c] = set()
            else:
                d = set()
                self._collect_deps(ast, d)
                deps[c] = d
        else:
            deps[c] = set()
    # referenced cells may include cells not in content (empty/non-formula cells) — they have no deps
    nodes = set(content)
    for d in deps.values():
        nodes.update(d)
    # Kahn
    indegree = {}
    for n in nodes:
        d = deps.get(n, set())
        indegree[n] = len([x for x in d if x in nodes])  # all deps are in nodes by construction? deps are range cells etc., which add to nodes. d ⊆ nodes 

## content


