# task_b

## reasoning

We need answer with exactly code block, no explanations outside. Need implement robust module. Need think carefully. We can reason here.

Need design iterative evaluation with cycle detection, memoization per get call. Requirement set/get/get_raw.

Parse cell names with regex: ^([A-Za-z]+)([0-9]+)$ and r>=1 no leading zeros: row string doesn't start with '0' and int>=1. Letters one or more. Validate.

Values: empty clears. Formula if starts with '=' (after set? exact string starts with =). Non-formula: s=value.strip(); if regex ^-?[0-9]+$ int; else float(s) finite; else original value unchanged (not stripped) text.

Formula parse grammar manually tokenizer/parser.

Functions SUM, MIN, MAX, AVG. Names case-insensitive. Range only allowed as function argument: arg := RANGE | expr. In parser primary doesn't include range; in function arg parsing, if current token is CELL and next token is ':', parse range. Else parse expr. But need ensure range outside function = #ERROR!. If in primary and sees CELL ':'? Grammar primary := CELL, so after parsing CELL, if next token ':' then trailing garbage -> parse error -> #ERROR! perhaps. We can handle by when parsing expr primary returns CELL, then in expr loop check ':' -> error. Simpler: tokenizer emits tokens; parser raises ParseError.

Need evaluate expressions with state. Internal evaluator: functions take cell name string normalized, memo dict local to get call, visiting detection.

Need handle cycles: every cell in cycle and depends evaluates #CYCLE!. Standard iterative DFS with states. But must support 5000 chain without recursion limit. If we use recursion in evaluator for parsing? Parsing recursive descent could hit recursion limit for deep formulas? Formula depth maybe modest, but chains 5000 are through cells not single formula depth; evaluation via memoized DFS recursion would hit recursion limit (5000 depth > default 1000). Need avoid recursion. Approach: compute dependencies via parsing (parse formula to AST maybe recursive) — parsing recursion depth for a formula is bounded by formula nesting, not cell chain, fine. Evaluation of dependency chain needs iterative.

Could evaluate via DFS iterative. Simpler robust: Use memo and explicit sets. For each get(cell): compute all needed? We can evaluate with iterative algorithm:

- normalized name.
- memo = {} mapping normalized cell -> value (int/float/str/None/error strings). Errors are strings starting with '#'.
- To compute cell value, use worklist and state.

Cycle semantics: #CYCLE! takes priority. If computing target, find dependencies. Implement iterative post-order over dependency graph:
- Let start = target.
- We need values for all cells in dependency graph reachable, or errors.
- Use memo: 0=unvisited,1=visiting? Need avoid recursion.

Simplest: since formulas can reference cells, build closure iteratively.

Algorithm:
```
def _value_for(start, memo):
    # returns value
    # stack of (cell, iterator index?) complicated
```
Alternative iterative DFS with explicit stack frames:
- state dict: cell -> None unvisited or 'visiting'/'done'
- memo value dict.
- Stack frames: (cell, phase). Need evaluate a cell's expression by evaluating operands in order, which may need evaluate referenced cells. We can flatten: represent evaluation as sequence; easier use a queue-based topological computation.

Since #CYCLE! priority for cycles and dependents, we can detect cycles first by finding cells reachable from start and detecting cycle using graph coloring iteratively.

Plan:
1. Build graph edges: for cell, get formula (if raw set is formula and parses) -> list of referenced cell names in formula, in order, with their roles? Need evaluate operands/args left to right and first error. But dependencies set sufficient for cycle detection? Need precise error ordering.

We can compute values iteratively:
- state: 'unvisited', 'visiting', 'done'
- values memo.
- explicit stack = [start]; We iterate.

Could do worklist algorithm:
```
values={}; state={}
stack=[start]
while stack:
    cell=stack[-1]
    if state.get(cell,'un')=='done': stack.pop(); continue
    if state.get(cell)=='visiting': # cycle detected back-edge
        # This means stack cycle? detect cycle
```
Hard to compute errors precisely.

