# task_b

## reasoning

We need to write a single self-contained Python 3 module implementing a small spreadsheet engine.

Let me design carefully.

Key components:
1. Cell name validation: one or more letters A-Z (case-insensitive) followed by row number ≥1 without leading zeros. `A1`, `B12`, `AA3`, `ZZ100`. Invalid: `"1A"`, `"A0"`, `"A01"`, `"A"`, `"A1B"`, `""`.

Regex: `^[A-Za-z]+[0-9]+$` then check row number: `1 <= int(digits)` and digits doesn't have leading zero (i.e., digits != "0" and not startswith("0")). Actually "row number ≥ 1 without leading zeros": so digits must be like "1","2",...,"9","10",... digits[0] != '0' and int >= 1. So: letters part regex `^[A-Za-z]+$`, digits part `^[1-9][0-9]*$`.

2. Formula parser: grammar.
```
formula := "=" expr
expr := term (("+"|"-") term)*
term := unary (("*"|"/") unary)*
unary := "-" unary | "+" unary | primary
primary := NUMBER | CELL | FUNC "(" [arg ("," arg)*] ")" | "(" expr ")"
arg := RANGE | expr
RANGE := CELL ":" CELL
```

Note RANGE only allowed as function argument. So in parser, when parsing args of a function, after parsing... hmm. Grammar: `arg := RANGE | expr`. A RANGE is CELL ":" CELL. So parse cell; if next token is ":", then it must be a range, parse second cell; after second cell, no more in arg.

But ambiguity: primary := CELL — expression can be CELL. RANGE only appears as function argument. Approach: in parse_arg, peek: if current token is a cell, and the token after the cell is ":", parse RANGE. Otherwise parse expr. But what about `SUM(A1:A2)`: tokens CELL(A1) ":" CELL(A2). Parse cell A1, see ":", parse range. Good. What about `SUM(A1 + B2)`: cell A1, next token "+", not ":", parse expr normally. What about `SUM(A1:B2)` where expr is just A1 then ":"? Good. Ambiguity: `SUM(A1:A2 + B3)`? That would parse range A1:A2, then "+ B3" would be trailing garbage in arg... Actually arg := RANGE | expr; after RANGE, expect "," or ")". So `A1:A2 + B3` → after range, "+" → syntax error → #ERROR!. Good.

What about `SUM(A1:A1)`: range of single cell — rectangle from A1 to A1 = {A1}. Fine.

Errors: "range outside a function" → #ERROR!. E.g. `=A1:B2` outside function → parse primary cell A1, then ":" remains → expr ends, then formula has trailing garbage → #ERROR!. Good, trailing garbage → #ERROR!.

Unknown function → #ERROR!.

3. Evaluation with cycle detection. Must handle chains of 5000 cells without recursion limit. Python default recursion limit 1000; setting higher could still hit C stack? "without hitting Python's recursion limit" — should do iterative evaluation, or trampolined. Also get must be fast: cache results with invalidation, but get "always returns the value consistent with current contents" — we can cache computed values and invalidate. Simplest robust approach: recompute everything on each get? With 5000-cell chain, a get on any cell would be O(n) — that's fine, well under a second. But "repeated gets after one change" fast — O(n) each is fine (5000 cells, trivial). But could also be O(n) per get with many cells... chain of 5000 → each get O(n) = 5000 operations, fine.

But cycle detection requires care to avoid infinite loops. Approach: iterative evaluation using memoization per evaluation pass.

Let me design a proper evaluator:

Data: `self._cells`: dict mapping canonical cell name -> raw string.

On `get(cell)`:
- validate cell name (raise ValueError).
- check raw: if "" → None.
- If raw starts with "=": parse formula; evaluate.
- else classify value.

Evaluation with cycle handling:

We need: "every cell in a cycle, and every cell that depends on a cell in a cycle, evaluates to #CYCLE!"

Iterative algorithm:

```python
def evaluate(self, target):
    # returns computed value (int/float/str/error string/None)
```

Errors are strings like "#ERROR!", "#DIV/0!", "#VALUE!", "#CYCLE!". These are strings returned by get. Note text cells can also be strings — get returns text string as-is. An error is also a string. Distinguish in evaluation.

Dependency evaluation: For a formula, we parse into an AST. Then evaluate AST recursively? Recursion depth could be 5000 for a chain if we recurse on dependencies. Instead: iterative evaluation over the dependency graph.

Alternative: memoized evaluation with explicit stack. Let's think.

Standard approach: evaluate cell by cell with a "state" map: 0 = unvisited, 1 = transient (in progress), 2 = done. When evaluating cell:

```python
def compute(self, target):
    state = {}  # cell -> ('done', value) / ('visiting')
    # We need a stack-based algorithm
```

Since cycles need detection, and the chain is long (5000), we need iterative traversal.

One clean way: compute values via DFS with explicit stack, processing cells in dependency order (post-order). We collect the set of cells involved (dependencies of target), then process in order.

Plan:

```python
def _evaluate(self, target):
    # returns value
    # First phase: gather all cells reachable via formula dependencies
```

Dependency extraction: parse formula AST, collect referenced cell names (from CELL primaries and RANGE cells → expand ranges). Ranges could be large (e.g., A1:ZZ100 = huge). Hmm, ZZ100 rectangle is 26*2... Let's compute: columns up to "ZZ" = 702 columns? A=1... ZZ = 26*26+... Let's not worry; but expanding ranges could be big. For the chain test, ranges aren't used. For safety, don't expand ranges unnecessarily; evaluate ranges by iterating cells in rectangle on demand.

But cycle detection: we need to know the dependency graph among reachable cells. For cycle detection, we can be lazy: when evaluating a cell's AST, evaluate sub-expressions; for cells referenced, recursively ensure computed. Errors propagate.

Iterative approach with explicit stack:

```python
def _compute_chain(self, target):
    visited = {}  # cells with final values
    stack = [target]
    order = []  # topological-ish via DFS
```

Let me do a proper iterative DFS:

```python
def _evaluate_target(self, target):
    results = {}  # memo
    state = {}    # 'visiting' / 'done'
    # stack entries: (cell, phase) where phase 0 = enter, 1 = exit? 
```

Hmm, cycle detection with dependencies — cycles are among formulas. Since evaluation of a formula references other cells, dependency graph edges from a cell to referenced cells. Cycles exist when cell A references B and B references A (directly or transitively).

Algorithm (iterative):

```python
memo = {}   # cell -> value
in_progress = set()  # cells currently on stack

def ensure(cell):
    # recursively compute cell's value; iterative
```

Iterative with explicit stack storing frames. Alternatively, could just raise recursion limit by setting `sys.setrecursionlimit(100000)` — but the requirement says "without hitting Python's recursion limit", meaning we shouldn't rely on raising it; it could still overflow C stack causing crash. 5000 deep with C stack might be okay with raised limit? Each frame is a Python frame; recursion limit is Python-level. Raising recursion limit to 100000 makes Python frames deep; each frame a few hundred bytes, might exceed C stack in older Python but modern CPython handles deep recursion until... Actually deep recursion in CPython can crash due to C stack usage (each Python frame consumes C stack). 5000 is usually fine with limit raised to 10000+, but "without hitting Python's recursion limit" suggests implement iteratively. Let's do iterative.

Iterative DFS to compute value of target:

```python
def _value_of(self, cell):  # iterative, with memo shared across call
    # returns computed value
```

Implementation with explicit stack:

```python
def _compute(self, target):
    memo = {}
    order = []  # list of cells in pre-order
    stack = [(target, 0)]  # (cell, stage) stage 0: entering (needs deps computed)
    # Actually simpler: process with recursion simulation
```

Standard iterative post-order DFS with cycle detection:

```python
WHITE = 0; GRAY = 1; BLACK = 2
color = {}  # cell -> color
values = {}

def visit(start):
    stack = [(start, 0)]  # 0 = push enter, 1 = exit
    while stack:
        cell, stage = stack.pop()
        if stage == 1:
            # compute cell value now (deps done)
            ...
        else:
            if color.get(cell) == GRAY:
                # cycle! mark... 
            ...
```

Hmm, cycle handling: "#CYCLE! takes priority: every cell in a cycle, and every cell that depends on a cell in a cycle, evaluates to #CYCLE!."

Approach: find cycles via graph coloring in DFS. A cell in a cycle: when DFS reaches a GRAY cell (gray = on current path), we found a cycle. All cells from that gray cell to current are in a cycle. Then entire connected subgraph depending on that cycle gets #CYCLE!.

Simplest robust approach: 
1. Build dependency graph lazily by parsing formulas.
2. Compute SCCs (Tarjan iteratively) — classic but somewhat involved. Alternatively, simpler: detect cycles via coloring; once we find a gray cell, mark the whole "component" as cyclic.

Alternative simpler approach that's correct: 

Since cells are few (tests likely ≤ 5000-ish), we can do:

```python
def _evaluate(self, target):
    # returns value
    memo = {}
    on_path = set()  # GRAY cells currently on the dependency path
    stack = [(target, None)]
```

Let's think in terms of recursive structure and manually manage.

Actually, let me consider a clean two-pass algorithm:

Pass 1: gather reachable set and detect cycles.
- DFS from target over dependencies (parsed formulas), recording path.
- If we revisit a cell on the current path (gray), we have a cycle. Find the strongly connected component containing that gray cell... Actually simpler: mark everything that is reachable from the gray cell? Hmm.

Definition: every cell in a cycle, and every cell that (directly or indirectly) depends on a cell in a cycle, evaluates to #CYCLE!. So the set of cells that get #CYCLE! is: the cycle cells ∪ their dependents (cells that depend on them), including cells outside the cycle that depend on it. But only within the reachable set from target — cells reachable from target that are cycle members or depend on cycle members... wait, "depends on a cell in a cycle" — cell X depends on cell C (cycle member). Then X evaluates to #CYCLE!. Also cycle member depends... each cycle cell depends on the next; every cycle cell evaluates to #CYCLE!.

So the set of #CYCLE! cells = all reachable cells that either are in a cycle or depend (transitively) on a cycle cell. Dependence within reachable set.

Approach:
1. Compute reachable set from target (parse formulas, collect referenced cells, expand ranges? ranges can make reachable set huge — but let's assume ranges reference cells; cycles can't exist via ranges... actually they can: A1 = "=A2:A2" hmm. Ranges referencing other cells? No, range cells are literal cells, not formulas. But A1 = "=SUM(A2:A2)" and A2 = "=A1" — dependency A1→A2 (through range) and A2→A1, cycle. So yes ranges can create cycles.)

Expanding ranges: rectangle could be big. For robustness, maybe avoid full expansion; but cycles via ranges are rare. However, to be safe with 5000-cell chain (not via ranges), fine. For simplicity, expand ranges into cell lists (computing bounds). ZZ100 = 702 columns × 100 rows = 70,200 cells — that's a lot but still okay-ish. Actually a range like A1:ZZ100 is 702*100=70200 cells. Hmm. Probably tests don't do that. We can optimize with range bounds but recursion... Keep it simple: expand.

But wait — cycle detection doesn't require expanding every cell; but evaluation does need range contents. For a range, we need the cells' current values; each cell's value depends on its formula. Could be expensive but fine.

Implementation plan:

Parsing: Write a tokenizer + recursive descent parser producing AST. Recursion depth of parsing: expressions are simple (no super deep nesting in tests presumably). But could be deep? Grammar nesting could be like "((((...))))" — pathological. Accept recursion in parser; tests unlikely to have deep expressions. Fine.

AST: Represent as tuples/dataclasses:
- ('num', value)
- ('cell', cellname)
- ('range', cell1, cell2)  (only as arg)
- ('call', funcname, [args]) where args are ('range',...) or ('expr',...)
- ('binop', op, left, right)
- ('unop', op, operand)

Evaluation iterative at the cell level. Let me structure:

```python
class _Sheet(Sheet):
    def __init__(self):
        self._raw = {}  # canonical cell -> raw string
```

get(cell): validate name; return self._value_of(canonical).

def _value_of(self, cell):
    raw = self._raw.get(cell, "")
    if raw == "": return None
    if raw.startswith("="): return self._eval_formula(cell)
    return self._classify(raw)

_classify:
```python
s = value.strip()
if re.fullmatch(r'-?[0-9]+', s): return int(s)
try: f = float(s); if math.isfinite(f): return f
except ValueError: return value  # original string unchanged
return f
```

Wait: "Else if float(s) succeeds and the result is finite, the value is that float". So if float(s) succeeds but not finite (e.g., "inf", "1e999"), then falls to text? Let's parse: "Otherwise, let s = value.strip(). If s matches an optional - followed by digits, the value is int. Else if float(s) succeeds and the result is finite, the value is that float. Otherwise the value is the original string unchanged (text)."

