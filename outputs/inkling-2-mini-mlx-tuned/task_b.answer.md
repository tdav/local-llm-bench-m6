# task_b

## reasoning

We need answer with complete module one python code block. Need design carefully.

Need implement parser and evaluator with memoization per get batch? Requirement get always current. Need support 5000 chain without recursion limit, get fast. Use iterative evaluation maybe with explicit stack or memoized DFS with increased limit? Need well under second total repeated gets after one change. We can maintain cache invalidation on set/clear; get computes recursively but 5000 deep recursion limit risk. Use iterative with explicit stack and memo dict.

Approach: store raw values in dict normalized cell names. set: parse cell name; validate. raw "" clears. confirm.

A cell value classification: if raw == "": None. elif raw startswith '=': formula stored raw formula string; computed lazily. else number/text.

Evaluation: recursive evaluation with explicit stack? Need detect cycles and memo. Simplest: function _eval(cell, stack, memo, visiting). But recursion depth issues. Implement iterative using stack-based DFS.

Alternatively set recursionlimit(10000+) but environment may be constrained; requirement explicitly no recursion limit. Explicit stack.

Design evaluation with memo map for one get call? But errors propagate and cycles. We can compute with memo.

Need ensure #CYCLE semantics: every cell in cycle and every cell depending on cycle is #CYCLE. Standard iterative evaluation with cycle detection:

For a requested cell, evaluate with memo (shared for the get call and maybe persist cache with version). Use recursion-free approach:

Option: compute all needed cells via fixpoint? Simpler: dependency-based evaluation using memoized DFS iterative with states.

Let's implement DFS with explicit stack:

states: WHITE, GRAY (in progress), BLACK (done). For requested cell:
We can do a loop:
```
def get(cell):
    name = normalize(cell)
    memo = {}
    return _eval_iter(name, memo)
```
Iterative DFS with cycle detection:

```
def _eval_iter(root, memo):
    # need evaluate root; dependencies evaluated on demand
    stack = [(root, False)]  # (cell, processed)
    color = {}
    while stack:
        cell, processed = stack.pop()
        if processed:
            continue
        ...
```
Messy with cycles. Alternative implement recursion with sys.setrecursionlimit to e.g. 100000? But requirement says "without hitting Python's recursion limit" meaning should not rely on recursion. Better iterative.

Approach: iterative topological evaluation. Build dependency graph on demand. Since chain 5000, iterative fine.

Simplest robust: use recursive helper but with increased limit? Risk. Let's do explicit stack with states.

DFS iterative pattern:

```
def _evaluate(root):
    memo = {}  # cell -> value (computed), also errors strings
    # state: 0=not visited,1=visiting,2=done
    state = {}
    stack = [(root,0)]  # but we need maintain call stack of frames to resume
```
Let's design frames list:

```
def _eval(cell, memo):
    # iterative Kahn-ish? 
```
Alternative: since cells only reference cells in formulas, dependency graph needed. Compute value by repeatedly evaluating with memoized memo and "in_progress" set, using explicit recursion emulation.

Frame-based DFS:

```
def _eval_iter(root, memo):
    frame_stack = [(root, 0)]  # (cell, child_index state) -- too complex.
```
Simpler known algorithm: compute with memo and path set; when encountering a cell currently on path, return #CYCLE! for that cell and mark path cells? Need ensure cycle cells and dependents get #CYCLE!.

We can do:

```
def _get(cell, memo, stack_path):
    ...
```
Still recursive.

Iterative approach with explicit stack using post-order traversal:

Frames: each frame is [cell, deps, next_index]. Start: push frame for root. While stack: frame = stack[-1]; if frame.next == 0: look up cell raw; if raw empty -> value None, but need process. Else if formula: parse to AST (cache AST per cell value?); dependencies = cells referenced in AST. Set frame deps = dependencies; frame.next = 0; state[cell]=visiting. Then: if next < len(deps): dep = deps[next]; next++; evaluate dep: recursively via pushing frame onto stack; if a dep is in current path -> need handle cycle.