Alternative: parse formula to AST with cell refs. Then evaluate function recursively but with explicit recursion stack? 5000 chain: evaluating target recursion depth 5000, too much. Use iterative evaluation by computing in dependency order with memo.

We can do topological ordering of reachable graph:
- DFS iterative to get order of cells reachable from start (including cycle detection).
- Then process in reverse topological order; cells in cycles get #CYCLE!.

Topological processing:
```
visited/visiting/done sets
order=[] # reverse post order
stack=[start]
while stack:
    node=stack.pop()
    if state[node]=='done': continue
    if state[node]=='visiting':
        # cycle: mark all nodes on current path from node to top as cycle. Need path.
    ...
```
Standard iterative cycle detection:
```
path=[]; index={}
stack=[(start, iter(deps(start)))] # need handle children
```
Explicit stack of frames (node, child_iter). Use visited set to not revisit.

```
frames=[start]; path=[]; in_path=set()
while frames:
    node=frames[-1]
    if state[node]=='done': frames.pop(); continue
    if state[node]=='new':
        state[node]='visiting'; path.append(node); in_path.add(node)
        # push node again with a phase? 
```
Need iterate deps. Use:
```
for child in deps(node):
    if state[child]=='done': continue
    if child in in_path: # cycle found
        # mark cycle nodes from child in path
        ...
    push child
```
Detecting: keep frames with (node, idx) representing deps iterator.
Simpler: use recursion but set recursionlimit higher (e.g., 100000)? That risks RecursionError for 5000? Actually depth 5000; raising recursionlimit to 10000 would work, but deep dependency chains of arbitrary size (5000) fine with limit 100000? However get fast requirement. Recursion depth 5000 with limit 100000 ok, but set recursionlimit in module might be considered okay. Yet "must work ... without hitting Python's recursion limit" — setting recursionlimit is a workaround but might be considered hitting limit? It says without hitting Python's recursion limit; could set higher but could break. Better avoid recursion.

Implement iterative with explicit frames.

Let's design:

```
def _eval_cell(target):
    memo={}
    # states: 'new','visiting','done'
    visiting={}; order=[]  # post-order list
    stack=[(target, iter(cell_deps(target)))]
    state={target:'visiting'}
    path=[target] # cells currently on path (visiting), in order
    while stack:
        node, it = stack[-1]
        # find next unvisited child
        child=None
        for c in it:
            if state.get(c)=='done': continue
            child=c; break
        if child is None:
            # node done: pop, state done, path remove
            stack.pop(); state[node]='done'; path.remove? 
            order.append(node)
            continue
        if state.get(child)=='visiting':
            # cycle: all nodes in path from child to end are cycle members; do not clear anything; continue? Need mark cycle.
            cycle_nodes = set(path[path.index(child):]) # path contains visiting nodes in DFS order
            # we need all cycle members; evaluate later -> #CYCLE!
            # Mark state for cycle nodes as 'cycle'
            for n in cycle_nodes: state[n]='cycle'
            # push nothing; move past child? We still need continue iterating remaining children of node, then node finishes. But node has cycle dep; its eval later will produce #CYCLE!.
            # remove path entries? When popping, path tracking must be consistent. Could keep path as list of visiting nodes; child cycle case doesn't push, so path remains.
            continue
        # child unvisited
        state[child]='visiting'; path.append(child)
        stack.append((child, iter(deps(child))))
```
Bug: `for c in it:` consumes iterator until found child; if child found, good; if none, node done. Once we consume until child found, the iterator is positioned past child, so remaining children still iterated later. But after child done, when we loop again, we resume `it`; good. However for child in cycle case we consumed that child from iterator; fine and don't push.