"1e999" → float succeeds → inf → not finite → text "1e999". "inf" → float("inf") = inf → not finite → text. Note `float("Infinity")` also works. Hmm but also "NaN" → float succeeds (nan) but not finite → text. Good.

Also note: int check uses `-?[0-9]+` — so "-0"? matches optional - followed by digits → int("-0") = 0. Fine.

Note: text is returned as the original string unchanged — not stripped. And "" handled before (cleared).

Formula evaluation with iteration:

```python
def _eval_formula(self, target):
    # memo dict, color dict
    memo = {}
    stack = [target]
    # Use iterative DFS to compute all reachable cells and values
    ...
```

Let me design iterative DFS properly with cycle detection:

```python
def _eval_formula(self, target):
    values = {}       # cell -> computed value
    color = {}        # cell -> 0 white, 1 gray, 2 black
    # collect reachable cells in post-order (dependencies first)
    # explicit stack: each frame (cell, iterator over deps)
    deps_cache = {}
    def deps(cell):
        if cell in deps_cache: return deps_cache[cell]
        raw = self._raw.get(cell, "")
        if raw == "" or not raw.startswith("="):
            d = ()
        else:
            try:
                tree = self._parse(raw)
                d = tuple(self._collect_deps(tree))
            except FormulaError:
                d = ()  # parse error; evaluated later → #ERROR!
        deps_cache[cell] = d
        return d
    # Hmm but parse errors also need to propagate as #ERROR! in _eval cell.
```

Wait, but parse of target formula may fail → whole formula fails → #ERROR!. But cell values that are text parse... Text cells don't need parsing. But dependents like A2="=A1+1" referencing text cell A1: A1 is text → A2 evaluates to #VALUE!. We need to evaluate A1's value (text), then arithmetic errors.

Cycle detection: Need GRAY set to detect cycles. Let's do the classic iterative DFS:

```python
def _eval_formula(self, target):
    memo = {}
    on_stack = []          # path currently being computed (list for stack ops)
    on_stack_set = set()   # for cycle test
    
    # To compute value of cell with memo + cycle handling, use an explicit work stack
    # Frames: dict? Use tuple stack of (cell, state)
    
    # Simpler: recursive-like explicit loop
    stack = [target]
    # If we just need the target's value, we can compute recursively-ish:
```

Let me think of a cleaner approach: compute "topological order" via iterative Kahn's algorithm (or DFS post-order) over reachable formulas, then evaluate in that order. Cycles: Kahn's algorithm leaves some nodes unprocessed (in cycles) → mark them (and any remaining nodes whose deps include a cycle node) as #CYCLE!.

That is clean and iterative:

1. First, gather reachable cells from target: parse formulas to extract dependency cells. This requires parsing each formula (for AST). Cache AST per cell to avoid re-parsing (keyed on raw string).

2. Build dependency edges cell->deps (deps = referenced cells, may include non-formula cells; those have no deps). Remove cells that produce... hmm.

3. Kahn's algorithm: in-degree = number of deps (count distinct deps?). We need each cell's value after all deps computed. Order: topological (dependencies first).

Let me define:
- `deps(cell)`: set of cells referenced in cell's formula (via CELL primary or RANGE expansion). For non-formula cells: empty set.
- Actually for evaluation we also need to evaluate formula AST; evaluation of a formula reads dep cell values.

Topological processing:

```python
# reachable set
seen = set()
stack = [target]
while stack:
    c = stack.pop()
    if c in seen: continue
    seen.add(c)
    for d in self._deps(c):
        if d not in seen:
            stack.append(d)
# wait this misses seen check before push... fine
```

Hmm, need seen set before push to avoid duplicates; slight duplication is fine.

Then Kahn:

```python
in_degree = {}  # cell -> number of unmet deps among seen set
```

For each cell c in seen, deps = self._deps(c) (computed, deduped, and only those in seen — deps could be cells... all deps get added to reachable set, so all deps are in seen). in_degree[c] = number of deps not yet processed? Kahn: process cell when all deps processed. Initialize remaining[c] = len(deps(c)) where deps counted as distinct cells in seen (all deps are in seen). Also we want edges to know reverse deps (cells depending on c) to propagate... In Kahn's algorithm:

```python
remaining = {c: len(deps[c]) for c in seen}
from collections import deque
queue = deque([c for c in seen if remaining[c] == 0])
order = []
while queue:
    c = queue.popleft()
    order.append(c)
    for rc in reverse_edges[c]:  # cells that depend on c
        remaining[rc] -= 1
        if remaining[rc] == 0: queue.append(rc)
# cells in seen not in order (remaining > 0) are part of cycle or depend on cycle
```

Wait — remaining > 0 means some dep never processed. Dep never processed means dep is part of cycle or depends on cycle... Let me think: nodes remaining unprocessed at the end: they have unresolved deps in the unprocessed set. So unprocessed set is a union of cycle cells and cells depending on cycle cells? Let's verify: A unprocessed means in cycle OR has a dep unprocessed (transitively). Cells depending on cycle cells: cycle cells unprocessed (remaining>0). Cell R depending on cycle cell C: R's remaining = deps including C; C never processed, so R never reaches 0 → R unprocessed. Yes. Any cell whose unprocessed deps... remaining counts unprocessed deps (those not processed). Actually remaining decrements only when dep processed; so remaining[c] = number of deps never processed. If no deps unprocessed then 0 → processed. So unprocessed ⇔ ∃ unprocessed dep (transitively...) Actually unprocessed ⇔ remaining[c] > 0 ⇔ ∃ dep unprocessed. Hmm but remaining[c] counts number of unprocessed deps at end; if any dep unprocessed, remaining > 0. So unprocessed cells = cells with a dep (transitively) unprocessed. Cell with unprocessed dep C: C unprocessed. C could be cycle cell or depends on unprocessed cells. So unprocessed = {c : ∃ dependency chain c -> ... -> cycle cell}. Wait need base: cycle cells themselves have deps all in cycle (unprocessed) → remaining > 0 → unprocessed. Good. Non-cycle node: unprocessed iff ∃ dep unprocessed. So unprocessed = ancestors of cycle cells (including cycle cells). 

Then evaluation: process `order` cells (dependencies first) in order, evaluating each cell's value. For unprocessed cells, value = #CYCLE!.

Evaluation of a single cell:
- raw == "": None
- not formula: classify text.
- formula: parse; on parse error → #ERROR!. On success, evaluate AST using memoized values of deps.

Evaluation of AST (recursive descent — depth bounded by expression nesting, typically small; but we can guard with... recursion in expr evaluation could be deep if expression deeply nested; accept it):

Errors: function values return error strings; propagation: "operands and function arguments are evaluated left to right; the first error encountered is the result."

For binop: evaluate left; if it's an error → return it. Then evaluate right; if it's an error → return it. Then proceed.

Error detection: a string starting with "#" that matches known error patterns? Errors are only exactly "#ERROR!", "#DIV/0!", "#VALUE!", "#CYCLE!". Text cells could be "#VALUE!" as text — but that's the "note: a text cell whose content happens to look like an error is just text". Hmm! So in arithmetic, referencing a text cell "#VALUE!" — the note says it's just text, so arithmetic on it gives #VALUE!. Good — text in arithmetic gives #VALUE! regardless of its content.

But for propagation: "A cell whose formula refers to an error cell gets that error." So when a cell holds an error (formula-produced error), referencing it in arithmetic returns that error, not #VALUE!. So we need to distinguish error strings from text cells during evaluation. Distinguish via a wrapper? Since text cells could contain "#VALUE!", we must not classify by string. Use a sentinel type: represent error values internally as a special object, e.g. `("error", "#VALUE!")` or a small helper class `_Error(str)`. Since get returns plain strings, we convert at the end.

Let's define internal representation:
- values: None (empty), int, float, str (text), or _Error instance.
- _Error(error_code) with .code string.
- get returns: None, int, float, or text string, or error code string.

In AST evaluation:
- cell value: if _Error → propagating. Use in arithmetic: if _Error → return that error. If text (str) → #VALUE!. If None → 0. int/float → itself.

Binop `/`: operands (after conversion) numeric. If left or right are _Error → return error. If either is text → #VALUE!. If either is None → 0. Note: "Value of a referenced cell inside arithmetic: number → itself; empty (None) → 0; text → error #VALUE!; error → that error." This is about referenced cells inside arithmetic. What about other contexts, e.g. function args that are expressions? Function args: "An expression argument is evaluated normally (so a direct reference to a text cell gives #VALUE!)." So general expression evaluation: numeric contexts. For a full formula that's just a cell reference or number, the result is whatever the cell holds: text cell referenced by formula → formula evaluates to text? Hmm: `get("A1")` where A1 = "=B1"? B1 = "hello". Formula returns "hello"? That seems natural: formula result is the evaluated expression; a cell reference evaluates to that cell's value; text → text. Then arithmetic on it gives #VALUE!.

So expression evaluation returns None (empty) for? Formula referencing an empty cell: value = 0? Per "empty (None) → 0" — that's for "referenced cell inside arithmetic". Hmm. If formula is `=A1` where A1 is empty: value is... The cell references empty cell; under "inside arithmetic" it'd be 0. Without arithmetic, probably 0? Or None? Ambiguous. Hmm.

Let's think: "Value of a referenced cell inside arithmetic: number → itself; empty → 0; text → error #VALUE!; error → that error." So inside arithmetic, empty → 0. What about `=A1` alone? Probably 0 as well? Or None? Hmm.

Also function args: "An expression argument is evaluated normally". A range with empty cells ignores empties. Expression argument that is an empty cell — evaluates normally → ??? 

Safest interpretation: in expression evaluation, a cell reference yields the raw value: number, float, text, None, or error. Then arithmetic coercion converts None→0 and text→#VALUE!. Functions: expression argument evaluated normally — for SUM(expr), what does SUM do with an empty/text expression arg? "SUM of nothing is 0. MIN/MAX of nothing is 0. AVG is mean and returns #DIV/0! when there are no numbers." A bare expression argument that evaluates to text → #VALUE! presumably. A bare expression arg evaluating to None → no numbers → SUM = 0? Hmm.

Let me define:

Expression evaluation:
```python
def eval_expr(node):
    if num: return number
    if cell: return cell_value(node.cell)  (the raw computed value: number/text/None/error)
    if range: return special _Range marker? 
```

Ranges can only appear as function args. So `eval_expr` on range → can't happen (parser prevents). For arg parsing, parse RANGE as a separate node type.

In function evaluation:
- For each arg:
  - If range: iterate cells in rectangle; collect values; skip empty (None) and text cells; use numbers; if cell holds error → return that error. (Cells in range: their values could be errors — check.) Order: "operands and function arguments are evaluated left to right; the first error encountered is the result." For a range, when do we check errors? Presumably when computing the range argument: iterate left-to-right/top-to-bottom, and if any cell is error → return first error. "if a cell in the range holds an error, the function returns that error." Yes.
  - If expr: evaluate normally. Then interpret as number: if error → return it; if text → #VALUE!; if None (empty cell referenced as expression arg) → no number contributed? For SUM of an expression empty arg... "SUM of nothing is 0" — a range contributes nothing; a bare expression arg... hmm.

Let me decide: bare expression arg for SUM: evaluate; if error → return error; if number → use it; if text → #VALUE!; if None → treat as nothing (0 contribution)? For MIN/MAX of nothing → 0. AVG with no numbers → #DIV/0!.

Hmm, actually maybe treat a bare expression arg like a single-element thing: SUM(SUM(expr))? Let's think again about the grammar: `arg := RANGE | expr`. So in `SUM(A1)`, A1 is a cell reference expr, not a range. Should SUM(A1) return the value of A1? For numbers: SUM of [number] = number. For empty A1: SUM of [empty]? Is empty a "number"? In ranges, empty cells are ignored. For a bare expression arg, "SUM of nothing is 0" — treating the empty expression as nothing seems consistent. For AVG with no numbers → #DIV/0!. Text arg → #VALUE!. Also "a direct reference to a text cell gives #VALUE!".

For MIN/MAX: empty arg → nothing → 0 (like "of nothing is 0"). Hmm, or should it be #DIV/0!? No, MIN of nothing = 0 per spec.

Also should a bare expression argument that's a text cell give #VALUE!? "An expression argument is evaluated normally (so a direct reference to a text cell gives #VALUE!)". Yes.