Better approach: use an explicit evaluator over AST post-order with memo and cycle detection marking.

Known iterative algorithm:

```
def evaluate(root):
    memo = {}  # cell -> value
    in_stack = set()
    # stack of cells to compute, plus tracking
    stack = [root]
    # We need to compute dependencies first.
```
Cycle handling: Use topological order via memoized DFS implemented with explicit stack and a `visiting` set. If we attempt to evaluate a cell that's in `visiting`, then it's a cycle: we set result for all cells in current path to #CYCLE!? Requirement: every cell in a cycle and every cell depending on a cell in cycle returns #CYCLE. So when we detect a cycle, all cells from cycle start to root? Not necessarily root — if requested cell is outside cycle but depends on a cycle, it should return #CYCLE too.

Standard approach:

```
def _eval(cell):
    # memo contains sentinel in-progress
```
Could do recursion but convert to iterative using trampolines. Honestly, recursion with sys.setrecursionlimit(100000) is simplest, and chain 5000 fits. But requirement says "without hitting Python's recursion limit". They may test with 5000 and crash. Increasing recursion limit to e.g. 10000 is fine? They explicitly say must work "without hitting Python's recursion limit". Safest: implement iterative.

Iterative DFS with explicit stack, returning values via stack:

```
def _eval_iter(root, memo):
    # memo: dict cell -> computed value
    # visiting set
    visiting = set()
    stack = [(root, iter-ish)]
```
Let's write explicit:

```
def _eval_iter(root):
    memo = {}
    path = []          # list of cells in current evaluation path (for cycle detection)
    path_set = set()
    stack = [root]

    while stack:
        cell = stack.pop()
        if cell in memo:
            continue
        if cell in path_set:
            # cycle: mark all cells in path that are reachable cycle? 
```
Hmm, need post-processing for dependencies.

Alternative: depth-first with explicit stack of frames:

```
def _eval_iter(root, memo):
    frames = [{'cell': root, 'deps': None, 'idx': 0}]
    state = {}  # cell -> 'visiting'|'done'
    state[root] = 'visiting'
    while frames:
        frame = frames[-1]
        cell = frame['cell']
        if frame['deps'] is None:
            raw = storage[cell]...
            if raw empty: memo[cell] = None; frames.pop(); state[cell]='done'; continue
            if formula:
                ast = parse(raw[1:])
                if ast is None (syntax error): memo[cell] = '#ERROR!'; frames.pop(); continue
                # collect referenced cells
                deps = ast.dependency_cells()
                frame['deps'] = deps
                frame['idx'] = 0
                continue
            else: memo[cell] = parsed_value; frames.pop(); continue
        if frame['idx'] < len(frame['deps']):
            dep = frame['deps'][frame['idx']]
            frame['idx'] += 1
            if dep in memo:
                continue
            if state.get(dep) == 'visiting':
                # cycle: mark... 
                # Need to unwind all path frames and mark cycle cells as #CYCLE!
                # Find all cells in the current stack path that are in the cycle.
```
On cycle detection, we want to mark the cycle cells and everything up to root as #CYCLE!. Since all frames currently on the stack are cells in the dependency path from root down, the cycle consists of some subset of these frames (the cycle start onward). Approach: mark every frame cell as #CYCLE! and store memo for each; then pop all frames. Any cell in path depending on cycle gets #CYCLE. For simplest: when dep is visiting (i.e., currently in stack), identify position of dep in stack frames; all frames from that position to end get memo '#CYCLE!'? A cycle is a loop dep -> ... -> dep. The path from root to dep includes dep itself (the frame of dep exists). Cells in frames after dep's frame (i.e., deeper, i.e., above in stack after its frame position... let's think stack order: stack bottom = root frame, top = current. frames list index 0 = root. dep was found visiting means dep frame exists somewhere in frames (not processed yet). All frames with index >= dep_index are in the cycle path? Actually dep is the cell we're currently evaluating when needing dep. frames stack: root ... dep ... current. The path from dep down to current, plus current, plus dep frame itself, forms a cycle? dep = dep's cell appears in deps of current... The dependency chain: root -> ... -> dep -> ... -> something -> dep. dep appears in deps of top-level cell? Frame of dep is in the middle; we're expanding current cell's deps; dep equals dep cell which is currently visiting; the chain from dep's frame to current frame: frames[dep_idx:] correspond to dep and transitive cells between dep and current. These form the cycle dep -> (its deps...) -> current -> dep? Hmm current evaluating whose dep is dep. The chain from dep down: dep's evaluation triggered the frames below it. Yes each frame's evaluation triggered next frame. So frames[dep_idx:] forms the path dep -> ... -> current. Since current depends on dep, dep -> ... -> current -> dep: cycle. Marking memo[cell] = '#CYCLE!' for all frames in stack (0:) is safe: root through current all depend on cycle. Then pop all frames, and... but we need to continue with outer pending frames? If cycle detection happens while evaluating deep, the outermost frame in the current "cycle stack" is the root — we don't want to just pop all frames and discard the whole computation because dep might be visited in a different branch? Let's think: path from root to current: root -> ... -> current. dep is somewhere in this path. When we detect dep visiting, the entire path root..current is on the evaluation stack. All these cells depend on the cycle. The correct result for root: #CYCLE!. Everything outer (none, since root is bottom frame) — there are no frames below root. So pop all frames and return memo[root]. But wait: what if root isn't part of path? Root is bottom, always in path. So fine: cycle always includes root? Root is in path always. Any cycle found on the path means root depends on cycle (path from root through current back to dep which is on path...). Actually if dep is in path and current depends on dep, then dep -> ... -> current -> dep cycle exists and root -> ... -> dep so root depends on cycle. So yes, mark all frames in stack to #CYCLE!, then done, return #CYCLE!.