path removal on pop: need remove node from path. Since path stores visiting nodes in DFS order, child appended, parent remains. When node done, remove node from path (it is last among path? After DFS returns, path[-1]==node? If node done, all children done or cycle-consumed; remaining path entries are ancestors. Yes path[-1]==node.) Use path.pop() but ensure cycle marks... In pop, state[node]='done'; if node was marked 'cycle' earlier? Cycle marking marks nodes in current path; when cycle found, nodes remain visiting (not marked done). Later when popped, we'd overwrite state='done', losing cycle marking. Need state cycle persist. Handle: if state[node]=='cycle' propagate cycle to value #CYCLE!; or in pop, if state[node]=='cycle', keep it (don't set done) and still mark done-ish for memo ordering. Let's instead track cycle set separate from state.

Use cycle_set = set(). In cycle case, add nodes in path[path.index(child):] to cycle_set. Node remains visiting. When popped later, state='done' fine, but cycle membership stored in cycle_set. Values: if node in cycle_set -> #CYCLE!. Dependents of cycle cells: they evaluate operands; expression eval sees ref to cycle cell returns #CYCLE! (from memo), first error → #CYCLE!. Also function ranges: if a cell in range has error, function returns that error. Good — cycle propagation via cell reference.

Important: cycle detection should mark cycle nodes when discovered. node in cycle_set returns #CYCLE!. Also if node not in cycle_set but depends on cycle node, eval will have error from ref → #CYCLE! result. Good.

But potential issue: cycle found incrementally while DFS still processing; some cycle nodes may be reachable but not on path yet? Cycle nodes are exactly path segment. Fine.

After visiting all reachable cells (stack empty), order holds done cells in post-order (children before parents). Evaluate in order[::-1] or evaluate each in order (parents after children) using memo. Since state done only for nodes fully processed, but values not yet computed; evaluate all in order list:

```
for node in order:
    memo[node] = evaluate(node, memo, cycle_set)
```
evaluate(node): raw = _raw.get(node, ""); if raw=="" return None; if raw starts with '=': parse AST (cache parse) then eval_ast. Else parse value -> numeric/text. Errors as strings.

But cycle_set nodes may have raw formula referencing themselves; evaluation of cycle nodes should immediately return #CYCLE! (skip parse/eval). Good.

Order list contains each reachable cell exactly once as node popped; path pop ensures. For cycle nodes, popped once too. Good. Ensure stack empty: all visited.

Evaluation of AST:
```
def eval_node(node, memo, cycle_set):
    kind=node[0]
    if kind=='num': return number
    if kind=='cell': return cell_value(node[1], memo, cycle_set)
    if kind=='unary': ...
    if kind=='bin': left=eval...; if error return error; right=...; same; operation
    if kind=='call': args values; each arg is range node or expr node
```
Expression evaluation left-to-right with first error: binary evals left then right, if either error return. Unary same. Function args left to right, first error return.

Range: parse in function arg. Range node has cells c1,c2. Evaluate value: gather rectangle, iterate rows/cols, for each cell: v=cell_value; if error: return that error? "if a cell in the range holds an error, the function returns that error." But error precedence: function args evaluated left to right; range is an arg; inside range, encountering error returns that error. Also cells with None ignored, text ignored, numbers used. Cell reference value may be error; return error.

But wait: text cell whose value is error-like is text; only errors produced by formulas.

cell_value(cell, memo, cycle_set): if cell in cycle_set: return '#CYCLE!'? But cycle set contains cells in cycle; dependency on cycle returns that error regardless. Yes. Else if cell in memo: return memo[cell]. Else compute? In evaluate phase, all deps processed before parents so memo contains all referenced cells. But cycle-consumed children: e.g., node's dependency child in cycle_set; memo may not contain child if child cycle node processed? We put cycle nodes in order and evaluate in order list; when cycle node evaluated, returns #CYCLE!, so memo[child]='#CYCLE!'. But is child popped/done? Yes cycle node popped later and evaluation occurs. Good.

But careful: cycle detection occurs while DFS depth-first; cycle nodes processed in order at the end (order list). Yes.

