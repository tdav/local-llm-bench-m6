"""Hidden tests for task B. Usage: python tests_b.py <solution.py>  -> prints JSON {passed, total, failures}."""
import importlib.util
import json
import sys
import time


def load(path):
    spec = importlib.util.spec_from_file_location("solution", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def same(a, b):
    return type(a) is type(b) and (a == b or (isinstance(a, float) and abs(a - b) < 1e-9))


def raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    except Exception:
        return False
    return False


def cases(m):
    S = m.Sheet

    def sheet(**cells):
        s = S()
        for k, v in cells.items():
            s.set(k, v)
        return s

    yield "const int", lambda: same(sheet(A1="42").get("A1"), 42)
    yield "const neg int", lambda: same(sheet(A1="-7").get("A1"), -7)
    yield "const float", lambda: same(sheet(A1="2.5").get("A1"), 2.5)
    yield "const exp float", lambda: same(sheet(A1="1e3").get("A1"), 1000.0)
    yield "const strip", lambda: same(sheet(A1=" 12 ").get("A1"), 12)
    yield "const text", lambda: same(sheet(A1="hello").get("A1"), "hello")
    yield "const nan is text", lambda: same(sheet(A1="nan").get("A1"), "nan")
    yield "text looks like error", lambda: same(sheet(A1="#DIV/0!").get("A1"), "#DIV/0!") and same(sheet(A1="#DIV/0!", B1="=A1+1").get("B1"), "#VALUE!")
    yield "empty is None", lambda: S().get("B7") is None
    yield "get_raw", lambda: sheet(A1="=1+2").get_raw("a1") == "=1+2" and S().get_raw("C3") == ""
    yield "case insensitive", lambda: same(sheet(a1="5").get("A1"), 5)
    yield "bad names", lambda: all(raises(S().get, n) for n in ["1A", "A0", "A01", "A", "A1B", ""]) and raises(S().set, "A0", "1")
    yield "multi-letter col", lambda: same(sheet(AA3="4", B1="=AA3*2").get("B1"), 8)
    yield "precedence", lambda: same(sheet(A1="=2+3*4").get("A1"), 14)
    yield "parens", lambda: same(sheet(A1="=(2+3)*4").get("A1"), 20)
    yield "unary", lambda: same(sheet(A1="=-2*-3").get("A1"), 6) and same(sheet(A1="=--2").get("A1"), 2) and same(sheet(A1="=+5").get("A1"), 5)
    yield "left assoc", lambda: same(sheet(A1="=10-3-2").get("A1"), 5) and same(sheet(A1="=8/4/2").get("A1"), 1.0)
    yield "division float", lambda: same(sheet(A1="=6/3").get("A1"), 2.0)
    yield "int stays int", lambda: same(sheet(A1="=2*3+1").get("A1"), 7)
    yield "float literal", lambda: same(sheet(A1="=1.5*2").get("A1"), 3.0)
    yield "whitespace", lambda: same(sheet(A1="=  1 +\t2 ").get("A1"), 3)
    yield "refs", lambda: same(sheet(A1="3", A2="4", A3="=A1*A2").get("A3"), 12)
    yield "lowercase ref", lambda: same(sheet(A1="3", B1="=a1+1").get("B1"), 4)
    yield "empty ref is 0", lambda: same(sheet(A1="=B9+1").get("A1"), 1)
    yield "text ref value err", lambda: same(sheet(A1="x", B1="=A1+1").get("B1"), "#VALUE!")
    yield "div zero", lambda: same(sheet(A1="=1/0").get("A1"), "#DIV/0!") and same(sheet(A1="=1/B5").get("A1"), "#DIV/0!")
    yield "syntax errors", lambda: all(sheet(A1=f).get("A1") == "#ERROR!" for f in ["=", "=1+", "=(1", "=1)", "=FOO(1)", "=A1:B2", "=2 3", "=A01", "=1$", "=SUM(1,)"])
    yield "set never raises", lambda: sheet(A1="=((((").get("A1") == "#ERROR!"
    yield "error propagates", lambda: same(sheet(A1="=1/0", B1="=A1+1", C1="=B1*2").get("C1"), "#DIV/0!")
    yield "first error wins", lambda: same(sheet(A1="=1/0", B1="x", C1="=B1+A1").get("C1"), "#VALUE!") and same(sheet(A1="=1/0", B1="x", C1="=A1+B1").get("C1"), "#DIV/0!")
    yield "sum range", lambda: same(sheet(A1="1", A2="2", B1="3", B2="4", C1="=SUM(A1:B2)").get("C1"), 10)
    yield "range reversed", lambda: same(sheet(A1="1", A2="2", B1="3", B2="4", C1="=sum(B2:A1)").get("C1"), 10)
    yield "range ignores text/empty", lambda: same(sheet(A1="1", A2="hi", A4="5", B1="=SUM(A1:A5)").get("B1"), 6)
    yield "range error", lambda: same(sheet(A1="1", A2="=1/0", B1="=SUM(A1:A3)").get("B1"), "#DIV/0!")
    yield "func expr args", lambda: same(sheet(A1="2", B1="=SUM(A1*3, 4, 1.5)").get("B1"), 11.5)
    yield "func expr text err", lambda: same(sheet(A1="hi", B1="=SUM(A1)").get("B1"), "#VALUE!")
    yield "min max", lambda: same(sheet(A1="5", A2="-3", A3="9", B1="=MIN(A1:A3)", B2="=MAX(A1:A3, 20)").get("B1"), -3) and same(sheet(A1="5", B2="=MAX(A1:A3, 20)").get("B2"), 20)
    yield "min max empty", lambda: same(sheet(B1="=MIN(A1:A3)").get("B1"), 0) and same(sheet(B1="=MAX()").get("B1"), 0)
    yield "sum empty", lambda: same(sheet(B1="=SUM()").get("B1"), 0)
    yield "avg", lambda: same(sheet(A1="2", A2="4", B1="=AVG(A1:A2)").get("B1"), 3.0)
    yield "avg empty", lambda: same(sheet(B1="=AVG(A1:A3)").get("B1"), "#DIV/0!")
    yield "nested funcs", lambda: same(sheet(A1="1", A2="2", B1="=SUM(MAX(A1:A2), MIN(A1:A2)) * 2").get("B1"), 6)
    yield "self cycle", lambda: same(sheet(A1="=A1+1").get("A1"), "#CYCLE!")
    yield "two cycle", lambda: (lambda s: same(s.get("A1"), "#CYCLE!") and same(s.get("B1"), "#CYCLE!"))(sheet(A1="=B1", B1="=A1"))
    yield "cycle dependents", lambda: same(sheet(A1="=B1", B1="=A1", C1="=A1+1", D1="=SUM(C1:C1)").get("D1"), "#CYCLE!")
    yield "cycle via range", lambda: same(sheet(A1="=SUM(A1:A3)").get("A1"), "#CYCLE!")
    yield "cycle priority", lambda: same(sheet(A1="=1/0", B1="=C1", C1="=B1", D1="=A1+B1").get("D1"), "#CYCLE!")
    yield "non-cycle neighbor", lambda: same(sheet(A1="=B1", B1="=A1", C1="7", D1="=C1*2").get("D1"), 14)

    def recalc():
        s = sheet(A1="1", A2="=A1*10")
        ok = same(s.get("A2"), 10)
        s.set("A1", "5")
        ok = ok and same(s.get("A2"), 50)
        s.set("A1", "")
        return ok and same(s.get("A2"), 0) and s.get("A1") is None

    yield "recalc", recalc

    def break_cycle():
        s = sheet(A1="=B1", B1="=A1", C1="=A1+1")
        ok = s.get("C1") == "#CYCLE!"
        s.set("B1", "5")
        ok = ok and same(s.get("A1"), 5) and same(s.get("C1"), 6)
        s.set("B1", "=C1")
        return ok and s.get("A1") == "#CYCLE!"

    yield "break and create cycle", break_cycle

    def formula_to_const():
        s = sheet(A1="=1/0", B1="=A1")
        ok = s.get("B1") == "#DIV/0!"
        s.set("A1", "3")
        return ok and same(s.get("B1"), 3)

    yield "fix error", formula_to_const

    def long_chain():
        s = S()
        s.set("A1", "1")
        for i in range(2, 5001):
            s.set(f"A{i}", f"=A{i-1}+1")
        ok = same(s.get("A5000"), 5000)
        s.set("A1", "10")
        t = time.time()
        for _ in range(200):
            v = s.get("A5000")
        ok = ok and same(v, 5009) and same(s.get("A2500"), 2509)
        return ok and time.time() - t < 1.0

    yield "long chain 5000", long_chain


def main():
    m = load(sys.argv[1])
    passed, failures = 0, []
    all_cases = list(cases(m))
    for name, fn in all_cases:
        try:
            ok = bool(fn())
        except Exception as e:  # noqa: BLE001
            ok = False
            name = f"{name} ({type(e).__name__})"
        if ok:
            passed += 1
        else:
            failures.append(name)
    print(json.dumps({"passed": passed, "total": len(all_cases), "failures": failures}))


if __name__ == "__main__":
    main()