But careful: after cycle, if later we evaluate another root (a single get per call), memo is per-call anyway.

Now, normal (non-cycle) processing: after all deps evaluated (idx == len(deps)), compute value from AST: need to evaluate AST using memo of dep values. Then memo[cell] = value; state[cell]='done'; pop frame.

Value function needs to access dep values for nodes. AST nodes reference cells; we need values at eval time. Simpler: AST node has cell references; evaluation function `_eval_ast(node, memo)` that looks up memo cells. Since deps were evaluated before (all deps in memo), we can evaluate AST from memo.

AST parsing: parse formula from string after '='. Grammar:

```
formula := expr
expr := term (("+"|"-") term)*
term := unary (("*"|"/") unary)*
unary := "-" unary | "+" unary | primary
primary := NUMBER | CELL | FUNC "(" [arg ("," arg)*] ")" | "(" expr ")"
```
arg := RANGE | expr. RANGE := CELL ":" CELL only as argument. Ambiguity: in primary position, CELL followed by ":"? We need to handle range only in function argument. Approach: parser for arguments: parse optional RANGE by checking pattern CELL ':' CELL. We can parse arg as: if token CELL followed by ':', parse range. Else parse expr. But expr starting with cell is fine; e.g. `SUM(A1,A2)` — parse CELL then expect ',' or ')'. So:

```
def parse_arg():
    if peek is CELL and peek2 is ':':
        range = (cell, cell)
        advance 3
        return Range(cell1,cell2)
    return parse_expr()
```
Wait, but a range might appear where expr allowed? Spec says range only allowed as function argument; using it elsewhere is #ERROR!. If we only accept range in arg position, other contexts raise error → #ERROR!. Good.

Functions: SUM, MIN, MAX, AVG. Arguments: each arg is range or expr. Evaluation:

- For expr arg: evaluate expression → value (number/None? None?). Expression arithmetic evaluating None? Let's define value semantics:

"Value of a referenced cell inside arithmetic: number → itself; empty (None) → 0; text → error #VALUE!; error → that error."