cell_value could also trigger memo[node] None for never set? Defined cells only? Dependencies reference only valid cell cells. Raw dict may contain formula cells; refs to never-set cells: deps included, state visiting, no raw -> value None. Good.

Formula parse: need AST and validation of cell names. During parse, token CELL with invalid name raises ParseError → #ERROR!.

Tokenizer:
- Skip whitespace.
- NUMBER: digits ['.' digits] — must not match like '3.'? Grammar NUMBER := digits ["." digits], so "3." invalid → trailing/parse error. Number token regex: \d+(\.\d+)? .
- Cell: letters followed by digits? Need validate. Tokenizer should capture cell-like token: [A-Za-z]+[0-9]* maybe? Grammar only allows CELL. If token is "A1B" — that's letters then digits then letter; regex [A-Za-z]+ would match "A", then "1B" leftover -> parse error after number? Better tokenize as [A-Za-z]+([0-9]+|$)? Hmm.

Simplest tokenizer regex over entire string:
- whitespace
- number
- cell: [A-Za-z]+([0-9]+)? — but would match "A" alone (cell with no digits invalid); parse will reject invalid cell names.
- function name: [A-Za-z]+ (could be treated as cell? e.g. SUM: letters only, but we need distinguish FUNC vs CELL vs text). Tokenize letters+digits pattern as CELL candidate, and letters-only as NAME. In grammar, function name immediately followed by '('. We can tokenize NAME as [A-Za-z]+ then digits as separate NUMBER? Let's do:
  - number: \d+(\.\d+)?
  - identifier: [A-Za-z]+
  - digits: [0-9]+
Then a CELL token = identifier followed by digits; but our grammar cell := letters digits. Tokenizer can emit:
  - if starts with digit: number
  - if starts with letter: match [A-Za-z]+; if next char is digit, match digits too => token CELL(letters+digits). else token NAME(letters)
  - operators + - * / ( ) , : =.
Simpler: master regex `(\d+(?:\.\d+)?|[A-Za-z]+[0-9]*|[+\-*/(),:]|\s+)` then classify.

For "A1B": regex matches "A1" then "B" -> two tokens; parser sees CELL then NAME → trailing garbage / syntax error → #ERROR! good.
For "A0": token CELL(A0), parser sees CELL; validate → invalid → ParseError → #ERROR!.
For "AA3": CELL(AA3) ok.

Parse:
```
tokens = tokenize
pos=0
parse_expr: parse_term ((+|-) parse_term)*
parse_term: parse_unary ((*|/) parse_unary)*
parse_unary: if '-': node 'neg'; if '+': ...; else parse_primary
parse_primary:
  if NUMBER: num
  if CELL: validate -> 'cell'
  if NAME:
      if next token '(' : function name (validate uppercase in {SUM,MIN,MAX,AVG}? unknown function → #ERROR!); parse args; expect ')'
      else: raise ParseError (NAME not function)
  if '(' : expr ')'
  else error
```
Function args: parse '('; if ')' empty args; else loop: if token is CELL and token after is ':' → range arg; parse cell1, ':', cell2 (validate both) → arg node ('range', c1,c2). Then expect ',' or ')'. Else parse expr. Each arg stored with kind.

Arg := RANGE | expr. If expr begins with CELL, just normal.

Range endpoints validation: validate cell names; invalid → ParseError.

After parse expression, expect EOF.

Errors: unknown function → raise ParseError('unknown function') → #ERROR!.

Cell names normalized: put letters uppercase, strip? Cell names case-insensitive: python variable name uppercase letters; row digits as-is but rows >=1 with no leading zeros: validate raw row string doesn't start with '0' and int>=1. Note "A1" row "1" ok. "A01" invalid. "A0": int 0 -> invalid.

set() needs validate cell name too: raise ValueError. get and get_raw also raise ValueError for invalid names.

get_raw returns raw string exactly last passed to set, or "" if never set. Keep _raw dict; set stores raw string including cleared? "" clears → stored ""? Then get_raw returns "" (never-set also ""). Could just delete key and default "". But "" is exactly what get_raw returns initially, so deleting fine.