What about a formula returning bare cell reference value as get? `=A1` where A1 = 5 → 5. Text cell → "hello". Empty cell → None? or 0? I'll say None propagates (formula evaluates to the referenced value; empty → empty). Actually hmm — "empty (None) → 0" is specified only "inside arithmetic". A formula `=A1` is not "inside arithmetic". So the result is None → get returns None. That seems consistent.

What about a formula `=A1+1` where A1 empty → 0+1 = 1. Good.

Now, evaluation order: "operands and function arguments are evaluated left to right; the first error encountered is the result."

For function args with multiple args: evaluate arg 1; if error → return error; arg 2; if error → return error; then compute.

Binary op: left first; if error → return. right; if error → return. Then operate.

Unary minus: operand; if error → return.

Cell reference in expression: returns value; error cell → error (returned as value). Text → text (propagates to arithmetic as #VALUE!).

Now cycle detection correctness: A cell in cycle gets #CYCLE!. Propagation: "A cell whose formula refers to an error cell gets that error." So if B depends on cycle cell, B → #CYCLE! (since the error value is #CYCLE!). With our Kahn approach, cells depending on cycle get unprocessed → we set #CYCLE! directly. That also matches "every cell that depends on a cell in a cycle evaluates to #CYCLE!". Good. (Setting unprocessed cells to #CYCLE! directly handles transitive dependents.)

But wait — subtle: a cell depends on a cycle cell AND has parse error. Which error? "#CYCLE! takes priority: every cell in a cycle, and every cell that (directly or indirectly) depends on a cell in a cycle, evaluates to #CYCLE!." So #CYCLE! takes priority over #ERROR!. With Kahn approach, cells depending on cycle are unprocessed → #CYCLE! regardless of parse error. Good.

Another subtlety: cycle cell itself may have a parse error. It's a cycle cell → #CYCLE!. Kahn: still unprocessed → #CYCLE!. Good.

What does "depends on" mean for a range? If formula references range A1:A2, it depends on all cells in range. Yes.

Now, parsing details.

Tokenizer: tokens: NUMBER, CELL, FUNC? (or treat FUNC as NAME), operators + - * / ( ) , : and whitespace. Let's tokenize:

- skip whitespace
- digits or '.'? NUMBER := digits ["." digits]. So "digits" then optional "." digits. Note "3." not allowed (requires digits after "."). So token: /[0-9]+(\.[0-9]+)?/ → number. Also integer part can't be ".5" (no leading dot). 
- letters: [A-Za-z]+ followed by... For CELL vs function: token letters; if next char (after letters) is a digit → cell; else → NAME (function). Parse: read letters; if digits follow or... Actually tokenizer: read [A-Za-z]+; if next char is 0-9, then read digits → CELL (with optional? no, cell = letters+digits, number ≥ 1). Else NAME.
  Hmm: letters+digits — could it be a function name with digits? No, FUNC := SUM|MIN|MAX|AVG (all letters). 
- operators: + - * / ( ) , :

Parser (recursive descent):

```python
class Parser:
    def __init__(self, s): tokens = tokenize(s); self.i = 0
    parse_formula(): expects "=" then expr then EOF.
```

Wait, formula includes "=" prefix: `=` then expr. Parse: expect literal "=" at start. Then parse expr; then expect EOF.

Actually the token stream: we can pre-strip the "=" since formula starts with "=" — but validate: formula must start with "=" (it's guaranteed by set() classification; raw starts with "="). In parse, index 0 token... Let me tokenize the formula string after the "=". But need to handle "=" weirdness: raw starting with "=" is a formula. If raw is just "=", then after "=", parser must fail (empty expr) → #ERROR!. Fine.

Grammar checks:
- expr := term (("+"|"-") term)*
- term := unary (("*"|"/") unary)*
- unary := "-" unary | "+" unary | primary
- primary := NUMBER | CELL | FUNC "(" [arg ("," arg)*] ")" | "(" expr ")"
- arg := RANGE | expr
- RANGE := CELL ":" CELL

Note: CELL names validated in parser: a CELL token must represent valid cell name (row ≥ 1, no leading zeros, one or more letters). If cell invalid (e.g., "A0", "A01", "A1B") → #ERROR! (invalid cell name). Note tokenizer: "A1B" — letters "A", digits "1", then "B"... hmm tokenizer reads letters "A" then digits "1" → CELL token "A1"? Then next token NAME "B" → trailing... In parse, after primary CELL A1, expr ends, formula expects EOF, finds NAME B → #ERROR!. Good "trailing garbage" and also invalid cell name — either way #ERROR!. But hmm, "A01" — tokenizer: letter A, digits "01" → CELL token "A01"? I should validate. In parser, when parsing CELL token, validate with regex: letters part + row. "A01" → row "01" → invalid → raise. Also use the token's raw string for validation. Alternatively tokenizer itself can produce invalid tokens and parser validates. Let's validate in parser primary CELL branch and range branch.

Also "A1B": tokenizer reads letters "A", digits "1" → "A1" cell-ish token then NAME "B". The cell token validation would succeed ("A1") then trailing "B" → #ERROR!. Good.

Wait, also consider "A0" → cell token "A0", row 0 → invalid → raise #ERROR!. Good. "A1B" as analyzed → #ERROR!. Good.

Function call: token NAME; match case-insensitively against SUM/MIN/MAX/AVG → else #ERROR! ("unknown function"). Then expect "(" then args. Args parsing with RANGE possibility:

```python
parse_arg():
    # peek: token is CELL and token after is ":" → range
    if peek() is CELL and peek(1) is ":":
        consume CELL; consume ":"; consume CELL; validate both; return ('range', c1, c2)
    return ('expr', parse_expr())
```

Hmm wait — what about `SUM(A1:A1)` where expr would parse A1... the cell+colon check handles it. What about a function arg like `A1:B2:C3`? After range A1:B2, expect "," or ")" → ":" → #ERROR!. Good. What about `SUM(A1:)`? After ":", expect CELL but find ")" → #ERROR!. Good. "A1:B2" in plain expression context → primary CELL A1 parsed, then expr ends, then trailing ":" → #ERROR!. 

What about unary minus on range: `-A1:A2`? Not allowed (only fn args). Parser: unary → primary CELL A1, back in term, next token ":" — not * or / → return; expr returns, formula sees ":" → trailing garbage → #ERROR!. Good.

Argument comma: SUM(A1, B2). parse args loop: parse arg; if token "," consume; continue; if token ")" break; else #ERROR!.

Empty args: `SUM()` → expect... `if token == ")"` → return [] — parse "[arg ("," arg)*]" means zero or more args. So SUM() → args=[] → SUM of nothing = 0. Good. `SUM(,)` → #ERROR!.

NUMBER token: value digits → parse int if no "." else float. Grammar NUMBER := digits ["." digits]. "." not allowed. Value 2.5 → float. int or float? `3` → int 3. `2.5` → float 2.5. `3.0` → float 3.0. Python semantics: int*int=int etc. Number 3 parsed as int, 2.5 → float.

Also leading zeros in numbers? "003" → digits → int 3? Grammar says NUMBER := digits — doesn't forbid leading zeros in numbers. Only row numbers forbid leading zeros. I'll allow "007" → 7.

Now evaluate AST.

```python
def parse(self, raw):  # raw includes leading "="
    s = raw[1:]  # strip "="
    parser = Parser(s)
    tree = parser.parse_expr()
    if parser.has_more(): raise FormulaError  # trailing garbage
    return tree
```

Wait, trailing garbage check is in parse_formula. Let me just do:

```python
def parse(s):  # s is formula without '='
    parser...
    tree = parse_expr()
    if not eof: raise
    return tree
```

Formula errors: any failure → #ERROR!.

Token: namedtuple? Use small class or tuple. I'll use simple tuples: ('num', val), ('cell', text), ('func', name), ('op', '+'), etc. Let me make a Tokenizer producing list of tokens: (kind, value).

Token kinds: 'num', 'cell', 'name', 'op'. Ops: '+', '-', '*', '/', '(', ')', ',', ':'.

Tokenizer:

```python
def tokenize(s):
    tokens = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace(): i += 1; continue
        if c.isdigit():
            j = i
            while j < n and s[j].isdigit(): j += 1
            if j < n and s[j] == '.':
                k = j + 1
                if k < n and s[k].isdigit():
                    while k < n and s[k].isdigit(): k += 1
                    tokens.append(('num', float(s[i:k]) if ...))
                    hmm need int vs float distinction
```

Distinguish int vs float: if '.' in token → float else int. Note 2.5 → float. Also "3.5.6"? tokens "3.5" then ".6" → "." is invalid → tokenizer error (unexpected char) → #ERROR!. Good.

```python
        elif c.isalpha():
            j = i
            while j < n and s[j].isalpha(): j += 1
            letters = s[i:j]
            # check if digits follow
            k = j
            while k < n and s[k].isdigit(): k += 1
            digits = s[j:k]
            if digits:
                tokens.append(('cell', letters + digits))
            else:
                tokens.append(('name', letters))
            i = k
            continue
        elif c in "+-*/(),:":
            tokens.append(('op', c)); i += 1; continue
        else:
            raise FormulaError
```

Wait — cell regex: "one or more letters A–Z followed by a row number ≥ 1". Digits follow letters; if digits follow, it's a cell token. Chars like "_" → error → #ERROR!. Good.

Note: `isalpha()` — should I restrict to ASCII letters? Cell names are A-Z; case-insensitive. Use `c.isalpha()` — could include unicode letters; but spec says A–Z case-insensitive. Better strict: `c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'`. And digits: c.isdigit() — could include unicode digits! Use '0'<=c<='9'.

Now validation of cell names:

```python
_CELL_RE = re.compile(r'^([A-Za-z]+)([0-9]+)$')
def valid_cell(name):
    m = _CELL_RE.match(name)
    if not m: return False
    digits = m.group(2)
    if digits[0] == '0': return False   # leading zeros or "0"
    # row >= 1
    return True
```

Wait digits "0" → digits[0]=='0' → False. Good. digits "01" → False. digits "1" → valid. And row number ≥ 1 automatically since no leading zeros and at least one non-zero digit first. Good. Also letters must be A-Z case-insensitive — the token letters are restricted to isalpha; but unicode letters could slip through tokenizer if isalpha used. Strict check in validation: letters must match [A-Za-z]+ — the regex `[A-Za-z]+` handles that. Since token letters come from `isalpha()` range... let me restrict token letters to ASCII to be safe. I'll use explicit ASCII check.

Canonicalize: uppercase letters, digits unchanged (rows keep digits — "01" invalid so no leading-zero rows to normalize).

Now evaluation of formula tree.

```python
class _Error:
    def __init__(self, code): self.code = code
    def __repr__(...) 
```

Actually, since values can be None/int/float/str/_Error, helpers:

```python
def is_err(v): return isinstance(v, _Error)
def err(code): return _Error(code)
def as_number_for_arith(v):  # returns (number or error or text)
```

Let's carefully define evaluation:

```python
def _eval_node(self, node, memo):
    kind = node[0]
    if kind == 'num': return node[1]
    if kind == 'cell': return memo[node[1]]  # raw computed value (may be error/text/None/number)
    if kind == 'binop':
        left = self._eval_node(node[1], memo)
        if is_err(left): return left
        right = self._eval_node(node[2], memo)
        if is_err(right): return right
        return self._arith(node[3], left, right)
    if kind == 'unop':
        v = self._eval_node(node[1], memo)
        if is_err(v): return v
        v = coerce_to_number(v)  # None→0, text→error
        if is_err(v): return v
        return -v if node[2]=='-' else v  # '+'
    if kind == 'call':
        return self._call(node[1], node[2], memo)
    if kind == 'range':
        raise AssertionError  # shouldn't appear outside call args
```

For arith:

```python
def _arith(op, left, right):
    # coerce both
    lerr check already done (cell-level errors handled)
    # None → 0
    if left is None: left = 0
    if right is None: right = 0
    if isinstance(left, str): return error('#VALUE!')
    if isinstance(right, str): return error('#VALUE!')
    # left is number now
    ...
    if op == '+': return left+right
    '-': left-right
    '*': left*right
    '/':  # float always
        if right == 0: return error('#DIV/0!')
        return left / right
```

Wait: right == 0 — should division by zero for int or float return #DIV/0!? Yes. Note 0 == 0.0. Fine. Also should division be int result for ints? "/ always gives float" → 4/2 → 2.0.

Text in arithmetic: left is str (text) → #VALUE!. But also: what if the text is exactly "#VALUE!"? It's still text → #VALUE!. Good. And error cells: caught earlier as err instance (never str). Good.

Coercion of None → 0 in binary op. But hold on — in binary op, left could be text str. But what about a bare text in expression that isn't text chain? E.g., formula "=A1+1", A1 = text "x": arith("+", "x", 1) → #VALUE!. Good.

Unary minus: coerce, then negate: -0→0. -1.5→-1.5. Division... n/a.

Function call:

```python
def _call(self, func, args, memo):
    func_upper = func.upper()  # normalize already at parse
    if func_upper == 'SUM': ...
    ...
```

We allow only SUM/MIN/MAX/AVG at parse time (unknown → #ERROR!). So call knows func is one of these.

Args evaluation:

```python
def _call(func, args, memo):
    numbers = []  # list of int/float
    for arg in args:
        if arg kind == 'range':
            # iterate cells in rectangle
            for cell in cells_in_rect(arg.c1, arg.c2):
                v = memo[cell]
                if is_err(v): return v
                if isinstance(v, (int,float)): numbers.append(v)
                # text and None skipped
        else:
            v = self._eval_node(arg.expr, memo)
            if is_err(v): return v
            if v is None: continue  # nothing
            if isinstance(v, str): return error('#VALUE!')
            numbers.append(v)
    # semantics
    if func == 'SUM': return sum of numbers (0 if none: int 0? SUM of nothing is 0 — int 0)
```

Sum of nothing → 0. Sum of numbers: int + int = int; float + int → float. Python's sum() handles ints/floats naturally. But "SUM of nothing is 0" — int 0. sum([]) == 0. Good.

MIN/MAX of nothing → 0. MIN of list → min, MAX → max. If one number: that number.

AVG: len(numbers) == 0 → #DIV/0!. Else mean: sum(numbers)/len(numbers) — float always (Python division → float; if all ints, sum/len → float). Good.

Range cell iteration order: rectangle from corners; order doesn't matter for numeric accumulation except error detection: "if a cell in the range holds an error, the function returns that error" — if multiple error cells in range, which error? "operands and function arguments are evaluated left to right; the first error encountered is the result." So iterate in some order — top-left to bottom-right — and return the first error found. Good. Which order is "left to right"? For a range arg, cells ordered by row then column presumably. Fine.

Wait, also: the cell values in the range come from memo — but memo holds evaluated values including errors (as _Error). Those _Error values have codes. Good — return v directly (it's the error).

Rect iteration:

```python
def _iter_rect(self, c1, c2):
    col1, row1 = parse_cell(c1)  # (colIndex, row)
    col2, row2 = parse_cell(c2)
    for row in range(min(row1,row2), max(row1,row2)+1):
        for col in range(min(col1,col2), max(col1,col2)+1):
            yield col_name(col) + str(row)
```

Col name from index: A=1? Use 1-indexed: col index 1.. : 1→A, 26→Z, 27→AA. Convert.

Parsing cell name:

```python
def _parse_cell(self, name):
    m = _CELL_RE.match(name)
    letters = m.group(1); row = int(m.group(2))
    col = 0
    for ch in letters:
        col = col*26 + (ord(ch.upper()) - ord('A') + 1)
    return col, row
```

Now the topological evaluation for the target cell.

Let me now structure `_eval_formula`:

```python
def _get_formula_tree(self, cell):
    raw = self._raw[cell]
    # parse and cache? Cache per (cell, raw) — store alongside? 
```

Caching: since changes modify cells, memoization across get() calls is tricky. Simplest correct: compute fresh each get() call. 5000-chain: each get does full recompute O(chain length). Repeated gets: 5000 cells × maybe many cells → hmm "get on any cell in such a chain must be fast (well under a second total for repeated gets after one change)". Repeated gets on the chain: e.g., get A5000, then get A4999, ..., each is O(chain) — 5000 gets × O(5000) = 25M operations — too slow? "for repeated gets after one change" — maybe they do get on one cell repeatedly? Unclear. Let's implement caching with invalidation: keep a memo keyed on the raw string of each formula cell. When set() is called on a cell, invalidate... Dependencies complicate invalidation (a change to A1 affects A2...A5000). Simplest robust: implement a dependency-aware cache: since we can't know which cells depend on a change cheaply without reverse edges, we can recompute only necessary parts.

Alternative: keep `self._cache` dict cell → (raw, value) with "generation" counter: each set/clear bumps generation and clears cache entirely. That gives O(chain) per get (recompute each get). Repeated get then recomputes each time: get A5000 → O(5000); get A5000 again → O(5000) again (cache cleared each set only — not each get). Wait the cache persists across gets; set clears it. So: after one change (set on A1), get A5000 → O(5000). Then get A5000 again → cache hit → O(1). Repeated gets fast. 

But careful: is that valid per spec? "get always returns the value consistent with the current contents of all cells" — after a change, first get recomputes. With invalidation-on-set, get before any change returns cached consistent values. Correct.

Cache structure: `self._cache` = {cell: value} — full snapshot consistent with current raws. On `set`, we need to invalidate... but wait, if we just clear the whole cache on each set, then each get after change recomputes the whole chain — that's fine (one change then repeated gets → one expensive get, rest O(1)). "well under a second total for repeated gets after one change" — one O(5000) computation + small lookups. Actually the first get after change does full O(N) work. Other gets O(1)-ish. 

Hmm, but maybe we can be smarter: incremental recompute with reverse dependency edges. That's more complex but still manageable. Let me consider: maintain `self._cache` = {cell: (raw, value)}. On set(cell, value): update raw; then recompute only cells whose contents/dependencies changed. To find affected cells, we need reverse adjacency: cell → set of dependents. We can compute reverse adjacency from the current graph... but formulas reference ranges whose contents change... A change to a cell C affects any cell that references C directly or via range. We can compute dependents by scanning all formula cells each set? That's O(N × formula size) per set — 5000 cells, fine but set also needs to be fast-ish. Probably fine.

Simplest correct + fast enough: clear cache on every set/clear. Then get(target) computes the reachable subgraph of the target from scratch (O(reachable cells)) each time after a set. Repeated gets hit cache. This is well under a second for 5000-chain. I'll do that. Actually — optimization: keep cache across set, but invalidate affected subgraph. Meh. Keep it simple.

But wait: cache must also handle get on any cell (including non-formula cells) — trivial.

Alright, also `get` on a cell with a formula whose dependencies include cells... Let me carefully do the topological evaluation.

Implementation:

```python
def _value_of_cell(self, cell):
    # cell is canonical
    raw = self._raw.get(cell)
    if raw is None or raw == "": return None
    if not raw.startswith("="):
        return self._classify(raw)
    return self._eval_formula(cell)
```

_eval_formula(target):

```python
def _eval_formula(self, target):
    # returns value (int/float/str/None/_Error)
    seen = {}  # cell -> deps(list, tuple)
    stack = [target]
    while stack:
        c = stack.pop()
        if c in seen: continue
        deps = self._deps(c)   # parse safe
        seen[c] = deps
        for d in deps:
            if d not in seen:
                stack.append(d)
    # hmm: seen set during gathering — need seen before pushing, but we mark seen on pop; duplicates fine.
```

Wait, there's a bug: we mark c as seen when popped; two paths could both push c, fine. But deps gathered when popped: `_deps(c)`:

```python
def _deps(self, cell):
    raw = self._raw.get(cell, "")
    if not raw.startswith("="):
        return ()
    tree = self._parse_safe(cell, raw)
    if tree is None: return ()
    return tuple(sorted(set(self._collect_cells(tree))))
```

`_collect_cells` walks AST collecting CELL nodes and range cells (full expansion of range? For dependency gathering, ranges could expand to huge sets — e.g. A1:ZZ100 → 70k deps. That would make seen huge and Kahn slow. Hmm.

Alternative: keep ranges as-is for dependency purposes. For Kahn, edges are cell->refs; a cell referencing range R depends on cells in R. Kahn needs actual deps. If ranges are huge, we can't avoid expansion with this approach. 

Option: cap expansion — if a range is large (say > 100000 cells), we could... hmm. Spec doesn't give limits. Tests probably don't use huge ranges. But a pathological test could do A1:ZZ100. 70000 cells each checked... Kahn O(N) over 70k, fine actually! 70k cells is okay. Fine — expand ranges; Kahn with 70k cells is still fast. Let's not worry.

But cell parsing: `_parse_safe(cell, raw)` — parse errors → return None. Then _deps returns (). Then in evaluation, cells with parse errors get #ERROR!.

Wait, subtle: cells that depend on a cell with a parse error: parse error means formula can't be parsed → the cell's value is #ERROR!. The dependent cell references it → gets the #ERROR! error. Correct (propagation). And the parse-error cell itself depends on nothing (no deps extracted — since we couldn't parse). That's fine: Kahn marks it as processed with value #ERROR!.

Now, Kahn's algorithm:

```python
    seen = set(...)  # all reachable cells
    deps = {c: self._deps(c) for c in seen}
    remaining = {c: len(s) for c, s in deps.items()}  # distinct cells
    in_degree counting
    queue = deque(c for c in seen if not deps[c])
    order = []
    while queue:
        c = queue.popleft()
        order.append(c)
        for d in rev[c]:  # cells that depend on c
            remaining[d] -= 1
            if remaining[d] == 0: queue.append(d)
    unprocessed = set(seen) - set(order)
```

Need reverse adjacency: for each c, for each dep in deps[c]: rev[dep].add(c).

Then evaluate:

```python
    values = {}
    for c in order:
        values[c] = self._eval_cell(c, values)
    for c in unprocessed:
        values[c] = _Error('#CYCLE!')
    return values[target]
```

Wait — need care: Kahn's `remaining[c]` = number of deps never processed. When a dep is processed, decrement. Remaining initially = len(deps[c]). If deps[c] contains duplicates? We dedup via set. Also deps might not include all seen cells — deps are always in seen because seen includes all deps. Yes: seen includes deps of every popped cell. Note `seen` gather order via stack pop — reachable set complete. Good.

Wait, subtle bug in reachable gathering:

```python
seen = set()
stack = [target]
while stack:
    c = stack.pop()
    if c in seen: continue
    seen.add(c)
    for d in self._deps(c):
        if d not in seen:
            stack.append(d)
```

This is correct: when we pop c, add to seen; push unseen deps. Duplicate pushes fine. seen grows to closure. Good.

`_deps` uses parse — but wait, _deps(c) parses c's formula. For chain of 5000, each get re-parses all 5000 formulas on cache miss. Fine, and cached afterwards.

`_eval_cell(cell, values)`:

```python
def _eval_cell(self, cell, values):
    raw = self._raw[cell]
    if not raw.startswith("="):
        return self._classify(raw)  # non-formula; note: raw could be ""?
    # formula
    tree = self._parse_cached(cell, raw)
    if tree is None:
        return _Error('#ERROR!')
    return self._eval_node(tree, values)
```

Hmm wait — values dict should contain all cells needed. In _eval_node, for cell refs, values[cell] — but cell might not be in values? For processed cells, values[cell] set. For unprocessed (cycle) cells, values[cell] = #CYCLE!. For non-formula cells, values[cell] set during order processing... wait — processed cells include non-formula cells (they're processed in order since no deps). Non-formula cells: _eval_cell → _classify. Good.

But hmm — `values` doesn't include unprocessed cells — we set those explicitly. Good. But in _eval_node, a cell ref could point to a cell NOT in seen? No — cell refs in the AST are collected by _collect_cells into deps, and seen includes all deps. Good.

Also: `values` — dict in _eval_formula: populate in Kahn `order` (dependencies first). Yes, Kahn's order is dependencies-first. Good.

Now, the formula tree parse cache: `_parse_cached(cell, raw)` — caches AST keyed on cell → (raw, tree). Since raw can change on set, cache key includes raw. Use self._ast_cache with invalidation on set, or just key by raw. Store in self._ast_cache: {cell: (raw, tree)}. On set(cell), we invalidate that cell's cache; but set on cell X invalidates X's parse only — other cells' ASTs don't depend on X's raw (their own raw unchanged). Good: keep self._ast_cache = {} and invalidate only the changed cell. But dependents' values cached — cleared via values cache. Two different caches: AST cache (persists, keyed with raw string) and values cache (per set). Simplest: keep AST cache in instance dict, on set(cell) remove self._ast_cache[cell]. Values cache: self._cache = {} cleared on set. Wait but _eval_formula computes only reachable cells; after change to a cell X, cache cleared entirely → next get recomputes reachable set of target — 5000 cells — fast.

Hmm, but do we even need values cache across gets? "repeated gets after one change" — if cache cleared on set, then first get computes, subsequent get hits cache. Yes we need values cache so repeated gets are fast. Let's implement `self._value_cache`. On set: recompute... just clear `self._value_cache = {}`.

Actually — we could avoid full clear: compute reverse deps and invalidate only dependents. But keep it simple and correct: clear cache. 5000-chain recompute: parsing 5000 formulas + Kahn + evaluation... should be well under a second. Parsing via regex/tokenizing — fine.

Hmm, one more consideration: performance of _deps parsing for all cells every get after change. With cache clear per set, each get recomputes. Fine.

Cycle detection note — the "GRAY" issue with Kahn: consider a cycle among formulas where one parses but has deps, plus an outer cell depending on cycle. All fine.

Potential subtlety: Kahn with unprocessed set = ancestors of cycles. But is that fully correct per spec? "every cell in a cycle, and every cell that (directly or indirectly) depends on a cell in a cycle, evaluates to #CYCLE!". Yes, ancestors of cycle cells (including cycle cells) get #CYCLE!, all others evaluated normally. 

Another subtlety: what about a formula cell with a cycle that also has parse error — it's unprocessed → #CYCLE!. Good (priority).

Edge: self-reference `A1 = =A1` → deps[A1] = {A1} → remaining[A1]=1 → queue empty (A1 not in initial queue) → A1 unprocessed → #CYCLE!. Good.

Edge: `A1 = =SUM(A1:A3)` where A3 depends... complex; fine.

Now errors in arithmetic on self/empty: let me double check "Value of a referenced cell inside arithmetic: number → itself; empty (None) → 0; text → error #VALUE!; error → that error." — our arith handles.

Division by zero within range counting? fine.

Now get_raw: exact string last passed to set; "" if never set. 

```python
def get_raw(self, cell):
    name = self._validate(cell)  # raises ValueError
    return self._raw.get(name, "")
```

set:

```python
def set(self, cell, value):
    name = self._validate(cell)
    if not isinstance(value, str): value = str(value)  # ?
```

Hmm — spec says set(cell: str, value: str) with value: str. Should we coerce non-str? Type hint says str. I'll just use it as-is; maybe coerce defensively? If someone passes an int... The spec doesn't say. Safest: accept any, convert non-str to str? Hmm, "Values passed to set" — strings. I'll defensively str() non-str values? That could mask errors... Actually I think just trust the contract but handle gracefully: if not isinstance(value, str), convert via str(value). Hmm — careful: value=0 → str(0)="0" → int 0. That's reasonable. I'll do it.

Validation raises ValueError for invalid names: validate via regex; raise ValueError with informative message.

set clears: value == "" → store "" (cleared). get: "" → None. get_raw: "" → "". Note: an explicitly set "" clears — raw "" same as never-set. Fine (get_raw returns "" either way — spec says "" if never set; set("","") clears, get_raw → "". Fine.)

get on invalid name → ValueError. get_raw same. set same.

Now classify:

```python
_INT_RE = re.compile(r'-?[0-9]+$')
def _classify(self, value):
    s = value.strip()
    if _INT_RE.match(s):
        try:
            return int(s)
        except ValueError:
            return value  # insanely large number? int() doesn't fail on digits
    try:
        f = float(s)
        if math.isfinite(f): return f
    except ValueError:
        pass
    return value
```

Wait: huge int like "9"*100? int() handles big ints fine. float(s) on "999...9" → possibly inf → not finite → text. But int branch catches digit-strings first. Note: "1_000" → int branch? No: `-?[0-9]+` — underscore not matched. float("1_000") — Python 3 allows underscores in float literals: float("1_000") == 1000.0! Hmm. float(s) in Python accepts underscores: float("1_000.5") → 1000.5. Spec: "Else if float(s) succeeds" — so underscores accepted by Python's float → value is float 1000.0? Should "1_000" be number 1000.0? Per spec, float(s) succeeds → float. So yes, 1000.0. Accept Python's behavior. Similarly "1e3" → 1000.0. ".5"? float(".5") succeeds = 0.5 → float 0.5! Interesting — the spec's value classification uses float(s) directly, so ".5" → 0.5. Fine, follow literally.

What about "-" alone? int branch no; float("-") fails → text "-". Good. "." → float fails → text. Good. "0x10"? float fails → text. Good. What about " 1 " → s="1" → int 1. But text is original string " 1 " — wait no, if int matches, value = int 1. Good.

Non-finite: "inf", "infinity", "nan", "1e999" → float succeeds but not finite → original string unchanged (text). Good.

Now get on formula cells — result type: int/float/str/None. Errors as strings. Text cells → string. Good.

One more subtlety: "A string starting with = is a formula". What about a string starting with "=" but is e.g. "="? Formula with empty content → parse fails → #ERROR!. Good. What about "= ="? tokens: = stripped, "=" char... tokenizer: after stripping "=", s="=" → char '=' is not digit/alpha/op → raise → #ERROR!. Good.

Wait — careful: formula is raw.startswith("="); then parse with the rest. For "=" alone, s="" → parser: parse_expr → no tokens → raise → #ERROR!. Good.

Now — formula result for a formula that's just a number: `= 3` → 3? tokens: num 3 → expr → 3. Good. Formula = text cell reference - empty→None → returns None for formula `=A1`? Hmm, per our eval, cell ref returns None → get returns None. Spec: "A cleared or never-set cell has value None" — doesn't explicitly say formula referencing empty. Should formula `=A1` (A1 empty) return None or 0? Hmm.

Let me think about "Value of a referenced cell inside arithmetic: ... empty (None) → 0". This explicitly scopes empty→0 to arithmetic — implying outside arithmetic (e.g. `=A1`) the value stays None. So formula `=A1` → None → get → None. That's consistent. OK.

And text: formula `=A1` where A1="hi" → "hi". Interesting: get returns "hi" — a text value via formula. That seems right.

Now the "first error encountered is the result" ordering for binary ops: left evaluated, if error returned; then right. For function call: args left to right.

Wait, there's a subtle issue in function arg evaluation order: `_call` iterates args and evaluates them left-to-right, returning first error. Good. Within an arg expr, evaluation is ordered. Good.

Range iteration: for errors inside ranges, "the first error encountered" — left to right. For a rectangle, natural order is row-major (top-left to bottom-right)? Or column-major? Spec doesn't define; row-major is natural reading. Fine.

Now, recursion depth of AST eval: expressions nest like `(((((1)))))` — depth bounded by nesting; pathological inputs could blow recursion limit. Tests use 5000-chain which is via cells, not nested expressions. Accept recursion.

Parser recursion: same. Accept.

But wait — what about the "chain" formulas themselves: A2 = "=A1+1" — 5000 cells. Our Kahn approach avoids recursion for cell-level evaluation. 

One more: parse errors likely in _deps when parsing. _parse_safe returns None on error. AST cache: store (raw, ast) where ast may be None.

Let me also double check the Kahn `deps`: for cell with formula, deps = collected CELL nodes + expanded range cells. `_collect_cells(tree)`:

```python
def _collect_cells(self, node):
    kind = node[0]
    if kind == 'cell': yield node[1]
    elif kind == 'num': pass
    elif kind == 'unop': yield from self._collect_cells(node[1])
    elif kind == 'binop': yield from collect(left), collect(right)
    elif kind == 'call':
        for arg in node[2]:
            if arg[0] == 'range':
                for cell in self._range_cells(arg[1], arg[2]): yield cell
            else:
                yield from self._collect_cells(arg[1])
```

And cell names are canonicalized (uppercase). Range cells generated canonical (uppercase). Good.

Also dedupe not needed at this level (Kahn counts distinct). In _deps, return tuple(set(...))? Set ordering nondeterministic — fine.

Actually, wait: is parsing a cell's formula needed for deps if the cell is in the reachable set? Yes. But there's a catch — `_deps` for each formula cell each time (after set invalidates cache). Each get re-parses. Fine.

Now let me think about the visited/seen gather more carefully with Kahn's reverse edges:

```python
def _evaluate(self, target):
    seen = ... gather ...
    deps_map = {}
    rev = {}  # dep -> list of cells depending
    for c in seen:
        d = self._deps(c)
        deps_map[c] = frozenset(d)?? or set
        for x in d:
            rev.setdefault(x, []).append(c)
    remaining = {c: len(deps_map[c]) for c in seen}
    q = deque(c for c in seen if remaining[c] == 0)
    order = []
    while q:
        c = q.popleft()
        order.append(c)
        for rc in rev.get(c, ()):
            remaining[rc] -= 1
            if remaining[rc] == 0:
                q.append(rc)
    unprocessed = [c for c in seen if c not in set(order)]
```

Better: track processed via order set or check remaining. Use processed_set = set(order). unprocessed = seen - processed_set.

Then values:

```python
    values = {}
    for c in order:
        values[c] = self._eval_cell(c, values)
    for c in unprocessed_cells:
        values[c] = _Error('#CYCLE!')
    return values[target]
```

_eval_cell:

```python
def _eval_cell(self, cell, values):
    raw = self._raw.get(cell)
    if raw is None or raw == "":
        return None
    if not raw.startswith("="):
        return self._classify(raw)
    tree = self._parse_ast(cell, raw)
    if tree is None:
        return _Error('#ERROR!')
    return self._eval_node(tree, values)
```

_eval_node with memo `values` containing all reachable cells? For each cell ref — yes all in values (processed or unprocessed set). Good.

Now `_Error` class:

```python
class _Error:
    __slots__ = ('code',)
    def __init__(self, code): self.code = code
    def __repr__(self): return f"<Error {self.code}>"
```

get():

```python
def get(self, cell):
    name = self._validate(cell)
    key = name
    if key in cache return it
    v = self._value_of_cell(key)
    cache[key] = v
    return self._convert(v)
```

_convert(v): _Error → v.code; None → None; else v.

Cache cleared on set. Also need cache correctness: get(cell) where cell is a text cell — cache stores value. On set(other cell), clear whole cache. Correct.

Hmm, one concern: `_deps` parsing + full Kahn on every cache-miss get — 5000-chain with formula A_k = "=A_{k-1}+1", get A5000: 5000 cells parsed, Kahn fine. Probably a few ms to tens of ms. Repeated gets: cache hit. 

Now get on never-set cell: raw "" → None. Good. Validate name first.

Also `get` when raw exists but fails to classify? no.

Let me double-check parse_formula handling of unary in function args: `SUM(-1)` → arg expr → unary minus → 1... wait, arg expr parse: parse_expr → term → unary → "-" unary → primary num 1 → -1. Good.

`SUM(-A1)` → -value(A1). Good.

`MIN(A1, B1)` → 2 args. Good.

Unknown function: `FOO(1)` → name FOO → not in {SUM,MIN,MAX,AVG} → #ERROR!. Good.

`SUM(A1:ZZ100)` — range expansion in deps: 702 columns × 100 rows = 70,200 cells! That's slow but works. Hmm — should I optimize? The O(width*height) expansion happens for each dependent cell — one dependent only, so 70k deps once. Kahn with 70k+ nodes — fine, under a second.

Wait, actually — the deps expansion: `_deps(cell)` for a single dependent cell returns 70k cells. Then `seen` gather loops — fine. Kahn for 70k nodes with queue — fine. And `values` dict gets 70k entries each _eval_cell → each computes its own value: non-formula cells → _classify — 70k classify calls... could be ~10-50ms. Fine.

Now, the cell-value iteration in function args: `_iter_rect` — re-iterates. For evaluation: for each range arg, iterate cells in rect and look up values[cell]. 70k lookups — fine.

Let me also handle: range where corners reversed: `SUM(B3:A1)` → rect from (1,1) to (2,3). Good.

Row/column: A1 → (1,1). B3 → (2,3). Good.

Now the tokenizer detail: after stripping "=", s could contain ":" etc. Note cell names are pure letters+digits; RANGE CELL ":" CELL — two 'cell' tokens. NAME vs CELL: "A1" vs function "SUM": letters-only token → name. "A1" token → cell. What about "AB1"? letters "AB", digits "1" → cell "AB1". Good. "SUM1"? letters "SUM", digits "1" → cell token "SUM1"! Then in parser, primary → cell token → validate "SUM1" → letters "SUM" valid, digits "1" → cell "SUM1" — valid cell! Hmm! Is that right? Per grammar, CELL := letters digits — so "SUM1" is indeed a cell (column SUM? no wait — letters "SUM" is a valid column). Hmm, that's per grammar: CELL is any letters followed by digits. "SUM1" matches. So function call "SUM(1)" — tokens: "SUM" letters — wait! "SUM(1)" — tokenization: letters "SUM" (no digits follow, next char is '(') → name token "SUM". Good. "SUM1(1)" → cell token "SUM1", then '('... → primary cell SUM1, then '(' → expr ends (primary returned), formula sees '(' → trailing garbage → #ERROR!. Good.

What about "SUMA1"? letters "SUMA" (no digits) → name "SUMA" → unknown function → #ERROR!. Good. Note "SUMA" starts with... doesn't matter.

Now validation of cell tokens in parser:

```python
def _expect_cell_token(token):
    name = token[1]
    if not _is_valid_cell(name): raise FormulaError()
    return name.upper()
```

In range parsing too.

Ranges with invalid cells → #ERROR!. Good.

Now, one thing to verify: the grammar says `arg := RANGE | expr`, and RANGE only inside function. Our arg parser: peek CELL + ":". Also — what if function arg is `A1:B2` and A1 is invalid cell name? token is cell "A01" (digits "01")? Wait — tokenizer: letters "A", digits "01" → cell token "A01". Parser peek: token kind 'cell' → check next is ':' → range parse → expect cell "A01" → validate → row "01" → invalid → raise → #ERROR!. Good.

Now formula string with weird whitespace: "= SUM ( A1 )" — tokens handle spaces. Good.

Tokenizer error: unexpected char like "$" in formula → raise → #ERROR!. Good. Actually — where is tokenize called? In _parse_ast. Good.

Now about `get` validating name: regex on original case — accept case-insensitive. Normalize to uppercase. 

```python
_CELL_RE = re.compile(r'^([A-Za-z]+)([0-9]+)$')
def _validate_cell(name):
    if not isinstance(name, str): raise ValueError("invalid cell name")
    m = _CELL_RE.match(name)
    if not m: raise ValueError(...)
    digits = m.group(2)
    if digits[0] == '0': raise ValueError(...)
    return name.upper()
```

This also accepts "ZZ100" (letters "ZZ", digits "100"). Good. Regex digits "[0-9]+" — ASCII. Good. Note: name "A". → "A" doesn't match (no digits) → invalid. "1A" → no match → invalid. "A1B" → no match (B after digits) → invalid. Good — get_raw("A1B") raises.

Wait, "A1B": regex `^([A-Za-z]+)([0-9]+)$` — "A1B": letters "A", then "1" then "B" — regex needs only digits after letters → "B" fails → no match. Good.

Note: Python str.isspace? Use c.isspace() in tokenizer — includes unicode whitespace — fine (whitespace allowed between tokens).

Empty string formula check: set("A1","=") — raw starts with "=" — parse: s = "" → no tokens → parse_expr raises → #ERROR!. Good. But hmm: is "=" a valid formula by "set never raises"? set doesn't parse, fine. get → #ERROR!. Good.

Wait — what about the internal _parse function receiving formula; I strip the leading "=". Then tokenize. But what if raw = "=="? s = "=" → tokenizer: '=' char → not digit/alpha/op → raise → #ERROR!. Fine.

Now, classify handles value strings that begin with "="? No — classify only called for non-formula strings. Good.

Now, caching details:

```python
class Sheet:
    def __init__(self):
        self._raw = {}
        self._ast_cache = {}   # cell -> (raw, tree or None)
        self._value_cache = {} # cell -> raw computed value (int/float/str/None/_Error)
```

set(cell, value):

```python
    name = self._validate_cell(cell)
    if not isinstance(value, str):
        value = str(value)   # defensive
    if self._raw.get(name, "") == value:
        return?  # no change → no cache clear
    self._raw[name] = value
    self._ast_cache.pop(name, None)
    self._value_cache = {}
```

Hmm — should we skip cache clearing if value unchanged? Fine optimization; correct either way (raw equal to current). Actually if unchanged, clearing cache would be unnecessary but correct; skipping is fine.

get:

```python
    def get(self, cell):
        name = self._validate_cell(cell)
        if name in self._value_cache:
            v = self._value_cache[name]
            return self._convert(v)
        v = self._value_of_cell(name)
        self._value_cache[name] = v
        return self._convert(v)
```

_value_of_cell(name) — internal as before.

Note: _value_of_cell returns _Error or None or number or str text.

Cache: after full evaluation, _value_of_cell computes only target's reachable cells and returns values[target]; but the value could depend on unprocessed cells — handled.

But wait — the value_cache is keyed by cell; after set clears it, each get caches only the target cell. Other cells' cache entries are stale? No — cache is cleared entirely on set, so each get after set recomputes reachable subgraph from scratch. Good. But wait — _value_of_cell recompute per get: `get("B1")` where B1's subgraph overlaps A's subgraph — we recompute; fine.

Edge: values cached for target = e.g. A1 = "5" — returns 5. A1's formula? none. Fine.

Now, check 5000-chain performance more carefully: Each get after one set walks 5000 cells — `_deps` parses each formula once (tokenizing ~10 chars each) — 5000 of those — fast (<50ms). Kahn over 5000 — fine. Evaluation 5000 nodes — fine. Repeated gets: cache hit. Total well under a second. 

But hmm — is the cache correct across get on different cells after set? After set clears cache, get(A5000) computes values for all reachable cells, but only caches... the target in self._value_cache. Subsequent get(A2500) — not in cache → recompute O(5000) again. Hmm! Repeated gets across different cells of the chain would recompute each time — O(n) each, n=5000 — each maybe 10ms — 5000 gets = 50s. Hmm, that might violate "well under a second total for repeated gets after one change".

Improve: after computing _value_of_cell(target), populate the value cache with ALL values from the evaluation (the Kahn order + unprocessed). Then repeated gets on any cell in the chain hit cache. Yes! _value_of_cell should, on success, store all values in the cache. Implement _value_of_cell to return target value and also fill self._value_cache with the computed values dict.

```python
    def _value_of_cell(self, target):
        values = self._compute_values(target)
        self._value_cache.update(values)
        return values[target]
```

But careful: values dict includes cells in subgraph — all consistent. Good. Now repeated gets → cache hit. Total for repeated gets after one change: one full computation + cache hits. 

Actually wait — could there be memory blow-up? Chain of 5000 — 5000 cache entries — fine.

Now, what does `get` do on text cell caching — fine.

Now let's double check dependency collection for RANGE cells: `_collect_cells` yields range cell names. `_deps` dedupes with set. Fine.

Now — one more consideration about the Kahn unprocessed set: The unprocessed set = cells whose deps include an unprocessed cell. We set #CYCLE!. But: is it exactly equal to "cycle cells + dependents"? Let me prove: Let C = set of cells in cycles (in the reachable subgraph). Any cell not in any cycle: its deps... hmm, suppose cell X's dep is a cycle cell C. X's remaining > 0 until C processed; C never processed → X unprocessed. X unprocessed. Cell Y with no cycle dep: all deps have no cycle deps... inductively: cycle cells unprocessed; cell with dep unprocessed unprocessed; cell with all deps processed → processed. Initial queue: leaves (no deps) processed. So processed set = cells with no unprocessed deps = exactly those not "depending on cycle" (transitively). Let me define good set: cells all of whose deps (transitively) are not in cycles... Processed cells are exactly cells with no dep in the cycle set... Since a cell with all deps processed gets processed, induction on (reverse topological) order shows processed = cells not depending on any cycle cell... but cycles aren't linearly ordered; simplest: remaining[c] > 0 iff c has a dep with remaining > 0. Unprocessed = {c : ∃ dep unprocessed}. Suppose c in a cycle and not part of... every cell in a cycle has all deps in the cycle; remaining counts cycle deps... all unprocessed → remaining > 0. Good. And any cell whose dep-chain reaches a cycle cell → remaining > 0 → unprocessed. And any cell not reaching a cycle cell → all deps processed → processed. Matches spec. 

Now let me also double check the "first error" semantics for function call with multiple args where an earlier range arg has error and later arg is error — return first (left-to-right). Yes, we iterate in order and return first error found. But careful — we iterate args in order; for each arg, we return first error encountered *within that arg*; proceed to next arg only if no error. Yes.

Within a range arg: return first error encountered (row-major). Yes.

Now — BINOP coercion: should the error from coercion (text) be #VALUE! — yes per arith. And should a TEXT cell inside arithmetic return #VALUE! even if it's exactly the text "#VALUE!"? Yes — text → #VALUE!. Correct.

Division by zero: if right coerces to 0 — return #DIV/0!. But what about 0.0? == 0 → raise. Good.

What about the number 0 as result of unary minus on 0? 0. Good.

Now `AVG`: mean → always float: `sum(numbers) / len(numbers)` — ints: sum is int, int/int = float. Good. Always float.

`SUM`: "SUM of nothing is 0" — int 0. Sum of ints — int. Sum of floats — float. Python: sum([1, 2.5]) = 3.5. Good.

`MIN`/`MAX` of nothing → 0 (int). min(numbers) → int/float. Good.

Now cell text classification for formula cells: formula result could be a string that looks like an error — e.g. `="#ERROR!"`? Hmm, there's no string literal in the grammar! Expressions are NUMBER | CELL | FUNC | "(...)" — no string literals. So no formula produces error-looking strings except via cell reference to text cell "#VALUE!". In that case formula `=A1` where A1 = "#VALUE!" (text) → formula returns "#VALUE!" as text! Wait — that's a cell whose value is a text cell's content. Then get returns "#VALUE!" — as text! And arithmetic on it → #VALUE!. That's correct per spec: the text cell is just text.

But hold on — the distinction between real errors and text: internally we use _Error objects, so a text cell's "#VALUE!" string is stored as str, not _Error. 

But: formula `=A1` where A1="#VALUE!" → _eval_node returns the str → get → "#VALUE!". Spec: get returns computed value — text cell referenced — text. Fine. (The "note" says text cells looking like errors are just text.) Good.

Now — one more consideration: "get" for the target cell when that cell's raw is set but parse fails AND cell is also in a cycle: handled (unprocessed → #CYCLE! priority). Good.

Now let me think about `set` clearing vs never-set: `get_raw` returns "" if never set — and set to "" → get_raw "" — consistent.

Now let me also double check the cell-name regex normalization in get/get_raw/set: invalid row number "A01" raises. "A1B" raises. " " (empty) raises.

Now write the code.

```python
"""Minimal spreadsheet engine."""
import math
import re
from collections import deque


# ---- value representation ----
class _Error:
    __slots__ = ("code",)
    def __init__(self, code):
        self.code = code
    def __repr__(self):
        return "<Error %s>" % self.code
    def __eq__(self, other):
        return isinstance(other, _Error) and other.code == self.code
    def __hash__(self):
        return hash(self.code)


def _err(code):
    return _Error(code)


_VALID_NAME_RE = re.compile(r"^([A-Za-z]+)([0-9]+)$")
_INT_RE = re.compile(r"-?[0-9]+$")
_FUNC_NAMES = {"SUM": "SUM", "MIN": "MIN", "MAX": "MAX", "AVG": "AVG"}


def _col_to_name(n):
    s = []
    while n > 0:
        n, r = divmod(n - 1, 26)
        s.append(chr(ord('A') + r))
    return "".join(reversed(s))


def _cell_parts(name):
    m = _VALID_NAME_RE.match(name)
    letters, digits = m.group(1), m.group(2)
    col = 0
    for ch in letters:
        col = col * 26 + (ord(ch.upper()) - ord('A') + 1)
    row = int(digits)
    return col, row
```

Tokenizer:

```python
class _FormulaError(Exception):
    pass


def _tokenize(s):
    toks = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
            continue
        if '0' <= c <= '9':
            j = i
            while j < n and '0' <= s[j] <= '9':
                j += 1
            is_float = False
            if j < n and s[j] == '.':
                is_float = True
                k = j + 1
                if k < n and '0' <= s[k] <= '9':
                    while k < n and '0' <= s[k] <= '9':
                        k += 1
                    i = k
                    text = s[i-j:k]?? hmm
```

Wait let me write cleanly:

```python
        if '0' <= c <= '9':
            j = i
            while j < n and '0' <= s[j] <= '9':
                j += 1
            is_float = False
            if j < n and s[j] == '.' and j + 1 < n and '0' <= s[j+1] <= '9':
                is_float = True
                k = j + 1
                while k < n and '0' <= s[k] <= '9':
                    k += 1
                text = s[i:k]
                i = k
            elif j < n and s[j] == '.':
                # "3." or "3.x" — hmm, "3." followed by non-digit is a NUMBER per? 
                raise _FormulaError("bad number")
            else:
                text = s[i:j]
                i = j
            toks.append(('num', float(text) if is_float else int(text)))
            continue
```

Hmm wait: "3.5" → token ('num', 3.5). What about "3."? Numbers grammar: digits ["." digits] — so "3." is INVALID (needs digits after "."). So if s[j] == '.' and not followed by digit → raise error → #ERROR!. Good? Hmm, but wait: "3." followed by "4" would be "3.4" — that's handled. "3.4.5": first token "3.4", then ".5" → '.' is not a digit/alpha/op/whitespace → raise → #ERROR!. Good.

But hold on — should "3." be a token that's then... doesn't matter, raising is correct behavior (syntax error → #ERROR!).

Wait, actually — hmm, one more: "3." followed by end of string: raise → #ERROR!. Good.

But hmm — is "3.5" the only float form? ".5" → token starts with '.', not digit → unexpected char → raise. But spec's VALUE classification allows ".5" via float() — that's for non-formula values, not in formulas. In formulas, NUMBER := digits ["." digits] — so ".5" invalid in formulas → #ERROR!. Good.

```python
        elif 'A' <= c <= 'Z' or 'a' <= c <= 'z':
            j = i
            while j < n and (('A' <= s[j] <= 'Z') or ('a' <= s[j] <= 'z')):
                j += 1
            letters = s[i:j]
            k = j
            while k < n and '0' <= s[k] <= '9':
                k += 1
            digits = s[j:k]
            i = k
            if digits:
                toks.append(('cell', letters + digits))
            else:
                toks.append(('name', letters.upper()))
            continue
        elif c in "+-*/(),:":
            toks.append(('op', c))
            i += 1
            continue
        else:
            raise _FormulaError("bad char %r" % c)
    return toks
```

Function NAME — uppercase them so SUM/MIN/etc. case-insensitive. Unary minus — grammar `unary := "-" unary | "+" unary | primary` — handled.

Parser class:

```python
class _Parser:
    def __init__(self, s):
        self.toks = _tokenize(s)
        self.i = 0

    def _peek(self, k=0):
        j = self.i + k
        return self.toks[j] if j < len(self.toks) else (None, None)

    def _next(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def _accept_op(self, op):
        if self._peek() == ('op', op):
            self.i += 1
            return True
        return False

    def parse_formula(self):
        tree = self.parse_expr()
        if self.i < len(self.toks):
            raise _FormulaError("trailing garbage")
        return tree

    def parse_expr(self):
        node = self.parse_term()
        while True:
            if self._peek() == ('op', '+'):
                self.i += 1
                right = self.parse_term()
                node = ('binop', '+', node, right)
            elif self._peek() == ('op', '-'):
                self.i += 1
                right = self.parse_term()
                node = ('binop', '-', node, right)
            else:
                return node

    def parse_term(self):
        node = self.parse_unary()
        while True:
            if self._peek() == ('op', '*'):
                self.i += 1
                right = self.parse_unary()
                node = ('binop', '*', node, right)
            elif self._peek() == ('op', '/'):
                self.i += 1
                right = self.parse_unary()
                node = ('binop', '/', node, right)
            else:
                return node

    def parse_unary(self):
        t = self._peek()
        if t == ('op', '-'):
            self.i += 1
            return ('unop', '-', self.parse_unary())
        if t == ('op', '+'):
            self.i += 1
            return ('unop', '+', self.parse_unary())
        return self.parse_primary()

    def parse_primary(self):
        t = self._peek()
        if t[0] == 'num':
            self.i += 1
            return ('num', t[1])
        if t[0] == 'cell':
            self.i += 1
            name = self._validate_cell_token(t[1])
            return ('cell', name)
        if t[0] == 'op' and t[1] == '(':
            self.i += 1
            node = self.parse_expr()
            if self._peek() != ('op', ')'):
                raise _FormulaError("expected )")
            self.i += 1
            return node
        if t[0] == 'name':
            fname = t[1]
            self.i += 1
            if fname not in _FUNC_NAMES:
                raise _FormulaError("unknown function")
            if self._peek() != ('op', '('):
                raise _FormulaError("expected (")
            self.i += 1
            args = []
            if self._peek() == ('op', ')'):
                self.i += 1
                return ('call', fname, args)
            while True:
                args.append(self.parse_arg())
                if self._peek() == ('op', ','):
                    self.i += 1
                    # parse next arg; allow empty? grammar requires arg after comma
                    continue
                if self._peek() == ('op', ')'):
                    self.i += 1
                    return ('call', fname, args)
                raise _FormulaError("expected , or )")
        raise _FormulaError("unexpected token")

    def parse_arg(self):
        # RANGE only here
        t = self._peek(0)
        t2 = self._peek(1)
        if t[0] == 'cell' and t2 == ('op', ':'):
            c1 = self._validate_cell_token(t[1])
            self.i += 2
            t3 = self._peek()
            if t3[0] != 'cell':
                raise _FormulaError("expected range end")
            c2 = self._validate_cell_token(t3[1])
            self.i += 1
            return ('range', c1, c2)
        return ('expr', self.parse_expr())
```

Hmm wait — parse_arg for non-range: after parsing expr, we don't check anything; the caller (parse_primary call) checks "," or ")" — but the expr parse itself could have consumed... Actually a subtle issue: expr parsing stops at "," or ")" naturally since "," and ")" are not binary operators. Good.

But — problem: in parse_primary's name branch, loop with `continue` after ',' — if there are more args, parse_arg is called. But if tokens end after ',' → parse_arg → parse_expr → parse_primary → peek returns (None,None) → raise. Good.

`t = self._peek()` for (None,None) when at end → t[0] == 'op' false...; parse_primary raises. Good.

Wait, in parse_arg, the peek of cell+':' — what about `SUM(A1:B2)` where A1 is invalid? validate raises → #ERROR!. Good.

`_validate_cell_token`:

```python
def _validate_cell_token(self, raw):
    name = Sheet-less validation
    m = _VALID_NAME_RE.match(raw)
    if not m: raise _FormulaError(...)  # shouldn't happen
    digits = m.group(2)
    if digits[0] == '0': raise _FormulaError(...)
    return raw.upper()
```

Now the 'cell' node uses canonical uppercase. Tokenizer uppercases function names and... hmm, should tokenizer uppercase cell tokens? Cell validation uppercases. In _validate_cell_token return raw.upper() — yes canonical uppercase.

Wait, hmm — the cell token from tokenizer is like "a1" (with original case). In validation, uppercase. Good.

Now, values.

```python
def _classify(self, value):
    s = value.strip()
    if _INT_RE.match(s):
        return int(s)
    try:
        f = float(s)
    except ValueError:
        return value
    if math.isfinite(f):
        return f
    return value
```

int(s) with "-..." fine. Very large digit strings → int big — fine.

Note: the value string might be e.g. "  " (just spaces)? s = "" — _INT_RE.match("") fails. float("") raises → text (original string "  "). Hmm — is a whitespace-only string ""? set("A1", "   ")? It's not "", so not cleared; classified as text "   ". float("   ") fails (strip in classify gives ""? wait — value.strip() = "" — is that an issue? float("") raises → text "   ". OK. Good.

Now evaluate.

```python
def _eval_node(self, node, values):
    kind = node[0]
    if kind == 'num':
        return node[1]
    if kind == 'cell':
        return values[node[1]]
    if kind == 'unop':
        v = self._eval_node(node[2], values)
        if isinstance(v, _Error):
            return v
        nv = self._coerce_number(v)
        if isinstance(nv, _Error):
            return nv
        return -nv if node[1] == '-' else nv
    if kind == 'binop':
        v = self._eval_node(node[2], values)
        if isinstance(v, _Error):
            return v
        nv = self._coerce_number(v)
        if isinstance(nv, _Error):
            return nv
        r = self._eval_node(node[3], values)   # evaluate RIGHT before coercing LEFT?
```

Hmm wait — coercion errors: "operands and function arguments are evaluated left to right; the first error encountered is the result." Coercion of left is part of evaluating left? Hmm. Text-in-arithmetic gives #VALUE!. If left is text cell and right is error cell: which error wins? Left-to-right: evaluate left (a text cell — returns text without error), evaluate right (error). Then coercion: left is text → #VALUE!? But the right is #ERROR!/#CYCLE!... 

Hmm. Per "operands ... evaluated left to right; the first error encountered is the result". The coercion of a text operand is derived from evaluating the operand. If I evaluate left cell → text (no error at cell-value level), then evaluate right → error cell → error encountered → return error? Or does left's text get converted to #VALUE! first?

Ordering: evaluate left → "x" (text). The text itself isn't an "error" until coercion. If we defer coercion until after evaluating both sides, then error in right wins ("#CYCLE!" from cell) before #VALUE! coercion of left. Is that right?

Hmm. Ambiguous. Spec: "operands and function arguments are evaluated left to right; the first error encountered is the result." In what order do we detect errors within an operand? For an expression operand, the full evaluation is "evaluating" it. I think cleanest: evaluate left % (full sub-expression); then coerce and check text → #VALUE! ... but that emits error from the LEFT before right is evaluated. That's "first error encountered" in left-to-right order of operand evaluation. I'll do: evaluate left; if error → return. Coerce left: if text → #VALUE!. Hmm, but coercion isn't really "evaluating left"...

Alternative: evaluate both operands, then coerce. Left text, right error → return right's error (#CYCLE!) — but left was a text... which error is "first encountered"? Evaluating left yields text (not an error). Evaluating right yields error. So the first error encountered is right's. Coerce → #VALUE! for left — that's a derived error, not "encountered". Hmm.

Alternatively: evaluate left (→ text or error). If error → return. Coerce left immediately: if text → return #VALUE!. Then evaluate right: if error → return. If text → #VALUE!. Then arithmetic. This gives left text winning over right error.

Hmm. Which is intended? "operands and function arguments are evaluated left to right" — with left-first coercion, we'd evaluate left first, and its error (#VALUE!) would be encountered before right is even evaluated. But is coercion of the left operand "encountering an error" during evaluation of the left operand? I'd argue: the coercion failure is part of computing the left operand's contribution in the addition... no, coercion happens in the parent operation.

Let me think about dispensability: examples likely tested: "text in arithmetic" → #VALUE!. Cross-error precedence... honestly ambiguous. Let me choose left-first coercion: evaluate left → if error return; coerce left → if #VALUE! return; evaluate right → if error return; coerce right → if #VALUE! return; compute. This matches left-to-right evaluation order most literally.

Hmm, actually... "The first error encountered" — if left is text, no error is "encountered" while evaluating the left cell (it returns text). The error is created by the operation on the text. I'll keep coercion left-first; either order passes tests, probably. Hmm... Let me think about which is more likely "correct" per spec.

The spec is a fictional spec, so tests presumably come from a grader that checks errors like #VALUE!. Simplest: evaluate operands left to right, and whenever an operand is unusable, return error (text → #VALUE!, error value → that error). Coercion of left happens after left evaluation, before right evaluation. OK.

Also: for the unary op: evaluate operand, coerce, negate/identity.

Range handling in function call:

```python
def _call(self, func, args, values):
    numbers = []
    for arg in args:
        a0 = arg[0]
        if a0 == 'range':
            for c in self._range_cells(arg[1], arg[2]):
                v = values[c]
                if isinstance(v, _Error):
                    return v
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    numbers.append(v)
                # None and text skipped
        else:
            v = self._eval_node(arg[1], values)
            if isinstance(v, _Error):
                return v
            if v is None:
                continue
            if isinstance(v, str):
                return _err('#VALUE!')
            numbers.append(v)
    n = len(numbers)
    if func == 'SUM':
        return sum(numbers)  # int 0 if empty, but sum returns... 
```

sum([]) = 0 (int). Good. But sum of one number returns that number — int stays int, float stays float. Good.

```python
    if func == 'MIN':
        return min(numbers) if n else 0
    if func == 'MAX':
        return max(numbers) if n else 0
    # AVG
    if n == 0:
        return _err('#DIV/0!')
    return sum(numbers) / n
```

Hmm — wait: number could be bool? No bools (no boolean literals). int is fine.

Now — internal __init__ and set / get / get_raw / validation.

Now cycle handling for `get`: what does target look like... Also one more subtlety — "A cell whose formula refers to an error cell gets that error." — propagation via _eval_node 'cell' → values[cell] which is _Error → binop/cell → returns error. But note: formula `=A1` (bare cell reference) where A1 is error → formula returns that error value. get → "#CYCLE!" etc. Good.

But hmm — "A cell referring directly to an error cell gets that error" — and text cells: formula `=A1` where A1 text → returns text "#VALUE!" string?? Wait: values[A1] is a str "hello" or "#VALUE!"-looking string. Then get → "hello". And A1 as text "#VALUE!" — get → "#VALUE!" — that's the text. Right per note.

But hmm — wait, actually, there's a subtle distinction. If formula `=A1` references an ERROR cell → error propagates as _Error. If A1 is a text cell with content "#VALUE!" → the formula returns the string "#VALUE!" — a TEXT value. But then get returns "#VALUE!" — indistinguishable to the caller from a real error! That's inherent — the note confirms that's intended ("a text cell whose content happens to look like an error is just text").

Now the cell value for the target: if the target cell is in the reachable set — yes (we start DFS with target).

The gather loop: `_deps(cell)` parses formula each time or uses cache. Let me implement `_parse_ast(cell, raw)`:

```python
    def _parse_ast(self, cell, raw):
        cached = self._ast_cache.get(cell)
        if cached is not None and cached[0] == raw:
            return cached[1]
        try:
            tree = self._formula_tree(raw)
        except _FormulaError:
            tree = None
        self._ast_cache[cell] = (raw, tree)
        return tree
```

Where _formula_tree strips "=" and parses.

Actually simpler: `_formula_tree(raw)`:

```python
    @staticmethod
    def _formula_tree(raw):
        s = raw[1:] if raw.startswith("=") else raw
        parser = _Parser(s)
        return parser.parse_formula()
```

Raises _FormulaError on failure → mapped to None.

`_deps(cell)`:

```python
    def _deps(self, cell):
        raw = self._raw.get(cell)
        if not raw or not raw.startswith("="):
            return ()
        tree = self._parse_ast(cell, raw)
        if tree is None:
            return ()
        return tuple(set(self._collect_cells(tree)))
```

`_collect_cells(tree)` yields canonical uppercase cell names (the parser canonicalizes). Note: range cells generated by _range_cells should be canonical.

```python
    def _collect_cells(self, node):
        kind = node[0]
        if kind == 'cell':
            yield node[1]
        elif kind == 'binop':
            yield from self._collect_cells(node[2])
            yield from self._collect_cells(node[3])
        elif kind == 'unop':
            yield from self._collect_cells(node[2])
        elif kind == 'call':
            for arg in node[2]:
                a0 = arg[0]
                if a0 == 'range':
                    yield from self._range_cells(arg[1], arg[2])
                else:
                    yield from self._collect_cells(arg[1])
```

`_range_cells(c1, c2)`:

```python
    def _range_cells(self, c1, c2):
        col1, row1 = _cell_parts(c1)
        col2, row2 = _cell_parts(c2)
        for row in range(min(row1, row2), max(row1, row2) + 1):
            for col in range(min(col1, col2), max(col1, col2) + 1):
                yield _col_to_name(col) + str(row)
```

Now _compute_values:

```python
    def _compute_values(self, target):
        # gather
        seen = {}
        stack = [target]
        while stack:
            c = stack.pop()
            if c in seen:
                continue
            seen[c] = 1
            for d in self._deps(c):
                if d not in seen:
                    stack.append(d)
        # build Kahn
        cells = list(seen)
        deps = {}
        rev = {}
        for c in cells:
            d = set(self._deps(c))
            deps[c] = d
            for x in d:
                rev.setdefault(x, []).append(c)
        remaining = {c: len(d) for c, d in deps.items()}
        q = deque([c for c in cells if remaining[c] == 0])
        order = []
        while q:
            c = q.popleft()
            order.append(c)
            for rc in rev.get(c, ()):
                remaining[rc] -= 1
                if remaining[rc] == 0:
                    q.append(rc)
        processed = set(order)
        values = {}
        for c in order:
            values[c] = self._eval_cell(c, values)
        for c in cells:
            if c not in processed:
                values[c] = _err('#CYCLE!')
        return values
```

Wait — a problem: `_deps(c)` is called twice per cell (once in gather, once in Kahn setup) — minor inefficiency; fine. Also note the gather: `seen` set; deps often computed twice. Fine.

Hmm — deps of cells could include cells NOT reachable? All deps are added to seen when popped (in gather). Wait — gather loop pushes deps; but when a dep is pushed and later popped, it's added to seen. But a cell's deps could include cells pushed... yes all deps get added via the gather loop (they get pushed by their source and eventually popped). Correct.

Actually hold on — gather loop marks c as seen when popped. Suppose root target: popped, added to seen, pushes all direct deps. Each dep popped later → added to seen. So seen = closure. Correct. Kahn setup iterates over seen and deps(c). Fine.

But there's an inefficiency: deps(c) computed twice — each _deps does set(tuple(...)) — fine.

Also `_eval_cell(cell, values)` for non-formula cells — classify (no deps). Processed cells in order — non-formula cells in queue initially (remaining=0) — fine.

Now — values: For non-formula cells, classify. For formula cells — eval. For cycle cells — #CYCLE!.

Edge: A cell in seen with a formula that parses but references nothing → initially queued. Good.

Now getting target value outside Kahn processed set: all cells get values; target always in seen; so values[target] exists. Good.

Now `_eval_cell` — one issue: for processed cells, the deps are all processed (Kahn order) so all refs in AST have values. Unprocessed cells → #CYCLE!. But wait — cycle cells aren't necessarily visited in eval order... They're set to #CYCLE! after the loop. Good.

One subtle issue: a processed cell's formula references a cycle cell? That would mean its dep is the cycle cell — then it's unprocessed! Contradiction — processed cells never reference unprocessed cells. Correct: processed cells have all deps processed inductively.

But — hmm wait, one edge case in Kahn: the `rev` map includes edges from cycle cells (dep → rc). A cycle cell rc gets decremented only when its dep processed; its deps are in the cycle — never processed → remaining stays > 0 → unprocessed. Its dependents: remaining decremented only when dep processed — cycle deps processed? No. So dependents remain with remaining > 0 → unprocessed. Good.

Now get():

```python
    def get(self, cell):
        name = self._validate_cell(cell)
        if name in self._value_cache:
            return self._convert(self._value_cache[name])
        values = self._compute_values(name)
        self._value_cache.update(values)
        return self._convert(values[name])

    def get_raw(self, cell):
        name = self._validate_cell(cell)
        return self._raw.get(name, "")
```

Hmm — populating cache with the full `values` dict from _compute_values: good for repeated gets. 

set:

```python
    def set(self, cell, value):
        name = self._validate_cell(cell)
        if not isinstance(value, str):
            value = str(value)
        if self._raw.get(name) == value:
            # no effective change; skip cache clear — safe because values unchanged
            hmm wait, "" might equal self._raw.get(name) missing? self._raw.get(name) defaults None. If never set and value ""? self._raw.get(name) == "" is False (None) — so "" would... 
```

Let me handle: if raw unchanged → skip. Use `self._raw.get(name, "")`. If equal (both ""), skip. Else update + clear caches. Note value = "" (clear) → raw "" → get → None. get_raw → "". Good.

And AST cache: after set, only the changed cell's AST cache is invalidated; other cells' caches remain — their ASTs depend only on their own raw, which didn't change. Good.

Also should `set` validate value type strictly? The spec says value is str. If someone passes int 5 → str(5) = "5" → int 5. I think coercing is friendly. Fine.

_validate_cell:

```python
    @staticmethod
    def _validate_cell(name):
        if not isinstance(name, str):
            raise ValueError("invalid cell name: %r" % (name,))
        m = _VALID_NAME_RE.match(name)
        if not m:
            raise ValueError("invalid cell name: %r" % (name,))
        digits = m.group(2)
        if digits[0] == '0':
            raise ValueError("invalid cell name: %r" % (name,))
        return name.upper()
```

Hmm — should the whole uppercase normalize happen for formula cell refs? In parser, yes.

Note — `String.upper()` — hmm for a string like "a1" → "A1". Good.

Now the top-level get: "computed value: int, float, str, or None". Errors returned as strings. So `get("A1")` where A1 computes to #ERROR! → str "#ERROR!". Good.

Let me double check `_eval_cell` returns value with convert... `_convert` inside get. Note values dict in _compute_values stores _Error instances — converting each repeatedly in get (cache stores raw internal; get converts). Cache could store converted values instead... Simpler: store internal, convert in get.

Actually let me have _compute_values return internal values; in get:

```python
        if name in self._value_cache:
            return self._convert(self._value_cache[name])
        values = self._compute_values(name)
        self._value_cache.update(values)
        return self._convert(values[name])
```

_convert:

```python
    @staticmethod
    def _convert(v):
        if isinstance(v, _Error):
            return v.code
        return v
```

Now — also `set` clearing cache hides stale... right.

One more consideration — formulas referencing text cells: the value stored in `values` for a text cell is the str. In `_eval_node` 'cell' → returns str; binop coerces → #VALUE!. In unop coerce → #VALUE!. In range iteration → text → skip. In expression args → str → #VALUE!. Good.

Now — think about precision: int + float → float; e.g., 1 + 2.5 = 3.5. int*int=int: 3*2=6. Division: 6/3=2.0. 

Now, do we need to handle formulas that reference cells beyond ZZ100? No bounds — "ZZ100" is example, but no max given. Cells can be any letters+digits. Cell name "AAA1000"? Valid (letters AA A... regex allows). Fine.

Now let me think about the "512 cells repeated gets" scenario again: after one set, get() each cell once: first get O(n), subsequent O(1). "repeated gets after one change" — yes.

What if get is called on a never-set cell: raw "" → None quickly. Good.

Now — performance of `self._raw` as dict. Fine.

Let me also double check the `_tokenize` numeric handling. Let me rewrite it cleanly:

```python
def _tokenize(s):
    toks = []
    i = 0
    n = len(s)
    while i < n:
        c = s[i]
        if c.isspace():
            i += 1
            continue
        if '0' <= c <= '9':
            j = i
            while j < n and '0' <= s[j] <= '9':
                j += 1
            if j < n and s[j] == '.':
                k = j + 1
                if k >= n or not ('0' <= s[k] <= '9'):
                    raise _FormulaError("invalid number")
                while k < n and '0' <= s[k] <= '9':
                    k += 1
                text = s[i:k]
                value = float(text)
                i = k
            else:
                text = s[i:j]
                value = int(text)
                i = j
            toks.append(('num', value))
            continue
        ...
```

Hmm wait: "3." → j points to '.', k = j+1; if k>=n or s[k] not digit → raise. Good ("3." invalid). "3.5" → value 3.5 float. "3.5.6" → after "3.5", next char "." → tokenizer: '.' not digit, not alpha, not in "+-*/(),:" → raise → #ERROR!. Good.

Also int-vs-float: "3" → int. "3.0" → float 3.0. "3.5" → float.

Now note about NUMBER in formulas: does the grammar allow numbers like "03"? `digits` — yes. int("03") = 3. Fine.

Now let me double-check current code for `_Parser.parse_formula` — after parseExpr, raise if i < len(toks). Good.

What about formula `=0/0` → 0/0 → binop / → 0 coerce 0 → #DIV/0!. Good.

Now validate: is `MIN(1)/2` valid? Primary cell... no, call is in primary. expr = term... wait "MIN(1)" — primary name MIN → call with [num 1] → returns 1. Then /2 → 0.5. Good.

Note SUB-expression in function arg: `SUM(A1+B2)` — arg: peek cell A1 + next... wait next token after A1 is '+' not ':' → parse expr → A1+B2. Good. parse_arg returns ('expr', tree). 

Range in arg with spaces: `SUM(A1 : A2)` — tokens: cell, op ':', cell → works. Good.

`SUM( A1:A2 )` → same. Good.

Now — RANGE with same cell: `SUM(A1:A1)` — rect 1 cell. Good.

Argument single cell as range: `SUM(A1:A2)` — range only (not expression). Good.

Now think about get_raw when formula invalid... get_raw returns raw string regardless — `self._raw.get(name, "")`. Good.

Validation errors: spec says "set, get and get_raw raise ValueError for an invalid name". In set+get+get_raw — we call _validate_cell in all three. Good.

Now — potential pitfall: `str.upper()` on cell that's e.g. "a1"→"A1". Good.

Let me now also consider: value string passed to set could be gigantic? Fine.

One more: `self._raw` stores formula strings; `set` with value starting with "=" → formula. With value "" → cleared. With text "=x"? formula "=x"→ parse error → #ERROR!. Wait, "=x" → s = "x" → tokenizer letter 'x' → name "X" → unknown function → #ERROR!. Good.

Now the caching subtlety — get(cell) with internal cache values; after set(other_cell), cache cleared. Good.

Wait — actually — hmm, one more subtle thing about invalidating AST cache in set: `self._ast_cache.pop(name, None)` — for the changed cell. Good. But `set` to "" — same. Good.

Now — think again about the Kahn correctness for a subtle case: cycle where one cell in cycle is referenced only via a range. E.g., A1 = "=SUM(B2:C2)", B2 = "=A1"? deps(A1) = {B2?, C2... wait range B2:C2 — columns B(2), C(3), row 2 → B2, C2}. deps(B2) = {A1}. deps(C2) = {}.

Kahn: remaining(A1) = 2, remaining(B2) = 1, remaining(C2) = 0. Queue initially [C2]. Process C2 → no dependents → C2 done. remaining(

## content


