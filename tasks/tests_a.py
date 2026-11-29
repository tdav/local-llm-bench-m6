"""Hidden tests for task A. Usage: python tests_a.py <solution.py>  -> prints JSON {passed, total, failures}."""
import importlib.util
import json
import sys


def load(path):
    spec = importlib.util.spec_from_file_location("solution", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def raises(fn, *args, exc=(ValueError,)):
    try:
        fn(*args)
    except exc:
        return True
    except Exception:
        return False
    return False


def cases(m):
    p, f = m.parse_duration, m.format_duration
    yield "unit basic", lambda: p("1h30m") == 5400
    yield "unit spaces", lambda: p("2d 4h") == 187200
    yield "unit upper", lambda: p("45S") == 45
    yield "unit zero part", lambda: p("1w 0d 3s") == 604803
    yield "unit all", lambda: p("1w1d1h1m1s") == 694861
    yield "unit leading zeros", lambda: p("007m") == 420
    yield "unit outer ws", lambda: p("  3m \n") == 180
    yield "unit big", lambda: p("100000h") == 360000000
    yield "unit multi spaces", lambda: p("1h   2m\t3s") == 3723
    yield "clock hms", lambda: p("1:30:00") == 5400
    yield "clock ms big", lambda: p("90:00") == 5400
    yield "clock ms small", lambda: p("0:05") == 5
    yield "clock big hours", lambda: p("100:00:00") == 360000
    yield "clock 59", lambda: p("0:59:59") == 3599
    yield "err empty", lambda: raises(p, "")
    yield "err spaces", lambda: raises(p, "   ")
    yield "err negative", lambda: raises(p, "-5s")
    yield "err decimal", lambda: raises(p, "1.5h")
    yield "err unknown unit", lambda: raises(p, "3y")
    yield "err repeated", lambda: raises(p, "1h2h")
    yield "err order", lambda: raises(p, "30m1h")
    yield "err no unit", lambda: raises(p, "42")
    yield "err no number", lambda: raises(p, "h")
    yield "err space inside", lambda: raises(p, "1 h")
    yield "err clock mm range", lambda: raises(p, "1:60:00")
    yield "err clock ss range", lambda: raises(p, "1:60")
    yield "err clock digits", lambda: raises(p, "1:5")
    yield "err clock 3 digits", lambda: raises(p, "1:300")
    yield "err clock too many", lambda: raises(p, "1:00:00:00")
    yield "err mixed", lambda: raises(p, "1h 0:30")
    yield "err non-ascii digit", lambda: raises(p, "١h")
    yield "err not str", lambda: raises(p, 5, exc=(ValueError, TypeError))
    yield "err trailing junk", lambda: raises(p, "5m x")
    yield "fmt zero", lambda: f(0) == "0s"
    yield "fmt basic", lambda: f(5400) == "1h 30m"
    yield "fmt all", lambda: f(694861) == "1w 1d 1h 1m 1s"
    yield "fmt 59", lambda: f(59) == "59s"
    yield "fmt week", lambda: f(604800) == "1w"
    yield "fmt big", lambda: f(10 * 604800 + 5) == "10w 5s"
    yield "fmt negative", lambda: raises(f, -1)
    yield "fmt bool", lambda: raises(f, True, exc=(TypeError,))
    yield "fmt float", lambda: raises(f, 5.0, exc=(TypeError,))
    yield "fmt str", lambda: raises(f, "5", exc=(TypeError,))
    yield "roundtrip", lambda: all(p(f(n)) == n for n in list(range(0, 4000, 7)) + [604799, 694861, 10**9 + 7])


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