set() never raises for bad formulas; only NameError? It raises ValueError for invalid cell name. Values: set value regardless of type? Type hints str, assume str. Empty string clears. Formula string starting with "=" stored as-is.

get(): normalize name; parse value; compute; return. Errors propagate.

get on cleared cell: None.

Now numeric parsing: `s = value.strip()`; regex `^-?[0-9]+$` → int(s). Else try float(s) and finite. Note float("inf") succeeds and is infinite → treated as text. float("1e3") = 1000.0. float("1_000")? Python float("1_000") returns 1000.0? float() allows underscores? `float("1_000")` → 1000.0 yes. Fine. "nan" → float nan → not finite → text. "Infinity"? float("Infinity") inf → text. Empty note: value="" clears before this.

Text returned unchanged original string (not stripped). Numbers returned int/float. Formula cells computed.

Arithmetic semantics: ints arithmetic produce int (Python), float mixed produces float. "A float result is never converted back to int" — no int conversion. Div always float. Unary minus on int → int.

Binary ops: left/right cannot be text? If text → #VALUE!. If None → 0. If error string → propagate (returned before operation).

```
def binop(op,l,r):
  if is_err(l): return l
  if is_err(r): return r
  if l is None: l=0
  if r is None: r=0
  if isinstance(l,str) or isinstance(r,str): return '#VALUE!'
  try: result = ...
  except ZeroDivisionError: return '#DIV/0!'
```
Text can be error-like? is_err('#VALUE!') uses startswith('#')? Text cell content "#VALUE!" would be considered error wrongly! Error strings: #ERROR!, #DIV/0!, #VALUE!, #CYCLE!. Previous sentence says a text cell whose content looks like error is just text. If is_err uses startswith('#') then that text would be treated as error — wrong. Need error detection only for internal errors. Distinguish: internal values represent errors; but values from raw text could start with '#'. To avoid misclassification, internal representation could use separate type, e.g., wrapper. Simpler: internal evaluation distinguishes error by checking membership in known error strings? A text cell with content exactly "#VALUE!" would be misclassified as error if we check membership in errors set. Requirement says that text is just text; if some formula references it, "Reference cell value: text → error #VALUE!" — so text used in arithmetic → #VALUE!, and if text content is "#VALUE!", semantics: it's text → #VALUE!. That happens naturally by isinstance str and check of known errors? If we treat cell text "#VALUE!" as error directly, then using it in arithmetic yields #VALUE! too — same result. But context: a formula returning text "#VALUE!"? Texts appear via references only; arithmetic on it gives #VALUE!. Range ignores text cells. So treating text as error could conflate: e.g. SUM(A1) where A1 text "#VALUE!": text ignored → 0 (SUM of nothing) — but if we treat as error → #VALUE! wrong. So must distinguish.

Solution: internal value representation. Use class or tuple wrapper? We can represent errors as a distinct sentinel type internally, converting to string only at final get. E.g. internal: ('err','#DIV/0!') or use small class `_Err` with `.code`. Let's use a class:

```
class _Err:
    __slots__=('code',)
    def __init__(self, code): self.code=code
```
Values: None, int, float, str, _Err. get returns _Err.code as string. Internal arithmetic:
- helper `_is_err(v)`: isinstance(v,_Err).
- binary: if err return err (left first); if is nan? no.
- cell refs: return value; None->0 in arithmetic.
- text: strings are text. In range, strings ignored (error objects are not strings; but if range contains error cell, returns error). Numbers used.
- function range: value from cell_value; if isinstance(_Err): return err; elif numeric (int/float, not str): collect; str/None skipped.