So in arithmetic, cells evaluate to their computed values; None treated as 0, text errors #VALUE!, error propagates.

AST eval: expressions evaluated through functions with value = number|None? Let's define internal values: int/float, str (text error or text?), error strings. Need distinguish error strings from text. Errors are exact strings like '#VALUE!'. A text cell can hold "#VALUE!" text — must not be confused with error. So internal representation: use tuple or wrapper? Options: internally represent errors with a special sentinel type. Use a small class or a tuple ('#VALUE!')? Let's use a special marker class `_Err(str)`? Simpler: represent error values as a wrapper `Error(str)` with .code. Then text stays plain str. Cell computed value: number|float|str|None, where str means text. When formula reduces to error, return the error string as the computed value (per API, get returns error strings). Internally wrapper to distinguish.

Number formatting: value from get: int/float/str/None or error string.

Parsing numbers in formula and values:
- "#" cell parse: NUMBER token via regex digits ['.' digits].

Formulas: `=1+2*3` etc. Cell refs case-insensitive; normalize to uppercase.

Parsing errors → #ERROR!. Unknown function → #ERROR!. Wrong syntax → #ERROR!.

Also invalid cell name in formula → #ERROR! (since we parse formula and it references cell names; invalid cell name... Actually formulas' cell refs come from tokenizing regex; invalid names like "1A" can't parse as CELL so syntax error → #ERROR!. Cell name in formula that's invalid can't exist in formula text? A formula "=A1B" : token A1B — regex `[A-Za-z]+[0-9]+` would match "A1B"? "A1B" = letters "A", digits "1", then "B" trailing. Regex `[A-Za-z]+[0-9]+` matches "A1", leaving "B" trailing → trailing garbage → #ERROR!. Good. What about cell name `A1` vs row with leading zero "A01" in formula? Tokenization regex digits["0-9"]+ allows "01"? Should reject rows with leading zeros: A01 invalid → whole formula #ERROR!? The spec: "#ERROR! the formula cannot be parsed ... invalid cell name". So parser should validate cell name as it scans; invalid → error. We'll validate token regex `[A-Za-z]+(0|[1-9][0-9]*)`... but must reject row "0"? Cell names row ≥ 1. Use regex `[A-Za-z]+[1-9][0-9]*`. Then "A01": letters "A", "0"? regex requires first digit nonzero, so matches "A"? It requires at least one digit; regex `[A-Za-z]+[1-9][0-9]*` on "A01": matches "A0"? No, [1-9] can't match 0, so match would be just letters "A" then require digit — fail. So parse error → #ERROR!. Good. But note cell refs in formula: if token is "A1B" the regex matches "A1" then trailing "B" → unmatched garbage → #ERROR!. Good.

Raw cell name in set/get: validate with function `_parse_cell(name)` raising ValueError if invalid, normalizing to uppercase. Rule: one or more letters A-Z then row number ≥1 without leading zeros. Regex `^[A-Za-z]+[1-9][0-9]*$`.

Values: text parsing: s = value.strip(); if matches optional - followed by digits: int. Else float(s) succeeds and finite: float. Else text original string unchanged. Note int parse regex: optional '-' followed by digits: `^-?[0-9]+$`. "-" alone → text. "-0" → int 0? "-0" matches optional - and digits → int("-0")=0. Fine. "0.5" → float. "1e3" → 1000.0. "2.5" 2.5. "  " → strip → "" empty → clears cell! Wait, empty string value clears the cell — that's based on value passed, not strip. " " (spaces) is a non-empty string? Spec: `""` clears the cell. "" then s = strip → empty; does that count as clear? "A string starting with = is formula. Otherwise, let s = value.strip(). If s matches ..." For value "   " it's not "" so not cleared. s = "" after strip; "" doesn't match int or float; so value is the original string "   " as text. Hmm, original unchanged → "   ". OK.

