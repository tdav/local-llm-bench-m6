# task_b

## reasoning

We need answer user wants complete Python module in one code block, no explanations outside. Need design spreadsheet engine.

We need implement class Sheet with set/get/get_raw. Standard library only no eval/exec. Need robust parsing, evaluation with cycles, performance for 5000 chain. Need consider invalid cell names, values, formulas.

Let's deeply analyze spec.

API:
class Sheet:
 set(cell:str, value:str)->None
 get(cell): computed value int/float/str/None
 get_raw(cell)->str exactly string last passed to set(), "" if never set

Cell names: one or more letters A-Z followed by row number >=1 no leading zeros. Case-insensitive. set/get/get_raw raise ValueError for invalid name: examples "1A", "A0", "A01", "A", "A1B", "". Need regex? ^[A-Za-z]+[1-9][0-9]*$? But "A1B" invalid, "AA3" valid. one or more letters A-Z, row number >=1 no leading zeros. So regex: ^[A-Za-z]+[1-9]\d*$ . But also maybe letters then digits no other. Yes.

Values passed to set:
- "" clears cell. cleared or never-set value None.
- string starting with "=" formula.
- otherwise s=value.strip(). If s matches optional - followed by digits, value int. Else if float(s) succeeds and result finite, value float. Else original string unchanged text.
Need handle whitespace: "  12 " -> int 12? s strip. If s matches optional - digits: regex ^-?\d+$. Note: "-0" int 0. float(s) succeeds and finite: use math.isfinite. Need catch ValueError, OverflowError? float('inf') not finite -> text. float('nan') not finite -> text. But Python float('1e3') = 1000.0. If s like '0001'? int? optional - digits: matches, int('0001')=1. But row no leading zero not relevant. If s = '- 1'? strip => '- 1' no int, float fails? float('- 1')? Actually float('- 1') maybe ValueError? Let's not worry. If float succeeds finite -> float. Else original string unchanged (including leading/trailing spaces). Note if value starts with '=' formula even if spaces? spec string starting with '='. So "= 1+2" formula. If value is " =1"? not formula, strip => "=1" float fails -> text " =1". Good.

set never raises for bad formulas; errors show in get. But set raises ValueError for invalid cell name.

Formulas grammar:
formula := "=" expr
expr := term (("+" | "-") term)*
term := unary (("*" | "/") unary)*
unary := "-" unary | "+" unary | primary
primary := NUMBER | CELL | FUNC "(" [arg ("," arg)*] ")" | "(" expr ")"
arg := RANGE | expr
RANGE := CELL ":" CELL (only allowed as function argument)
NUMBER := digits ["." digits] (e.g. 3, 2.5)
FUNC := SUM | MIN | MAX | AVG

Whitespace allowed between tokens, function names case-insensitive.

Need parser. Need tokenize? Could implement recursive descent. Need avoid recursion limit for 5000 chain? Chain length 5000 in formula? Actually each cell formula references previous: =A1+1, etc. Evaluation recursion depth could be 5000 if naive recursive evaluation. Need avoid Python recursion limit. Need iterative evaluation with dependency graph and cycle detection. Parsing formulas small? Could have formula with 5000 terms? Not specified but need robust maybe avoid recursion limit for deep formula? We can implement iterative parser? Or set recursionlimit? Standard library can sys.setrecursionlimit? But requirement without hitting recursion limit for dependency chains. Parsing maybe formula could be huge nested parentheses? Not specified but should be safe. We can implement iterative evaluation; parser recursion maybe could hit if formula deeply nested. But likely not tested? To be safe, implement parser iteratively or increase recursionlimit? They say no eval/exec, standard library. Could use sys.setrecursionlimit? But if formula 5000 deep, recursion may hit. We can implement parser with explicit stack or use Pratt parser iterative? Need decide.

Evaluation requirements:
- get always consistent current contents. Need recompute on get, maybe cache? Need fast repeated gets after one change for 5000 chain. If get recomputes entire chain each time with O(n) maybe 5000 okay? "well under a second total for repeated gets after one change" ambiguous. If repeated gets maybe 100? O(n) 5000*100=500k fine. But if 5000 chain and many gets maybe still okay. Could implement dependency graph and incremental? But get must be fast. We can cache computed values and invalidate dependencies on set. But cycles complicate. Need ensure after set, get any cell fast. Could recompute affected cells topologically? Or just compute on demand with memoization and dependency invalidation.

Need support 5000 chain without recursion. Could use iterative evaluation with memo and cycle detection.

Let's design.