Final get: convert _Err to code. Formula returns e.g. string text? Formula can evaluate to text? Grammar arithmetic numeric only, functions return numbers, range arg numeric. A formula evaluating to text? A formula referencing text cell used in arithmetic → #VALUE!. Formula like "=A1" where A1 text → value of cell is text; formula returns text? Presumably get returns text cell content unchanged — formula result same as referenced cell. So formulas can return text (from direct cell reference). Display at get: str -> unchanged.

So internal values fine. get_raw unchanged.

Cycle handling with internal _Err.

Now recursion: parsing AST recursive descents; formula depth could exceed recursion for deeply nested formulas but that's not required. Could set sys.setrecursionlimit high; acceptable to avoid? "must work ... 5000 cells without hitting Python's recursion limit" refers to get on chain; parsing is per-cell shallow. Evaluator iterative. Fine.

But function arg evaluation with range: value_for range needs memo of cells — already computed before. We evaluate parents after children, so memo complete.

Let's also compute deps per cell for cycle/order. deps(cell): token parse formula once; parse AST and extract cell references in DFS (source order). For changed cells, parsing each get call could be expensive: requirement "get on any cell in chain must be fast (well under a second total for repeated gets after one change)". Parsing each cell's formula each get: chain length 5000, deps extraction each get across 5000 cells, each formula trivial (few refs). Parsing 5000 formulas per get maybe heavy but each is tiny (~13 chars) and get repeated; each get rebuilds memo from scratch, O(N) parse/eval. For repeated gets, 5000 × small = maybe 50ms per get? Probably fine under a second. But could cache parse by raw string: keep cache dict raw -> (AST, deps). set clears? Raw string identifies formula AST; but dependencies cell refs fixed. Cache keyed by raw string is fine across cells.

So `_parse_cache`: raw string → (ast, deps) or (None, None) for invalid formula? For invalid formula (parse error), deps empty? Need cycle detection: an invalid formula has no refs; evaluation → #ERROR!. Fine. But raw "" (cleared) returns None.

Cycle detection depends on refs; unknown formula still has cell refs maybe parsed partially? If parse fails, we can still extract deps? Better: on parse error, deps=[] and eval returns #ERROR!. A cycle could be hidden by parse error, but semantics: "invalid cell name" → #ERROR! regardless, so cycle priority issue? E.g., A1 = =B1, B1 = =A1+? valid; cycles detected. Invalid formula with ref won't be in cycle. Acceptable.

Formula parse must also validate cell references. If parse succeeds but ref invalid → error at parse stage (ParseError) → #ERROR!. Good.

Now deps ordering for cycle detection order not critical; expression eval order preserved from AST.

Memo per get call. `get` for target: run reachable computation. For repeated gets, O(N) each. "well under a second total for repeated gets" okay.

Implementation details:

```
_CELL_RE = re.compile(r'^([A-Za-z]+)([0-9]+)$')
def _norm(name):
    if not isinstance(name,str): raise ValueError
    m=_CELL_RE.match(name)  # full match with ^$
    if not m: raise ValueError
    col=m.group(1).upper(); row_str=m.group(2)
    if len(row_str)>1 and row_str[0]=='0': raise ValueError
    row=int(row_str)
    if row<1: raise ValueError
    return col+row_str
```
"A01": row_str "01" starts '0' → invalid. "A0": row_str "0" int 0 <1 → invalid.

Errors messages generic.

Tokenizer function:
```
_TOKEN_RE = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z]+[0-9]*)|([-+*/(),:]=?))")
```
Need catch '='? Formula grammar excludes '='; inside formula string after '=' parsed. Formula string raw starts with '='; we strip leading '=' before tokenizing. Don't include '='.

Fallback: at end of string, regex fails → ParseError. Also token "A1B": regex for identifier matches "A1" (letters+digits) then "B" letters → separate token; fine. Token "A" matches identifier, cell validation later.

Careful regex with `[A-Za-z]+[0-9]*` matches "ABC123"? identifier part letters then digits: yes. For "A1B", matches "A1" then "B". Good.