Float parse: use float(s) try/except ValueError; check math.isfinite. Note float("1e3") works. float("nan") gives nan, but result must be finite so nan → then text? Spec: "Else if float(s) succeeds and the result is finite, the value is that float." So "nan" → text "nan". "inf" → text. "Infinity" similar. Good. Note float(" ") raises → but s is stripped so not empty.

Formula stored: raw string starting with '='. get_raw returns exactly the string last passed to set, "" if never set.

Formula computation:

Internal value representation:
- number: int/float
- text: str
- None: empty
- error: wrapper with code. Let's use `Error` class? Could use `str` subclass? Simpler wrapper: `_Err(code)`. But get returns error as plain string. Convert at top level.

Eval AST nodes:
- Num(value) — int/float
- Cell(name)
- Unary(op, node)
- Binary(op, left, right)
- Func(name, args) where args are either Range or Expr node.

Eval function:

```
def _eval_ast(node, memo):
    if Num: return value
    if Cell:
        v = memo[node.cell]  (already computed)
        if error -> error
        if text -> _Err('#VALUE!')
        if None -> 0
        return v
    if Unary: v = eval(child); if err return err; if text → error? Text in arithmetic → #VALUE!. unary minus on text → #VALUE!.
    if Binary: eval left, right; propagate errors; text → #VALUE!; arithmetic per op: + - * /. ints stay int, else float. division by zero → _Err('#DIV/0!').
    if Func:
      for each arg: evaluate; errors propagate ("operands ... evaluated left to right; first error encountered is the result").
      for range arg: evaluate cells in rectangle; gather numbers; if any cell is error -> that error; empty/text ignored. If error in range: "if a cell in the range holds an error, the function returns that error".
      For range: error propagation "first error"? evaluates left to right; collect in scan order top-left to bottom-right; first error wins.
      For expr arg: evaluate expression value; if error return it; if text? Hmm — "An expression argument is evaluated normally (so a direct reference to a text cell gives #VALUE!)". So a text value from expr arg → #VALUE! error? Direct reference to text cell → #VALUE!. So if expression evaluates to text, error #VALUE!. Else number (None treated as?). Expression arg evaluating to None? An expression can't return None: arithmetic on empty cell gives 0. Unary minus on empty → 0. Numbers fine. Text → #VALUE!.
      For SUM: total = 0; sum of numbers from ranges and expression args. If expression arg is number add; if text → #VALUE!.
```
Wait: are expression args that are text → error #VALUE! at argument evaluation, meaning SUM(A1) where A1 text → #VALUE!? Yes, per text-in-arithmetic semantics.

MIN/MAX of nothing → 0. AVG: if no numbers → #DIV/0!. SUM of nothing → 0. AVG mean of numbers including expression args.

Range cell iteration order for errors: "if a cell in the range holds an error, the function returns that error" — first encountered presumably in evaluation order. Spec: operands evaluated left to right; first error encountered is result. Ranges: evaluate cells left to right? Range is one argument, cells inside evaluated in range order. We'll iterate row-major (top-left to bottom-right).

Error propagation in binary: left first then right; first error wins. If left error return it. If right error return it.

Cycle behavior: memo[cell] = '#CYCLE!' for cycle cells and dependents.

Also formula referencing error cell: gets that error (propagation via Cell node: if error wrapper return it).

get for a cell never set: None. get_raw returns "" if never set or cleared.

Need caching between gets? "get on any cell in such a chain must be fast (well under a second total for repeated gets after one change)". If each get recomputes whole chain of 5000 cells, that's O(n) per get, maybe fine for "repeated gets"? Could be 5000 cells × several gets — likely still fast enough in Python but parsing formulas each time could be slowish but fine: 5000 gets × ~50µs? Each get evaluates chain of length up to 5000 with parsing each cell; parsing takes maybe 30-100µs each — 5000 × 100µs = 0.5s per get, too slow for repeated gets. Better: cache computed values per cell with invalidation on set. When cell changes, invalidate cells that depend on it (need reverse dependency tracking). Simpler: maintain memo cache and a version/dependencies; on set, recompute? Could maintain full dependency index.