State:
- raw: dict cell_name -> str last set (could be ""? cleared; maybe remove? get_raw returns "" if never set. If set "" clears. We can store "" or delete. For dependency graph, cleared cell no formula, no refs. We can delete raw or store None? get_raw must return "" if never set; if set "" last passed, also "". So can delete entry. But if set to "" after formula, dependencies need update. We'll maintain cells dict name -> Cell object? Maybe raw strings dict, and parsed formulas / refs cache.

Cell name normalization: uppercase.

Parsing: For each formula string starting '='. Need parse into AST or directly collect references? For evaluation, need know referenced cells and operations. We can parse to AST with nodes. But for performance, maybe parse to expression tree. 5000 chain each formula simple, AST small.

Need detect references for dependency graph. Parse formula, collect cell references (including in ranges? Function ranges refer to rectangle; dependencies include all cells in range? Yes if range B3:A1, function uses all cells in rectangle. Changing any cell in range affects function. Need include all cells in range as dependencies. For large ranges? Could be huge? Cell names unbounded? Need maybe not enumerate giant ranges? But spec small? Need correctness. If range A1:ZZ100 maybe many cells (26*100? 2600). Could be okay. But if A1:ZZZ100000? Could be huge. Need consider performance. Spreadsheet engine small. But to be safe, ranges may be large; enumerating all cells for dependencies could blow. But functions need inspect numbers/errors in range. If range large, evaluating SUM over huge rectangle could be expensive. Spec doesn't bound. But typical tests moderate. We can implement range enumeration with bounds; maybe if huge, could be slow. But no requirement. Could optimize ranges by storing? Not needed.

Need cell name to column index and row. For range rectangle between corners any order. Need iterate all cells in rectangle. Could be large. We'll implement efficient loops maybe using column conversion. But if range is A1:ZZ1000, 26*1000=26000 okay. If A1:AAA100000 maybe 26^? huge impossible. Tests likely not huge.

Errors:
- #ERROR! parse/syntax/unknown function/range outside function/invalid cell name/trailing garbage.
- #DIV/0! division by zero, AVG no numbers.
- #VALUE! text used in arithmetic.
- #CYCLE! cycle.
Error propagation: operands/function args left to right; first error encountered result. A cell whose formula refers to error cell gets that error. #CYCLE! priority: every cell in cycle and every cell that depends on a cell in cycle evaluates to #CYCLE!.

Important: If formula has multiple errors, first encountered in evaluation order. For binary ops left to right. For functions args left to right; within range? Range cells? "if a cell in the range holds an error, function returns that error." Which error if multiple? Probably first encountered in range iteration order? Need define. We can choose row-major from min to max? Spec says covers rectangle corners any order. First error encountered? For functions, operands and args left to right; range is an argument. If range contains multiple errors, maybe first in range iteration. Need pick deterministic. Could be row-major from top-left to bottom-right after normalizing corners. If a cell in range holds an error, returns that error. If multiple, maybe first in row-major. We'll implement row-major normalized. But if error is #CYCLE!, priority? #CYCLE! takes priority over other errors. If range contains cycle cell and value error, return #CYCLE! maybe because priority. Need handle.

Need cycle detection priority. If cell depends on cycle, get #CYCLE!. Even if other error occurs earlier in evaluation? Spec: #CYCLE! takes priority: every cell in a cycle, and every cell that (directly or indirectly) depends on a cell in a cycle, evaluates to #CYCLE!. So before evaluating arithmetic, if any dependency (transitive) in cycle, result #CYCLE!. Need determine if cell depends on a cycle. Could compute cycles in dependency graph. But dynamic updates.

Alternative evaluation with iterative DFS and cycle detection can return #CYCLE! for nodes in current recursion stack. But for a node that depends on a cycle not on current stack? Example A depends on B, B depends on C, C depends on B. Get A: DFS A->B->C->B detects cycle B, should A get #CYCLE! because depends on cycle. If we propagate #CYCLE! from B to C to A, yes. But need ensure if B already computed #CYCLE! from previous, A gets it. But if B is not in current stack but is part of cycle, its value #CYCLE!. If we memoize #CYCLE!, okay. But dynamic invalidation.

Need support get always consistent. Could recompute from scratch on each get? For 5000 chain, O(n) per get maybe okay? But if repeated gets after one change maybe 5000*? Under second? If 100 gets 500k, okay. But if 1000 gets 5 million, maybe still okay in Python? Could be ~0.5-2s. Need faster with caching/incremental.

Let's design robust incremental/cached evaluation.

State:
- raw: dict[str, str] for non-empty? We can store all set strings including ""? For get_raw, if never set or cleared return "". If store "" okay. But dependencies: formula only if raw start '='. If raw == "" no formula.
- parsed: dict[str, Formula] maybe AST and refs, or None if parse error? But set never raises; parse can happen at set or lazy. For performance, parse at set. If invalid formula, store error formula? get returns #ERROR!. Need also if formula references invalid cell name inside? parse error #ERROR!.
- refs: dict[str, list[str]] direct dependencies (cells referenced in formula, including range cells). For non-formula or cleared: empty.
- values: dict[str, value] cache computed values (including errors, None). Need invalidate on set.

Dependency graph directed: cell depends on refs[cell]. Need compute values. On set cell x:
- update raw and parsed/refs.
- Need invalidate x and all cells that transitively depend on x (dependents). Because their values may change. Also if refs change, dependents of old refs? If formula changed from referencing A to B, cells depending on x? Actually x's value may change; all transitive dependents of x need recompute. Also if x's refs changed, old refs no longer depend on x? But x is a cell; its value changed. Cells that depend on x (direct/indirect) need invalidation. What about cells that depended on old refs? They don't depend on x unless via x? If x's formula changed, x's value may change, so dependents of x. Old refs' values unchanged. No need invalidate old refs. But if x previously had formula referencing A, and A's value changed before, x cache maybe valid; after set x to constant, dependents of x invalid. Good.
- Need also if x cleared: refs empty; dependents of x invalid.

But if we only invalidate transitive dependents of changed cell, and cache values for others, get can return cached if valid. Need ensure if a cell's dependency's value changed but not invalidated? We invalidate all transitive dependents of any changed cell, so okay. But if a cell's formula references a range, and a cell inside range changes, that cell is a dependent (if we include all range cells in refs). Good.

Need build reverse dependencies (dependents) dynamically. On set, update dependents: remove x from old refs? Actually dependents map: for each dep d, list of cells that depend on d. When x's refs change from old_refs to new_refs:
- For d in old_refs: remove x from dependents[d]
- For d in new_refs: add x to dependents[d]
But if x's formula changed and x is in its own refs (self-cycle), dependents[x] includes x.
Need handle duplicates? Formula may reference same cell multiple times or range overlapping. refs can be set unique? For dependents, if duplicate, avoid multiple entries. Use set for refs? But evaluation order? Direct dependencies order maybe not important except for cycle? For invalidation, set. For range, many. Use list unique preserving? Could use set to build dependents. But if formula references same cell multiple times, dependents should not duplicate. We'll store refs as tuple/list unique maybe order of first occurrence. For dependents, use set or list with removal. For performance, use set for dependents? Need iterate to invalidate. Could use set of dependents. But if many, set okay. However need deterministic? Not critical. Use dict cell -> set of dependents.

Invalidation: when set x, after updating raw/parsed/refs/dependents, need clear cache for x and all transitive dependents of x. But if x's refs changed, some cells may no longer depend on x; we should not invalidate them? They might have old cache based on x, but if they no longer depend on x, their value shouldn't change due to x. But if they were in old dependents[x] and removed, we shouldn't invalidate? Actually if they no longer depend on x, x's new value irrelevant. But their cache might still be valid based on their current formula (not referencing x). But if we invalidate them unnecessarily, okay (correct but slower). However if we removed from dependents[x] before invalidation, we won't invalidate them. That's fine. But what if their formula unchanged and they depend on x? They remain in dependents[x], invalidated. Good.

But subtle: If x's formula changes, x's value changes; cells that depend on x invalid. If x's old formula had refs, and x was a dependent of some d; we update dependents of d. If x's new formula no longer references d, remove. This affects transitive dependents of d? x's value may change because it no longer depends on d, but d unchanged. x invalid anyway. Its dependents invalid. Good.

Could implement invalidation by BFS over dependents from x, clearing values for each. But if graph 5000 chain and set A1, transitive dependents 4999, clearing O(n). Repeated gets after one change: if get uses cache, first get recomputes maybe O(n), subsequent O(1). But if set A1 then get A5000 repeated, first get O(n) due to recompute chain, subsequent O(1). Under second likely. But if set A1 then get A1..A5000 each? First get A5000 recomputes all; others cached. Good.

But cycle handling with cache invalidation tricky. Need ensure values for cycles #CYCLE! and dependents. If set breaks cycle, need recompute affected cells. Invalidation of transitive dependents of changed cell may not cover all cells that become cycle-free? Example cycle A->B, B->A. Set A to constant. A no longer depends on B. B depends on A. Cycle broken. Need invalidate A and transitive dependents of A: B (depends on A). Good. B recomputes using A constant. A constant. Good.

Example A->B, B->C, C->B cycle. Set B to constant. B no longer depends C. A depends B, B depends? constant. C depends B. Cycle broken. Invalidate B and dependents of B: A and C. Good.

Example A->B, B->C, C->B. Set C to constant. C no longer depends B. B depends C, A depends B. Invalidate C and dependents of C: B, then A. Good.

What if set a cell not in cycle but changes value, cycle remains; dependents of cycle should #CYCLE!. Invalidation covers dependents of changed cell; cycle cells maybe not invalidated if unchanged? If cycle remains and values cached #CYCLE!, okay. If changed cell inside cycle? invalidated. If changed cell outside but in cycle? by definition inside. If changed cell feeds into cycle? If cycle cells depend on changed cell? Then changed cell is dependency, not dependent. Changing a dependency of a cycle doesn't affect cycle cells? If cycle exists, cycle cells value #CYCLE! regardless of other dependencies? Spec: every cell in cycle evaluates #CYCLE!. If a cycle cell also depends on D, D changes, still #CYCLE!. So no need invalidate cycle cells due to D? But if D changes, and cycle cell formula evaluation order might encounter D error before cycle? But #CYCLE! priority, so remains #CYCLE!. Cache #CYCLE! okay. However if D was part of cycle? then D is cycle cell, invalidated if set. Good.

But with incremental cache, need know if a cell's value should be #CYCLE! due to transitive dependency on cycle. If a cell not in cycle but depends on a cycle cell, and cycle cell cache #CYCLE!, evaluating it will propagate #CYCLE!. If cycle cell cache valid, dependent cache maybe valid if computed after cycle established. If cycle is created by setting a cell, we invalidate transitive dependents of changed cell. Does that include cells that depend on the cycle? Suppose set C to =B creating cycle B->C->B. Changed cell C. Transitive dependents of C: cells depending on C. B depends on C? If B formula =C, yes B is dependent of C. So B invalidated. Cells depending on B invalidated. Good. What about C itself invalidated. Cycle cells B,C. Good. If there is existing cycle and set a cell outside that creates a new path to cycle? Creating cycle requires setting some cell to reference another, changed cell is in new cycle or path? If set D to =A where A in existing cycle, D depends on cycle but not in cycle. D is changed; invalidate D and dependents. D should #CYCLE!. Good. If set A (in cycle) to =D, cycle maybe changed; invalidate A and dependents (including cycle? dependents of A include maybe D? if D depends on A? etc). Should be okay.

But need ensure when a cell's dependency set changes, cells that no longer depend on a cycle are invalidated. If set a cell to remove reference to cycle, that cell is changed and invalidated; its dependents? If it no longer depends on cycle, its value may change from #CYCLE! to normal; dependents of it should be invalidated because its value changes. Good.

Thus incremental invalidation over dependents of changed cell may suffice.

However, cache values may become stale if a dependency's value changes but dependency not changed? We invalidate transitive dependents whenever a cell is set. If a cell's value changes only because its dependency changed, that dependency was set and invalidation propagated. Good.

Need initial no values. get computes if not cached.

But evaluation with cache and cycles:
Option 1: On get(cell), if value cached and valid, return. Else compute via iterative DFS with memo, using current graph. Need handle cycles and stale caches? We clear affected caches on set, so any non-cleared cache should be valid? But there may be cache entries for cells not invalidated but whose dependencies changed? Shouldn't happen if invalidation complete. But to be safe, could compute with version numbers? Maybe simpler: no caching? But performance. Need robust invalidation.

Potential issue: dependents map includes all direct dependents. When set x, we clear x and BFS dependents. But if x's refs change, we update dependents before BFS. Suppose old dependents of x include y; new formula of x no longer references x? self? Not relevant. If x's old refs included y, we remove x from dependents[y]. If y's value changed? no. But if y had cache stale due to x? y doesn't depend on x, so no. Good.

But if x's old refs included y, and y's dependents included x; we remove x. If x's new refs include z, add. Then BFS from x over dependents[x] (new? or old?) We need invalidate cells that depend on x's value. Dependents[x] after update includes cells whose current formula references x. That's correct. If x's value changes, current dependents need invalid. What about cells that depended on x in old graph but no longer? Their formulas don't reference x, so x's value change irrelevant. They may have stale cache? They didn't depend on x, so no. But what if their formula references x but we failed to add? no.

Need clear x itself even if not in dependents. Good.

But if x's formula changes from referencing y to z, and x's value changes, dependents of x invalid. y and z values unchanged. Good.

Now evaluation algorithm.

We need compute value of a cell given raw and parsed formula. Non-formula: literal value (int/float/str/None). Formula: parse AST. Need evaluate with dependencies and cycle detection.

Since we have cache, get can call compute(cell). compute should return value and store in values. Need avoid recursion.

Approaches:
1. Iterative DFS over dependency graph to compute values in topological order, with cycle detection. For a requested cell, traverse dependencies (uncomputed) using stack. If encounter back edge (in current computation stack), cycle. Need assign #CYCLE! to all nodes in cycle? And propagate to ancestors. But with cache, some dependencies may have cached values (including #CYCLE!). If cached #CYCLE!, propagate. If uncomputed and leads to cycle, need mark all nodes in cycle and ancestors? Let's design.

Classic iterative postorder:
- state: 0 unvisited, 1 visiting, 2 done (cached). But we have values dict for done. For a get, we can do stack of frames.
- Need evaluate formula AST, which may need multiple dependencies. We can evaluate recursively but iteratively.

Alternative: Since dependency graph explicit, compute values of all relevant cells topologically, detect cycles globally? For get one cell, we can find all transitive dependencies. If any cycle in transitive closure, result #CYCLE! without evaluating? Actually if requested cell depends on a cycle, #CYCLE!. If requested cell is in cycle, #CYCLE!. If no cycle, evaluate in topological order. Could compute using graph traversal. For 5000 chain, O(n). For repeated gets cache.

Need handle cycles with cached values. We can maintain values for all cells. To compute a cell, if cached return. Else perform iterative evaluation of its dependencies. If cycle detected among uncomputed nodes, set all nodes in cycle to #CYCLE! and maybe ancestors to #CYCLE! (if they depend on cycle). But if an ancestor also has other error? #CYCLE! priority. So any node that transitively depends on a cycle gets #CYCLE!. We can propagate #CYCLE! to ancestors in current traversal. But what about other cells not in current traversal that depend on cycle? They should be #CYCLE! too. If cycle newly created, invalidation should have cleared dependents; but they may not be computed yet. If later get them, compute will see cycle cell cached #CYCLE! and propagate. Good. If cycle existed and some dependent cache was not cleared? Should have been cleared when cycle created. If not, get should recompute? Could use validation.

Maybe simpler: On get, if value not cached, compute using an algorithm that ignores cache for nodes in a cycle? Need ensure #CYCLE! priority.

Could implement global cycle detection per get? For 5000 chain no cycles, topological O(n). For cycles, could detect. But repeated gets after cycle: cache #CYCLE! O(1).

Need parse AST and evaluation. Let's first design parser.

Tokenization:
Formula string starts '='. Need parse expr then trailing whitespace only. Whitespace allowed between tokens. Tokens: numbers, cell names, function names, operators + - * / ( ) , :.
Need distinguish CELL vs FUNC. Both letters. FUNC only SUM MIN MAX AVG (case-insensitive). But a cell name can be "SUM"? Cell names are letters+row number, so "SUM" without number is not a cell. In primary, if identifier letters followed by '(' and name in funcs -> function. If identifier letters+number -> cell. If identifier letters not followed by '(' and not number? Could be? Grammar primary only NUMBER | CELL | FUNC... So a bare word not func/cell is syntax error. But what about "SUM" as cell? invalid cell name (no row), so #ERROR!. If "sum" followed by '(' -> function. If "SUM1" is cell. If "SUM" followed by number? "SUM1" cell. If "SUM" alone then syntax error. If "sum(" function.
Need parse cell name in formula: letters A-Z? Case-insensitive. Row number >=1 no leading zeros? Spec cell names invalid include A0, A01. In formula, invalid cell name -> #ERROR!. So parse cell token: one or more letters followed by digits? Need ensure row number no leading zeros and >=1. If "A0" invalid, "A01" invalid. So regex. But tokenization: letters then digits. If digits start with 0 and length>1? invalid. If "A0" invalid. If "A1B" invalid because after digits letters? Tokenizer should not treat "A1B" as cell; maybe token letters A, number 1, letters B -> syntax error. Good.
Number token: digits ["." digits]. Should not allow leading plus? unary handles. Should not allow "1."? Grammar digits ["." digits], so "1." invalid. " .5" invalid? NUMBER requires digits before dot. So ".5" syntax error. "1e3" in formula? NUMBER grammar no exponent, so "1e3" would parse as number 1 then cell E3? trailing? syntax error. But set value non-formula can be float exponent. In formula, only decimal. Good.
Need handle whitespace. Could tokenize with regex scanning.

Parser iterative? Let's consider recursive descent with sys.setrecursionlimit? The formula could be long chain? 5000 chain is separate cells, each formula short. But a single formula could be deeply nested parentheses or long expression. Tests may include 5000 length expression? Requirement dependency chains 5000 cells, not formula depth. But to be safe, implement parser without recursion or set high recursionlimit. Since standard library only, can import sys and setrecursionlimit(1000000)? Is that allowed? It is standard library. But "without hitting Python's recursion limit" refers dependency chains, not necessarily formula. Setting recursionlimit could be okay but maybe not desired. We can implement iterative parser to be robust. But recursive descent simpler. Need final code reliable.

Let's think about evaluation iterative. We can represent AST as nested tuples. If parser recursive, AST depth maybe formula depth. Evaluation can be iterative over AST? Or we can evaluate AST recursively; if formula depth 5000 could hit. Could set recursionlimit high. But dependency chain 5000 with recursive evaluation would hit if not set. We can avoid recursion in evaluation across cells. But AST evaluation recursion for a formula with 5000 nested terms could hit. Could set recursionlimit to e.g. 1000000 to be safe. But Python C stack may crash if too high? 100000 maybe okay? But not guaranteed. Better implement iterative evaluation of AST too? Might be complex but doable.

Alternative: Instead of AST, parse formula into a flat list of operations / dependency cells, and evaluate iteratively using stacks. But functions/ranges complicate.

Could use recursive evaluation with sys.setrecursionlimit(1000000) and hope. But requirement explicitly dependency chains 5000 without hitting recursion limit. If we set recursionlimit high, recursive evaluation of 5000 chain might work but could be slow and risk stack overflow. Better iterative across cells. For AST, formulas likely not deeply nested. But we can also implement iterative AST evaluator to be safe.

Let's design an AST evaluator that is iterative using explicit stack, or transform AST to postfix? Functions with ranges. Could parse to AST and then evaluate recursively? Maybe okay if set recursionlimit. But let's aim robust: iterative evaluation of AST using a stack of operations. However functions require collecting arguments, ranges. Could be done.

Another approach: Parse formula into an executable closure? No eval. Could parse to AST and evaluate with recursive function but use sys.setrecursionlimit(1000000). For 5000 dependency chain, if evaluation of cell recursively calls get on dependency recursively, depth 5000. If recursionlimit 10000, maybe okay. But Python recursion 5000 might be okay if limit 10000, but C stack? Usually 5000 fine. But they specifically say must work without hitting recursion limit; setting limit maybe acceptable? But "standard library only" includes sys. However some environments may disallow changing? It's allowed. But safer to implement iterative.

Let's first outline data structures.

Cell name utilities:
- normalize: upper.
- is_valid_cell(name): regex fullmatch.
- col_to_index: A=1? For range. Use base26: A=1, B=2, ..., Z=26, AA=27. Function col_index(s): idx=0; for ch in s: idx=idx*26 + (ord(ch)-64). Return idx.
- index_to_col(idx): reverse.
- parse_cell_name: split letters/digits. Use regex ^([A-Za-z]+)([0-9]+)$; row=int(digits); if digits[0]=='0' invalid; row>=1. But for formula, maybe need token cell. We can use same.

Value classification in set:
def classify(value):
 if value == "": return None? But raw store? We'll store raw "" maybe delete.
 if value.startswith("="): formula.
 else:
   s=value.strip()
   if re.fullmatch(r'-?\d+', s): return int(s)
   try: f=float(s); if math.isfinite(f): return f
   except: pass
   return value

But if value is "  " (spaces) not empty, s="" ; int no, float('') fails, text original "  ". Good.
If value is "nan" float nan not finite -> text. "inf" -> text. "Infinity" -> text.
If value is "0x1" float fails -> text.
If value is "-0" int 0.
If value is "1_000"? int? regex digits no underscore, float('1_000')? Python float accepts underscores? float('1_000') = 1000.0? I think yes. Spec says if float(s) succeeds finite, value float. So "1_000" -> 1000.0. Good. But if s matches int regex? no. float succeeds. Good.
If value is " 1e3 " -> float 1000.0.
If value is "-1e3" -> -1000.0.
If value is "1e" float fails -> text.

Need store literal value? We can recompute from raw each time or store. For non-formula, value is deterministic. Could store in values cache? But set changes. We'll store maybe literal_value dict? Or compute on fly. For performance, store cell.value for literals? But if raw text, get should return text. We can store parsed object.

Cell object? Could use dicts:
- raw: dict name -> str (only non-empty? If set "" delete. get_raw returns raw.get(name,""))
- formula_ast: dict name -> AST or None? For formula; if parse error store special ErrorFormula? We can store parsed = dict name -> ParsedFormula object with ast or error. For non-formula, maybe None.
- literal: dict name -> value? Could compute from raw; but if raw text with spaces, need original. We can store literal value in parsed? Let's create Cell class? Simpler: dict cells: name -> Cell instance with raw, kind, ast, refs, literal. But many cells 5000, okay.

Maybe:
class _Cell:
  __slots__ = ('raw','kind','ast','refs','literal')
  kind: 'literal', 'formula', 'error'? But formula parse error kind 'formula_error'.
  refs: tuple of cell names direct dependencies.
  ast: for formula, root node; for literal None.
  literal: value for literal (int/float/str/None)

raw dict name -> _Cell? get_raw needs raw string. If cleared, delete. If never, absent.
values dict name -> computed value (int/float/str/None/error string). For cleared/never no value? get returns None. We can return values.get(name, None) but if cached None for cleared? If cell absent, None. If formula evaluates None? Formulas never return None except? Arithmetic on empty cells uses 0, so no None. Functions return number/error. Literal can be None only if cleared/never. So values can omit None. But for cache, if value None, can omit. get returns values.get(name) if name in values? But if value None, get should None. If absent, None. Need distinguish for invalidation? Not critical.

But if a formula evaluates to 0, values[name]=0. get returns 0.

Need dependents: dict name -> set of names.

Parsed refs: For formula, direct dependencies. Need include cells referenced in ranges. For a range, include every cell in rectangle? That can be large. But for dependency graph, yes. If range A1:ZZ100, 2600 refs. For 5000 chain no ranges. If many ranges, graph large. Could instead store range as special dependency and compute dependents differently? But set of all cells is straightforward.

But if range is huge, set will take long enumerating. Could optimize by not enumerating for refs? But then invalidation of range cells hard. Spec small. We'll enumerate.

Need parse function ranges: arg can be RANGE or expr. In grammar, RANGE only allowed as function argument. So in primary, if parse cell ':' cell, it's a range, but only if inside function arg. If outside function, #ERROR!. Parser needs context flag allow_range. In expr, primary cannot produce range. But arg can. How to implement? In parse_primary, if sees cell and next token ':' cell, and allow_range True, return Range node. If allow_range False, syntax error. But function call args parsed with allow_range True. In normal expr, allow_range False.

Need trailing garbage: after parsing expr, skip whitespace; if any token remains -> #ERROR!.

Parser representation:
Could use token list. Token types: 'num', 'cell', 'func', 'op', 'lparen', 'rparen', 'comma', 'colon'. But cell and func both identifier. We can tokenize identifiers: if followed by '(' and name in funcs -> func; else if matches cell -> cell; else maybe error token? But "SUM" not followed by '(' could be invalid identifier. We can tokenize as 'name' with text, parser decides. But for cell, need ensure valid. Let's design tokenizer that yields tokens with kind and value.

Scanning formula after '=':
i=0, n=len(s)
while i<n:
 skip spaces (maybe all whitespace? spec whitespace; use str.isspace)
 if digit or '.'? Number: digits then optional . digits. But NUMBER requires digits before dot. If '.' without digit, error token? We can produce 'bad'.
 if letter: read letters. Then if next char digit: read digits; token could be cell if valid else maybe 'bad'? But if letters is func and next '(' -> func. Need order: read identifier letters. Then look ahead:
   - if next char is digit: read digits; if letters+digit is valid cell -> 'cell'; else maybe 'bad' (e.g. A0, A01). But what if letters is "SUM" and next digit "1" -> cell SUM1 valid. Good. If letters "SUM" and next '(' -> func if in funcs else maybe 'name' (could be cell? no number, invalid). If letters not followed by digit or '(' -> 'name' invalid.
   - if next char '(' : if letters.upper() in FUNC_NAMES -> 'func'; else 'name' (unknown function? But could be cell? no number; syntax error. If unknown function followed by '(' should #ERROR! unknown function. Tokenizer can produce 'name' and parser error.)
   - else: 'name' (invalid)
 Operators: + - * / ( ) , :
 Whitespace: spaces, tabs, newline? use char.isspace().
Need token values:
- num: string or parsed? We can store string; parser can parse to int/float. NUMBER grammar digits . digits. If "3" -> int 3; "2.5" -> float 2.5. Could store value directly. But for AST, number node with value.
- cell: normalized name.
- func: upper name.
- op: symbol.
- bad: None.

But cell names case-insensitive. Tokenizer uppercase.

Potential ambiguity: formula "=A1: B2" range with whitespace between cell and colon? Grammar RANGE := CELL ":" CELL, whitespace allowed between tokens, so yes. Tokenizer sees cell, colon, cell.

Parser: We can implement recursive descent with tokens index.
Node types: use tuples:
('num', value)
('cell', name)
('bin', op, left, right)  # + - * /
('unary', op, operand) # + or -
('func', name, args) where args list of nodes; each arg either expr node or ('range', c1, c2)
('range', c1, c2) maybe only in func args.
('error', error_string) for parse error? Could return special.

But for evaluation, need collect refs. Could compute refs from AST after parse. For range, enumerate rectangle. For cell, add. For func, add refs of args. For bin, refs left/right.

Parser error: return None or error node. set stores parsed error. get returns #ERROR!.

Recursive parser functions:
def parse_formula(s):
 if not s.startswith('='): not formula (not called)
 tokens = tokenize(s[1:])
 if any bad: error
 parser = _Parser(tokens)
 try:
   node = parser.parse_expr()
   if parser.i != len(tokens): error
   return node
 except ParseError: error
But need allow range only in func args. parse_expr(allow_range=False). primary calls parse with allow_range.

Grammar:
expr := term (("+"|"-") term)*
term := unary (("*"|"/") unary)*
unary := "-" unary | "+" unary | primary
primary := NUMBER | CELL | FUNC "(" [arg ("," arg)*] ")" | "(" expr ")"
arg := RANGE | expr

Need precedence: unary higher than * /? Grammar term := unary (("*"|"/") unary)*, unary := "-" unary | primary. So -2*3 = (-2)*3. Good.
Need parse left-associative.

Recursive parser:
class _Parser:
  def __init__(tokens): self.toks=tokens; self.i=0
  def peek(self): ...
  def advance(self): ...
  def parse_expr(self, allow_range=False):
     node = self.parse_term(allow_range)
     while peek op + or -:
        op=advance
        right=self.parse_term(allow_range)
        node=('bin',op,node,right)
     return node
  def parse_term(self, allow_range=False):
     node=self.parse_unary(allow_range)
     while peek op * or /:
        op=advance
        right=self.parse_unary(allow_range)
        node=('bin',op,node,right)
     return node
  def parse_unary(self, allow_range=False):
     tok=peek
     if tok kind op and tok.value in '+-':
        advance
        operand=self.parse_unary(allow_range)
        return ('unary', tok.value, operand)
     return self.parse_primary(allow_range)
  def parse_primary(self, allow_range=False):
     tok=peek
     if tok is None: error
     if tok.kind == 'num': advance; return ('num', tok.value)
     if tok.kind == 'lparen': advance; node=parse_expr(allow_range=False? Inside parentheses is expr, not arg? But if parentheses inside function arg, can it contain range? Grammar arg := RANGE | expr. expr primary includes "(" expr ")". RANGE not allowed inside expr. So parentheses expr should not allow range. allow_range should remain False? If a function arg is parenthesized, it's expr, so no range inside. So parse_expr(allow_range=False). Then expect rparen.
     if tok.kind == 'cell':
        advance
        if allow_range and peek kind colon:
            advance colon
            tok2=peek
            if tok2 kind cell: advance; return ('range', tok.value, tok2.value)
            else error
        return ('cell', tok.value)
     if tok.kind == 'func':
        advance; expect lparen; parse args; expect rparen; return ('func', tok.value, args)
     if tok.kind == 'name': error unknown function/invalid
     error
  parse_func:
     args=[]
     if peek rparen: advance; return []
     while True:
        # arg := RANGE | expr. Need parse range if cell colon cell, else expr.
        if peek cell and next colon cell? We can call parse_arg(allow_range=True)
        arg = self.parse_arg()
        args.append(arg)
        if peek comma: advance; continue
        else break
     expect rparen
  parse_arg:
     if peek cell and i+1 colon and i+2 cell? But whitespace tokens no, token list. Could check. If so parse range. Else parse_expr(allow_range=False). But if expr starts with cell and then colon not immediately? Since tokens, if cell colon cell then range. If cell colon something else -> syntax error (range outside? Actually colon in expr not allowed; parse_expr will see colon trailing garbage? If allow_range False, primary cell returns, then parse_expr loop sees colon not +/-, returns, then func arg parser sees colon not comma/rparen -> error. Good.)
     Need if range corners invalid? tokenizer cell valid.

But tokenizer may produce cell token for "A1", colon, cell. Good.

Need unknown function: tokenizer 'func' only known; if unknown identifier followed by '(' as 'name', parse_primary error #ERROR!. If known function but syntax wrong (missing paren) error.

Need range outside function: If allow_range False and cell colon cell, parse_primary cell returns cell, then expr returns, then top-level trailing colon/cell -> error. Or if in parentheses, same. Good.

Potential issue: formula "=A1:B2" top-level: parse primary cell A1, allow_range False, then expr ends, parser.i at colon -> trailing garbage -> #ERROR!. Good.

Need parse cell validity in formula. Tokenizer can mark invalid cell as 'bad' or 'name'. If "A0" in formula, #ERROR!. If "A01" #ERROR!. If "1A" tokenizer number 1 then name A? trailing -> error. Good.

Now evaluation.

AST evaluation with dependencies/cycles.

We can first compute direct refs for each formula. For evaluation, need get values of referenced cells. If we use cached values, and if not cached compute them. Need cycle detection.

Simplest: implement get(cell):
  name=normalize
  if invalid raise
  cell = cells.get(name)
  if cell is None: return None
  if name in values: return values[name]
  return self._compute(name)

_compute(name): iterative evaluation of AST with dependency resolution.

Because we have cache and invalidation, maybe we can compute recursively over AST but use iterative for cell dependencies. Let's design robust iterative cell computation.

Option A: Use dependency graph topological sort for requested cell's uncomputed dependencies.
- Starting from requested cell, gather all transitive dependencies that are not cached? But if a dependency is cached with #CYCLE!, we can use it.
- Need detect cycles among uncomputed nodes. If cycle exists, all nodes in cycle and ancestors that depend on them should be #CYCLE!.
- If no cycles, evaluate nodes in topological order (dependencies first).
This avoids recursion and AST recursion? Still need evaluate each node's AST; can be recursive or iterative. But AST small.

How to gather and topologically sort iteratively:
We have graph refs: name -> tuple of deps (direct). Some deps may be absent? If formula references a cell that was never set? Is that allowed? Cell name valid but no raw. A referenced cell empty -> value None -> 0 in arithmetic; in function range ignored. Dependency on never-set cell? Should we include in refs? If formula references A1 but A1 never set, A1 is a cell (empty). Changing A1 later should affect formula. So refs should include all valid cell names referenced, even if absent. dependents map should include formula cell as dependent of those cells. But if cell absent, no _Cell. We can still have dependents entries. When set a previously absent cell, need invalidate dependents. Good.
Thus graph nodes can be names not in cells (empty). But get on absent returns None. For computation, a dep absent has value None. No need compute. But for cycle detection, absent cells cannot have formulas, so no outgoing refs. They are leaves.

For requested cell, we need compute if formula. Its deps may be absent or present. If dep present and cached, use. If dep present and not cached, need compute dep first. If dep absent, value None.

Topological computation for a set of nodes:
- We can do iterative DFS to get postorder of uncomputed formula cells.
- Maintain stack of (name, state/index?) to traverse deps.
- But if we just need values for all uncomputed deps, we can collect all uncomputed present cells reachable from requested, then topological sort. If cycle, handle.

Algorithm compute_requested(start):
  # If start cached, return.
  # We'll perform iterative DFS to produce postorder of nodes that need computation (present formula cells not cached). Leaves absent/literal? Literals don't need compute? We can compute literal directly without graph? But if literal cell is dependency, value known. If literal not cached, we can set cache. No deps.
  # For formula cells, need deps.
  # Need detect cycles. Use states: 0=unvisited, 1=visiting, 2=done for this computation.
  # But we have global values cache; some nodes done. We can treat cached as done.
  # Use stack for DFS: (name, iterator over deps?) or simpler collect reachable and then Kahn? Let's think.

DFS with states:
  stack = [(start, 0)]? Need process deps one by one.
  states = {start:1}
  order = []  # postorder of nodes to evaluate
  error_cycle = None
  while stack:
    name, idx = stack[-1]
    if idx == 0 and name not in cells? Actually we only push present formula cells? start present formula. Deps absent skip.
    deps = refs[name]
    if idx < len(deps):
       dep = deps[idx]
       stack[-1] = (name, idx+1)
       # if dep cached or absent or literal? If dep is present formula not cached, need push if not visiting/done.
       if dep in values: continue
       dep_cell = cells.get(dep)
       if dep_cell is None: continue
       if dep_cell.kind == 'literal': continue? We can compute literal and cache maybe. But literal value known; no need push. But to cache, can set values[dep]=literal. But if literal not cached, and requested depends on it, we can just use literal. Caching optional. For invalidation, literal cells cleared on set; no need.
       if dep_cell.kind == 'formula_error': continue? It has no deps? Parse error formula has refs maybe? It should not depend? If parse error, value #ERROR! independent of deps? But formula may have refs parsed? If parse error, we might not know refs. Should it depend on cells? Since formula cannot be parsed, no dependencies? But if set later a cell that was in unparsed formula? Can't know. Spec: set never raises; errors show in get. If formula syntax error, get #ERROR!. If later cells change, still #ERROR!. So no dependencies. Good.
       if dep_cell.kind == 'formula':
          state = states.get(dep)
          if state is None:
             states[dep]=1; stack.append((dep,0))
          elif state == 1:
             # cycle detected. Need handle.
          else: # done, already in order? continue
    else:
       stack.pop()
       states[name]=2
       order.append(name)

If cycle detected when dep is visiting (back edge). In DFS, this means there is a cycle in the subgraph reachable from start. Need set all nodes in cycle? And ancestors? We can maybe abort and set #CYCLE! for all nodes currently in stack that are reachable from cycle? Simpler: if any cycle detected in reachable subgraph, then any node that depends on cycle (including all nodes in stack from cycle node up to start) should be #CYCLE!. But what about other branches not depending on cycle? If start depends on both cycle and normal, #CYCLE! priority, so start #CYCLE!. For nodes in stack, all are ancestors of the cycle? In DFS, when back edge to visiting node dep, the current stack contains path from start to current node, and dep is somewhere in stack. All nodes in stack from dep to top are in cycle or depend on cycle? Actually nodes below dep (toward start) depend on dep, so #CYCLE!. Nodes in stack above dep are in cycle path. All stack nodes should be #CYCLE!. What about other already processed branches (done) that do not depend on cycle? They can be evaluated normally. But if they are dependencies of cycle nodes? If a cycle node depends on a done branch, that branch's value normal, but cycle node #CYCLE!. Done branch cache can remain normal. If a done branch depends on a cycle node? It couldn't be done before cycle node if cycle node uncomputed? It might have been computed via another path before encountering cycle? Example start depends on A and B; A depends on C; B depends on C; C depends on B cycle. DFS order: start -> A -> C -> B -> C (back). Stack [start,A,C,B]. Cycle B-C. A depends on C, so #CYCLE!. start #CYCLE!. Done branches none. If there was D done independent, okay.
But if a node was marked done (popped) and later found to depend on cycle? In DFS, a node is done after all its deps processed. If one dep was a cycle node that was visiting? It wouldn't be done until cycle node done. If cycle node is in stack, not done. So done nodes don't depend on uncomputed cycle nodes. They may depend on cached #CYCLE! nodes (if cycle existed before), in which case their value should #CYCLE! and we can compute via propagation. If a cached #CYCLE! dep, we don't push; but if start depends on it, start should #CYCLE!. We can detect when evaluating AST: if any dep value #CYCLE!, result #CYCLE!. Good.

If cycle detected, we need assign #CYCLE! to all nodes in current stack? And maybe to any nodes in order (done) that depend on them? Done nodes shouldn't depend on stack nodes. But what about start's other dependencies that are done and normal; start still #CYCLE!. We can just set all nodes in stack to #CYCLE!, and also start? start in stack. Then for any other reachable nodes not in stack? If they depend on stack nodes, they would be ancestors? In DFS, if a node depends on a stack node but is not in stack, impossible? Could be cross edge to visiting node from a different branch? Example start deps A,B. A done, B visiting? DFS processes A fully then B. If A depends on B, B would not be done before B? Actually start processes A first: A depends on B, B unvisited, push B, maybe cycle. So A not done until B done. If B was already visiting from another path? In DFS, a node can be visited once. Cross edge to visiting indicates cycle. Any node with edge to visiting is on current stack path? In directed DFS, if edge to gray node, target is ancestor in stack. The source is in stack. So all affected are stack nodes. Good.

But if cycle exists among cached nodes? We won't detect because cached. But their values should already #CYCLE! if computed correctly. If invalidation failed, could be stale. We can trust invalidation.

After DFS without cycle, evaluate order (postorder) by evaluating AST using dep values (which should be cached or literal/absent). Store values. Then return values[start].

But if cycle detected, we need set values for stack nodes to #CYCLE!. What about nodes in order (done) that depend on stack nodes? As argued none. But what about start if not in stack? start always in stack. Good. Need also maybe set values for all nodes in cycle? stack includes them. Good.
But what about nodes that depend on a cycle node but were not reachable from start? They should also be #CYCLE!, but get on them later will compute and detect cycle or see cached #CYCLE!. If cycle node value set #CYCLE!, and dependent not computed, later get will use dep #CYCLE! and propagate. If dependent had stale cache normal from before cycle created, invalidation should have cleared it when cycle created. If not, problem. We'll ensure invalidation.

However, our DFS states are local. If during computation we encounter a dep that is visiting (cycle), we set stack nodes #CYCLE!. But we may have already computed some done nodes that are dependencies of stack nodes. Those done nodes may be in values normal. That's okay. But if a done node is actually part of a cycle? It can't be part of cycle if done, because cycle would have been detected when its dep was visiting? Let's test: start->A, A->B, B->A. DFS start push A push B, B dep A visiting => cycle. stack [start,A,B]. None done except maybe start? no. Good.
If cycle among deps but one node already cached #CYCLE! from previous, we don't push; no cycle detection, but evaluation propagates #CYCLE!. Good.

But what if a node in stack has a dep that is cached with a non-#CYCLE! error, and also a cycle? #CYCLE! priority. If we detect cycle, set stack #CYCLE! overriding. Good.

Need evaluate AST for nodes in order. Since we have values for deps (some may be #CYCLE! if cycle? In no-cycle case, no #CYCLE! from current detection, but could be cached #CYCLE! from existing cycle. Then evaluation should propagate #CYCLE!. If a dep is #CYCLE!, node value #CYCLE! even if no new cycle. Good.

But if a dep is uncomputed formula and not in order? All reachable uncomputed formula deps should be in order. Absent/literal values known.

Need handle literal deps: If dep present literal not cached, we can either cache it or compute value via cell.literal. For evaluation, get_value(dep) can return cell.literal if not in values. But for consistency, maybe cache literals on set. We can set values for literal cells on set? Then get O(1). But if literal cell cleared, delete. For formula, values computed. Let's maintain values for all cells including literals? On set, we can set values[name] = literal if kind literal. But if literal is None (cleared) we delete. For non-formula text/int/float, value known. This simplifies. For formula parse error, values[name] = #ERROR! maybe? But if formula parse error, set can cache #ERROR!. However if formula parse error but contains refs? We don't track refs; value independent. We can set values[name]=#ERROR!. Then get returns. If later set changes? set will clear. Good. But if formula parse error due to invalid cell name? no refs. Good.

For formula, on set we don't know value; clear values.

Thus get_value(dep): if dep in values: return values[dep]; else cell=cells.get(dep); if cell is None: return None; else if literal: return cell.literal (should be in values if we cache); else if formula_error: return #ERROR!; else uncomputed formula -> should not happen for deps of order? But for AST evaluation of a node, all formula deps should have been computed and cached. If not, maybe due to absent? We can fallback compute? But to be safe, if uncomputed formula, we could call _compute(dep) recursively? But we want iterative. In topological order, should be cached.

Need build refs for formula. For parse error, refs empty.

Now AST evaluation iterative? We can evaluate AST recursively for each node. If AST depth moderate. But to be safe, implement iterative AST evaluator? Let's examine complexity. Formula AST evaluation needs access to cell values. It must follow error propagation left-to-right. For binary ops, evaluate left then right; if left error, return it (except #CYCLE! priority? If left #CYCLE!, return #CYCLE!; if right would be #CYCLE! but left other error? Spec #CYCLE! priority: if cell depends on cycle, #CYCLE! even if other error earlier? Example formula =A+B where A text (#VALUE!) and B cycle. Evaluation left-to-right would first encounter #VALUE!, but #CYCLE! priority says result #CYCLE! because depends on cycle. So simple left-to-right error propagation must override with #CYCLE! if any dependency is cycle? Need handle.

Spec: Error propagation: operands and function arguments are evaluated left to right; the first error encountered is the result. A cell whose formula refers to an error cell gets that error. #CYCLE! takes priority: every cell in a cycle, and every cell that (directly or indirectly) depends on a cell in a cycle, evaluates to #CYCLE!.

Thus if a cell depends on a cycle (anywhere in formula), result #CYCLE! regardless of other errors. Our topological computation can detect if any transitive dep is #CYCLE! (cached or detected) and set #CYCLE!. But if evaluating AST left-to-right, and left error #VALUE!, right dep #CYCLE!, we need return #CYCLE!. So evaluation should perhaps first know if any dependency (transitive) is #CYCLE!. Or during evaluation, if any operand value is #CYCLE!, return #CYCLE! even if another error already seen? But left-to-right first error would be #VALUE! if left evaluated first. To satisfy priority, we need override: if any evaluated operand/arg/range cell is #CYCLE!, final #CYCLE!. Could evaluate all operands? But error propagation says first error encountered normally, but #CYCLE! priority. We can implement by treating #CYCLE! as absorbing: if any subexpression value is #CYCLE!, result #CYCLE!, even if other errors. But does this violate first error for non-cycle? For non-cycle, if left #VALUE!, right #DIV/0!, return #VALUE! (first). If left #DIV/0!, right #VALUE!, return #DIV/0!. If left #CYCLE!, right #VALUE!, return #CYCLE! (priority). If left #VALUE!, right #CYCLE!, need return #CYCLE! despite left first. So evaluator must continue checking for #CYCLE! or pre-detect cycle dependency.

Easiest: Before evaluating formula, determine if the cell depends (transitively) on any cell whose value is #CYCLE! or is in a cycle. If yes, return #CYCLE!. Our topological computation can know if any dep value #CYCLE!. But if a dep is uncomputed and part of new cycle, we set stack #CYCLE! before evaluating; then node value #CYCLE!. For a node not in stack but depends on cycle cached, dep value #CYCLE!. We can in evaluation propagate #CYCLE! as absorbing: when evaluating any subexpression, if value == CYCLE, return CYCLE immediately? But if left #VALUE! then right CYCLE, if we return immediately on left #VALUE!, we'd miss right. So need not return on non-cycle error if there might be cycle later. Could evaluate all subexpressions to see if any CYCLE, but that may violate first error for non-cycle? If no CYCLE, we need first error in left-to-right. We can evaluate left-to-right, but if encounter non-cycle error, we still need know if later parts contain CYCLE. Could continue evaluating remaining parts only to check CYCLE? Or precompute cycle dependency.

Precompute: For each formula cell, if any transitive dependency has value #CYCLE! (or is in a cycle being computed), result #CYCLE!. We can compute a boolean has_cycle_dep during topological order. Since values of deps known, if any dep value == #CYCLE! then has_cycle_dep True. But if a dep is a range containing a cycle cell, need inspect range cells. If any cell in range value #CYCLE!, has_cycle_dep True. For function args expressions, if arg value #CYCLE!, etc. Actually if any referenced cell (direct or in range) transitive #CYCLE!, then cell depends on cycle. We can determine by evaluating AST but with cycle absorbing.

Maybe simpler: During evaluation, define a function eval_node(node) that returns value, but with a special rule: if any subexpression evaluates to CYCLE, the whole node returns CYCLE, overriding other errors. To achieve this without evaluating everything twice, we can evaluate left-to-right but if we get a non-cycle error, we still need scan remaining subexpressions for CYCLE. We can implement eval_node to always fully evaluate all subexpressions (ignoring early error) to detect CYCLE, but also track first non-cycle error. However for performance, evaluating all subexpressions even after error could be costly but formulas small. But for ranges, if error early, still need scan whole range for CYCLE? If #CYCLE! priority, yes if any cell in range cycle. But if range contains non-cycle error and later cycle, return cycle. If range contains cycle and later non-cycle error, return cycle. So need scan all numbers/errors? For SUM, if any cell in range is CYCLE, result CYCLE; else if any error (non-cycle) first? Spec: if a cell in range holds an error, function returns that error. If multiple errors, first in range order? But if one is CYCLE, priority. So need scan entire range to find CYCLE; if none, return first non-cycle error; else compute. This may require full range scan anyway for sum/min/max/avg (to aggregate numbers). For SUM, we need scan all numbers to sum; if encounter error, we could stop if no cycle? But to know no cycle later, need scan all? If we stop at first non-cycle error, but later cycle exists, should return cycle. So must continue scanning for cycle after error. But if we are summing, we can continue. For MIN/MAX/AVG, also scan all. So full range scan natural.

For binary op: if left non-cycle error, we still need evaluate right to check for CYCLE? But if right is a simple cell with non-cycle error, no cycle; return left error. If right is a range containing cycle, need cycle. So yes evaluate right (or at least check for cycle). But if left is CYCLE, can return CYCLE immediately? Since priority, no need evaluate right? But if left CYCLE, result CYCLE regardless. However for dependency invalidation, evaluating right not needed. But for correctness of side effects none. Could return CYCLE immediately. But if left CYCLE due to dep, right might be uncomputed? If we return early, we might not compute right, but value cached CYCLE. That's okay. But if right is part of a new cycle not yet detected? Left CYCLE means cell depends on cycle, result CYCLE. Right uncomputed maybe part of another cycle? Not relevant. But for computing other cells? We are computing this cell only; no need. However our topological order computes dependencies before node; if right is a dependency, it should already be computed (unless absent/literal). So no uncomputed. If right is a subexpression with cell deps, all deps computed. So okay.

But if left is non-cycle error, and right evaluation is expensive, we still must evaluate to detect CYCLE. Could optimize by precomputing has_cycle_dep for node from refs? If we know node's transitive deps include cycle, return CYCLE before evaluating. That avoids extra. How to know? During topological computation, for each node, after deps computed, we can check if any direct dep value is CYCLE or if any direct dep is a formula whose value CYCLE? Direct dep value enough because if dep depends on cycle, its value CYCLE. For ranges, direct refs include all cells in range; if any of those values CYCLE, then has cycle. But direct refs are cells, not transitive? If a range cell's value CYCLE, yes. If a direct dep cell value CYCLE, yes. So before evaluating AST, we can check direct refs values? But formula may have a function range; refs include all cells. If any ref value CYCLE, then node depends on cycle. Also if a ref is a cell whose value CYCLE. That's sufficient: if any direct dependency's value is CYCLE, node depends on a cycle (because that dep is in cycle or depends on cycle). Since values of deps are final. Thus we can set node CYCLE without evaluating AST. But what if a subexpression references a cell not in direct refs? All cell references are in refs. Ranges include all cells. So yes.

But if a direct dep value is CYCLE, node should CYCLE. So in compute_node, before AST eval, if any ref value == CYCLE: values[name]=CYCLE. This handles priority and avoids evaluating. However, if a formula has no direct refs? no cycle. If a dep is uncomputed? In topological order, deps computed. Good.

What about a formula that references a cell with value CYCLE but that cell is not in refs because parse error? Parse error no refs, value #ERROR!, not CYCLE. Good.

Thus evaluation can use normal left-to-right first error for non-cycle, because if any dep CYCLE we already returned CYCLE. But need be careful: A dep value CYCLE may be due to a cycle that is broken? Values updated on set. Good.

For functions ranges, if any cell in range CYCLE, that cell is in refs, so precheck catches. Good.

For unary/binary, precheck direct refs catches any cell in formula. But what if a formula has a number that is result of division by zero? Not dep. No cycle.

So compute_node:
  if any ref in values and values[ref]==CYCLE: values[name]=CYCLE; return
  else evaluate AST normally (left-to-right first error). Since no dep CYCLE, no subexpression will be CYCLE? Wait a subexpression could be a function whose argument is a range; all cells in range are refs, precheck catches. A subexpression could be a cell; ref catches. A subexpression could be a function with expression arg referencing cell; refs include. So no CYCLE. Good.

But what about a dep value CYCLE but dep not in values? Shouldn't; deps computed. If dep absent None. If dep literal cannot CYCLE. If dep formula_error #ERROR!. Good.

Thus we can maintain #CYCLE! priority.

Now topological computation with cycle detection: If new cycle among uncomputed nodes, we set stack nodes CYCLE. But what about a node in order (done) that has a direct ref to a stack node? Impossible as argued. What about a node in order that has a range ref to a stack node? Range refs are direct refs; if it had ref to stack node, it would depend on it and not be done before it. So okay.

But precheck for direct refs CYCLE when evaluating done nodes? If a done node was computed before a cycle was detected in a later branch? Could it have a ref to a node that later becomes CYCLE? If it was done, its refs were computed before it. If one ref later becomes CYCLE due to a cycle discovered after the done node was computed, that means the ref was uncomputed at time done? But done node's refs must have been done before it. So ref cannot later become CYCLE. Unless ref was cached with normal value but later invalidated? In a single _compute, values not invalidated. So okay.

Need handle cached CYCLE deps: If a node's direct ref value CYCLE, set node CYCLE without evaluating. Good.

Now, how to compute direct refs and precheck efficiently? For each formula, refs tuple. In topological order, for each name, we can loop over refs to check CYCLE. If refs large (range), O(size). Evaluation of function also loops over range; could double. For performance, maybe okay. For 5000 chain refs size 1. For ranges, function evaluation loops anyway. We can combine: during AST evaluation, if no precheck, but for priority need. Could precheck only if there is any CYCLE? We can maybe maintain a set of cycle cells? But values check. For large ranges, precheck loops over all refs, then function loops again -> 2x. Could be okay. But if range huge, maybe issue. We can optimize by in function evaluation, if any CYCLE encountered, return CYCLE; but priority over earlier non-cycle error requires continue? If precheck not done, need full scan. Since function scans full range for aggregation anyway, it can detect CYCLE. For binary ops, need evaluate right after left error to detect CYCLE; could be extra. But formulas small. Precheck direct refs may be simplest.

But direct refs for a range include all cells; precheck loops all. Function evaluation loops all again. Could avoid precheck for nodes with no CYCLE? We don't know. Maybe maintain values and if any ref CYCLE. Could check only if there is a CYCLE value in refs by using a set of cycle cells? Maintain cycle_cells set? Then precheck could be any(ref in cycle_set) but still loop refs. Could use if refs small. Not critical.

Alternative: In AST evaluation, implement cycle absorbing by continuing after non-cycle errors. Then no precheck needed. But for binary op, if left non-cycle error, evaluate right only to check CYCLE? Could be complex. Precheck easier.

Need ensure if a formula depends on a cycle indirectly through a dep whose value CYCLE, precheck direct refs catches because dep value CYCLE. Good.

Now, invalidation and cache with cycles.

Let's detail set operation.

Sheet.__init__:
 self.raw = {}  # name -> str? maybe cells dict
 self.cells = {} # name -> _Cell
 self.values = {} # name -> value (not None)
 self.dependents = {} # name -> set[str]

def _normalize(name): return name.upper()
def _validate(name): if not regex: raise ValueError

set(cell, value):
  name = _normalize(cell); validate.
  old_cell = self.cells.get(name)
  old_refs = old_cell.refs if old_cell else ()
  # Remove old from dependents of old_refs
  for d in old_refs:
      s = self.dependents.get(d)
      if s is not None:
          s.discard(name)
          if not s: del self.dependents[d]
  # Clear old value
  self.values.pop(name, None)
  # Delete old cell? We'll create new.
  # Update raw: if value == "": clear
  if value == "":
      # remove cell
      if name in self.cells: del self.cells[name]
      # raw? cells raw gone. get_raw returns ""
      # Need update dependents? Already removed old refs. New refs empty.
      # Invalidate transitive dependents of name? x's value changed from old to None. Need clear dependents of name.
      self._invalidate(name)
      return
  # Parse/classify
  if value.startswith("="):
      parsed = self._parse_formula(value)
      refs = parsed.refs if not error else ()
      kind = 'formula' if parsed.ok else 'formula_error'
      ast = parsed.ast if ok else None
      literal = None
  else:
      literal = self._literal_value(value)
      kind = 'literal'
      refs = ()
      ast = None
  # create cell
  cell = _Cell(raw=value, kind=kind, ast=ast, refs=refs, literal=literal)
  self.cells[name]=cell
  # update dependents for new refs
 

## content