Token tuples ('num', float/int), ('name', str). For number: store raw string; convert with int if no '.':? Number AST: int if digits only else float. Parse errors? NUMBER digits ['.' digits] ensures valid.

Parser class:

```
class _Parser:
    def __init__(self, s):
        self.toks=_tokenize(s)
        self.i=0
    def peek(self): ...
    def next(self): ...
    def parse(self):
        node=self.parse_expr()
        if self.i != len(self.toks): raise ParseError
        return node
```
Implement parse_primary for functions:

```
def parse_primary(self):
    tok=self.peek()
    if tok num: i++; value int/float
    elif tok name:
        if next is '(': function call:
            func=name.upper(); i++ ('name'); i++ '(';
            if peek == ')': i++; args=[]
            else loop:
                args.append(parse_arg()); if peek == ',' i++ continue; elif ')' break; else error
            expect ')'
            if func not in FUNC_NAMES: raise ParseError  # unknown function
            return ('call', func, args)
        else:
            name might be cell or bare identifier.
            if name contains digits? Our tokenizer: name token includes digits (letters+digits), so name like "A1" is cell token? We classified both into 'name'. Hmm I merged number vs name. Let's classify tokens as: ('num', raw) for digits; ('id', raw) for [A-Za-z]+[0-9]*; ('op', op). Then id may be "A1" (cell) or "SUM" or "SUM". Distinguish: if re fullmatch letters+digits → cell token (validate), else bare id name (function). In primary:
  if id:
    m = letters digits fullmatch; if m: validate as cell → cell node
    else: if next token is '(': function call; else ParseError('unknown identifier')? Grammar unknown function only when followed by '('; bare identifier → syntax error.
```

Range handling: parse_arg():
```
if tok is id and next is ':' and cell_fullmatch(tok): parse CELL : CELL
elif tok is id and maybe range... 
else parse_expr
```
But range only allowed as function argument; removing. Implementation in parse_args.

Cell validation in tokenizer? Keep id token raw string; validate in parse to have consistent ParseError.

Number conversion: store int if '.' not in raw else float.

Cell coordinate: col letters letters, row digits. Validation via _norm on raw. Raise ValueError? Parser should raise _ParseError, not ValueError. Convert.

AST node tuples:
- ('num', value)
- ('cell', norm_name)
- ('neg', node)
- ('bin', op, left, right)
- ('call', func, [arg nodes]) where arg node is ('range', c1, c2) or expr node.

Deps extraction:
```
def _deps(node):
  if cell: [name]
  if neg: deps child
  if bin: deps left+right
  if call: concat arg deps (range cells? Range includes rectangle all cells; deps should include every cell in range!)
```
Important cycle/order detection must include all cells in range. Deps of range = all cells in rectangle. Column letters→index, row int; iterate r1..r2, c1..c2.

Cycle detection only needs deps set, order irrelevant. Deduplicate.

Order list and evaluating: memo includes all reachable cells; we evaluate in topological order (order list). For cells not visited? Start cell has formula maybe; evaluation straightforward.

Actually the algorithm: order contains every done cell in post-order. But when cycle found for ancestors, they are 'visiting'; currently loop continues; finally stack empties; done. Then `for node in order:` — order has all cells appended at pop time. But cycle nodes appended when popped. Good.

Path tracking: maintain `path` list of visiting nodes. On push child, append. On pop, path.pop() (last == node). On cycle detection (child in visiting set), compute index of child in path; mark segment cycle_set. But note child still in path and will be popped later and appended to order; when evaluating later, cycle_set contains it → return #CYCLE!.

Need `visiting_set` for O(1): visited = set(path)? Use set `in_path`. state dict for done/visiting; cycle marking via cycle_set.

Algorithm code with explicit iterator frames:

```
def _reachable(start):
    memo={}
    state={}  # start: 'visiting'
    in_path=set()
    path=[]
    cycle_set=set()
    order=[]
    stack=[start]
    state[start]='visiting'; in_path.add(start); path.append(

## content

```python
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
```