Simpler approach that satisfies "repeated gets fast": cache AST per raw cell (raw → AST object). Also maintain cache of computed values with dependency tracking: keep `cache` dict cell -> value and `deps` dict cell -> set of cells it depends on. On get, check if cache is valid by verifying deps' values unchanged — recursive check O(chain) each get. Hmm.

Alternative: maintain reverse dependency map: cell -> set of dependent cells. On set(cell), propagate invalidation to all dependents, then compute requested cell. For 5000 chain, invalidation propagates along chain O(n) per change — that's fine ("changing ... reflected in every cell that depends on it"). Then get on a cell: if cached, return; else compute. Compute with explicit DFS from that cell with memo but only recompute uncached cells.

Simplest robust approach: keep memo cache across gets, and track `version` per cell? Let's do:

State: `_raw` dict normalized cell -> string. `_cache` dict cell -> computed value (internal wrapper? store internal raw values: number/text/None/_Err). `_deps` dict cell -> set of dependency cells (direct deps). `_reverse` dict cell -> set of cells that directly depend on it.

On set(cell, value): normalize; validate. Under the hood: store raw. If value == "" → raw "". Else compute value classification? For caching, on set we can delete cache/deps/... for the cell and all reverse-dependent cells. Invalidate all transitive dependents of cell (walk reverse deps). That's O(chain) per set — fine.

Then get(cell): compute recursively (iteratively) filling cache. Recursion depth issue again — use explicit iterative memo evaluation with cycle detection. Since cache exists, _eval only computes uncached cells.

Cycle handling with cache: when a cycle is detected and we mark cycle cells as #CYCLE! in memo/cache, later get on one of those cells returns cached #CYCLE! — fine. But when cell set changes, later invalidation clears cycle cells? Invalidation must clear cache for all transitive dependents. Cycle cells: reverse dependency sets include cycle members. Marking them #CYCLE in cache doesn't currently affect reverse dep structures. On invalidate, we clear cache and deps and reverse. Need reverse to be maintained when computing.

Dep structures: when computing cell's value, we set `_deps[cell] = set(dep cells)`, and update `_reverse[dep].add(cell)` for each dep; also remove stale reverse links for cell? On invalidation, before recompute we remove cell's old reverse links: for each old dep, remove cell from _reverse[dep]. Then delete _cache[cell].

_invalidate(cell): BFS via reverse:
```
stack=[cell]; seen=set()
while stack:
    c = stack.pop()
    if c in seen: continue
    seen.add(c)
    for dep_parent in _reverse.get(c, ()): stack.append(parent)
    # clear this cell's cache/deps
    _clear_cell(c)
```
where _clear_cell removes reverse links from c's old deps and deletes cache/deps.

But invalidation also must clear cycle cells: e.g., after change, a cycle may be broken; dependents of cycle cells should recompute. Since cycle cells are still in reverse map (they are dependents of each other), reverse includes them. Good — reverse structure remains even if cell now #CYCLE!.

Note a cell in a cycle: deps recorded from its formula AST; reverse includes its deps. Good.

Now evaluation:

```
def _evaluate(cell):
    raw = self._raw.get(cell, '')
    if raw == '': return None (cache None)
    if cache has cell: return cache[cell]
    if formula:
        ast = self._get_ast(cell, raw)  # cache AST by raw? store self._ast_cache[cell]= (raw, ast)
        deps = ast.dependency_cells() if ast else set()
        # evaluate deps recursively
        ...
```
Need recursion! Cell references cells within AST; evaluating AST requires dep values. Use iterative evaluator as planned. Let's structure:

```
def get(self, cell):
    cn = normalize(cell)
    self._ensure(cn)
    return self._to_public(self._cache[cn])
```
_ensure does iterative DFS starting at cn, using stack frames; memoizes into self._cache and sets deps/reverse.

Implementation of _ensure with explicit stack and cycle detection as earlier:

```
def _ensure(self, root):
    if root in self._cache: return
    frames = [{'cell': root, 'deps': None, 'idx': 0}]
    # state: visiting set implicitly via frames; but also other cells in stack
    in_path = {root}
    while frames:
        top = frames[-1]
        cell = top['cell']
        if top['deps'] is None:
            raw = self._raw.get(cell, '')
            if raw == '':
                self._set_cache(cell, None, set())
                frames.pop(); continue
            if raw.startswith('='):
                ast = parse(raw)
                if ast is None:
                    self._set_cache(cell, _Err('#ERROR!'), set())
                    frames.pop(); continue
                deps = ast.dependency_cells()
                top['deps'] = deps
                top['idx'] = 0
                continue
            else:
                self._set_cache(cell, parse_plain(raw), set())
                frames.pop(); continue
        # deps processed
        if top['idx'] < len(top['deps']):
            dep = top['deps'][top['idx']]
            top['idx'] += 1
            if dep in self._cache:
                continue
            if dep in in_path:
                # cycle detected: mark all frames as #CYCLE!
                for fr in frames:
                    c = fr['cell']
                    if c != dep? mark all as #CYCLE
                    self._set_cache(c, _Err('#CYCLE!'), None?)  # keep deps? 
                # hmm need set deps properly
                frames.clear(); return
            # push new frame for dep
            frames.append({'cell': dep, 'deps': None, 'idx': 0})
            in_path.add(dep)
            continue
        # all deps processed: compute value from AST
        ast = topo? need raw for the cell.
```
Need to keep frame's AST and raw. Store in frame: {'cell', 'raw', 'ast', 'deps', 'idx'}. Also the cycle detection: dep in in_path. We must mark every cell in frames as #CYCLE! and return. But their deps? During cycle detection, those cells were never fully evaluated (their deps not all done — deps unset or partially processed). Marking #CYCLE! and setting deps should still record the deps so reverse tracking is correct for future invalidation. We should set deps to the set of dependency cells of the formula (or empty) even if #CYCLE!. The AST deps: should we set deps to the AST's dependency cells? Yes — for invalidation correctness, a #CYCLE cell must depend on its raw deps. Also note: for a #CYCLE! cell, its deps' evaluation may not have happened; but caching #CYCLE! is terminal for this get — later invalidation will clear it.

But caution: marking #CYCLE! for all frames. Frames pointer includes current top cell being computed. All cells on path get #CYCLE!. Correct.

Also need to be careful: after cycle marking, we should not set state in_path. Just pop/clear stack, keep root? Actually root is frames[0]; its cell is root. We mark all frames including root. Return.

If dep is cached, continue (no frame). If dep is in in_path → cycle. Also any dep already in self._cache handled. Else push frame. But careful about stack memory for 5000-deep chain — fine.

After all deps processed, compute AST value:
```
raw = frame['raw']; ast = frame['ast']
value = self._eval_ast(ast)  # reads self._cache for deps
self._set_cache(cell, value, set(deps))
frames.pop()
```
in_path cleanup on pop: remove cell from in_path when popping. But late pops also remove. Let's handle: when we push, add cell to in_path. When frames.pop() after done, discard in_path.remove(cell). Implement carefully with helper _pop().

Also one subtlety: a dep may appear multiple times in deps (e.g. =A1+A1). deps was deduped? Let's dedup deps via sorted set or preserve order? Sort order for invalidation doesn't matter. But cycles: if we dedup, a formula "=A1+A2" with deps {A1, A2}; evaluating deps sequentially is fine.

Wait, cycle detection nuance: dep in in_path includes root if root referenced itself. Good.

But there's a subtle bug: after cycle detection we set frames cleared. But in_path isn't used beyond this get call (in_path is local to _ensure). Fine.

Now cycle detection should only unwind the cycle portion, but marking all frames #CYCLE! is what the spec wants: every cell in path depends on cycle. But is root cell always a dependent? Yes since it's the bottom frame and in path. Correct. But hold on: in some case a cycle can be detected where

## content

```python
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
```
