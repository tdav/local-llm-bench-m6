#!/usr/bin/env python3
"""Benchmark every local model one after another.

  python3 run_all.py                 # all models from models.json
  python3 run_all.py lfm-3-coder-1.7b qwen3.8-27b-pi   # only these
  python3 run_all.py --quick NAME    # smoke test: short speed probe + task A only

Each model gets: load -> warmup -> speed probe (~16K prompt) -> long-context needle test
(~85% of its context) -> task A (~5 min) -> task B (~10-15 min) -> unload.
Results: results/<name>.json, model answers and extracted code: outputs/<name>/.
"""
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = HERE / "tasks"
RESULTS = HERE / "results"
OUTPUTS = HERE / "outputs"
LMS = str(Path.home() / ".lmstudio/bin/lms")
SPLASH_DIR = Path.home() / "Documents/AI/splash"
FORGE_DIR = Path.home() / "Documents/AI/anemll-forge"
LOG = HERE / "run_all.log"

LIMITS = {  # seconds of wall time per step
    "speed": 3 * 60,
    "needle": 6 * 60,
    "task_a": 5 * 60,
    "task_b": 9 * 60,
}
MAX_TOKENS = {"speed": 256, "needle": 512, "task_a": 6144, "task_b": 12288}
SPEED_TOKENS = 8000      # prompt size of the speed probe
NEEDLE_TOKENS = 32000    # prompt size of the long-context test
BUDGET_S = 115 * 60      # whole run; models that would not fit are skipped
# Overrides for re-runs: BENCH_LIMITS / BENCH_MAX_TOKENS (JSON, seconds / tokens per step),
# BENCH_ONLY (comma list of steps, e.g. "task_b"), BENCH_TAG (results/<name><tag>.json), BENCH_BUDGET_MIN.
LIMITS.update(json.loads(os.environ.get("BENCH_LIMITS", "{}")))
MAX_TOKENS.update(json.loads(os.environ.get("BENCH_MAX_TOKENS", "{}")))
ONLY = [x for x in os.environ.get("BENCH_ONLY", "").split(",") if x]
TAG = os.environ.get("BENCH_TAG", "")
BUDGET_S = int(os.environ.get("BENCH_BUDGET_MIN", BUDGET_S // 60)) * 60
MIN_MODEL_S = 8 * 60     # do not start a model with less time left than this


def log(msg):
    line = f"[{time.strftime('%F %T')}] {msg}"
    print(line, flush=True)
    with LOG.open("a") as f:
        f.write(line + "\n")


def sh(cmd, timeout=None, env=None):
    p = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True,
                       timeout=timeout, env={**os.environ, **(env or {})}, stdin=subprocess.DEVNULL)
    return p.returncode, (p.stdout + p.stderr)


# ---------------------------------------------------------------- monitoring
class Monitor:
    """Samples macmon power and memory every second while a step runs."""

    def __init__(self):
        self.samples = []
        self.proc = None
        self.mem = []
        self._stop = threading.Event()

    def start(self):
        self.samples, self.mem = [], []
        self._stop.clear()
        try:
            self.proc = subprocess.Popen(["macmon", "pipe", "-i", "1000"], stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, text=True)
            threading.Thread(target=self._read, daemon=True).start()
        except FileNotFoundError:
            self.proc = None
        threading.Thread(target=self._mem, daemon=True).start()

    def _read(self):
        for line in self.proc.stdout:
            try:
                d = json.loads(line)
                self.samples.append((d.get("gpu_power", 0.0), d.get("ane_power", 0.0), d.get("all_power", 0.0)))
            except json.JSONDecodeError:
                pass

    def _mem(self):
        while not self._stop.is_set():
            _, out = sh("memory_pressure | tail -1; sysctl -n vm.swapusage")
            free = re.search(r"(\d+)%", out)
            swap = re.search(r"used = ([\d.]+)M", out)
            if free:
                self.mem.append((32 * (1 - int(free.group(1)) / 100), float(swap.group(1)) / 1024 if swap else 0))
            self._stop.wait(5)

    def stop(self):
        self._stop.set()
        if self.proc:
            self.proc.terminate()
        s = self.samples
        avg = lambda i: round(sum(x[i] for x in s) / len(s), 1) if s else None  # noqa: E731
        mx = lambda i: round(max(x[i] for x in s), 1) if s else None  # noqa: E731
        return {
            "gpu_w_avg": avg(0), "ane_w_avg": avg(1), "chip_w_avg": avg(2),
            "gpu_w_max": mx(0), "ane_w_max": mx(1),
            "mem_used_gb_max": round(max(m[0] for m in self.mem), 1) if self.mem else None,
            "swap_gb_max": round(max(m[1] for m in self.mem), 2) if self.mem else None,
        }


# ---------------------------------------------------------------- API
def chat(base, model, messages, max_tokens, sampling, extra, limit):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "stream": True,
            "stream_options": {"include_usage": True}}
    for k in ("temperature", "top_p", "top_k", "min_p", "repeat_penalty", "presence_penalty"):
        if k in sampling:
            body[k] = sampling[k]
    body.update(extra or {})
    req = urllib.request.Request(base + "/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer local"})
    t0 = time.time()
    first = None
    content, reasoning, usage, finish, err = [], [], None, None, None
    chunks = 0
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    d = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if d.get("error"):
                    err = str(d["error"])[:500]
                    break
                if d.get("usage"):
                    usage = d["usage"]
                for ch in d.get("choices") or []:
                    delta = ch.get("delta") or {}
                    piece_r = delta.get("reasoning_content") or delta.get("reasoning") or ""
                    piece_c = delta.get("content") or ""
                    if piece_r or piece_c:
                        if first is None:
                            first = time.time()
                        chunks += 1
                    reasoning.append(piece_r)
                    content.append(piece_c)
                    if ch.get("finish_reason"):
                        finish = ch["finish_reason"]
                if time.time() - t0 > limit:
                    err = f"time limit {limit}s reached"
                    finish = finish or "timeout"
                    break
    except urllib.error.HTTPError as e:
        err = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}"
    except Exception as e:  # noqa: BLE001
        err = f"{type(e).__name__}: {e}"[:500]
    t_end = time.time()
    content, reasoning = "".join(content), "".join(reasoning)
    ptok = usage.get("prompt_tokens") if usage else None
    ctok = usage.get("completion_tokens") if usage else None
    est = False
    if ctok is None:
        ctok, est = chunks, True
    ttft = (first - t0) if first else None
    gen_time = (t_end - first) if first else None
    return {
        "ttft_s": round(ttft, 2) if ttft else None,
        "total_s": round(t_end - t0, 1),
        "prompt_tokens": ptok,
        "completion_tokens": ctok,
        "tokens_estimated": est,
        "prefill_tps": round(ptok / ttft, 1) if ptok and ttft else None,
        "decode_tps": round((ctok - 1) / gen_time, 1) if ctok and gen_time and gen_time > 0.5 else None,
        "finish_reason": finish,
        "error": err,
        "content": content,
        "reasoning": reasoning,
    }


# ---------------------------------------------------------------- Inkling raw-template modes
# Inkling 2 treats reasoning_effort only as a hint ("Thinking effort level: N") and keeps reasoning.
# Its template has no generation prompt: the model opens its own turn. So we render the prompt ourselves and
# open the turn for it: "<|message_model|><|content_text|>" = answer right away (no reasoning), or
# "<|content_thinking|>" + a token budget, after which the thinking block is closed and the answer is forced.
INK_EFFORT = {"none": 0, "minimal": 0.1, "low": 0.2, "medium": 0.7, "high": 0.9, "xhigh": 0.99}
INK_TEXT = "<|message_model|><|content_text|>"
INK_SPECIAL = re.compile(r"<\|[a-z_0-9]+\|>")  # MLX returns special tokens as text
INK_THINK = "<|message_model|><|content_thinking|>"
INK_CLOSE = ("\n\nMy thinking budget is used up. I will now write the final, complete answer."
             "<|end_message|>")

ANSWER_STOP = ("<|content_model_end_sampling|>", "<|end_message|>")


def ink_prompt(messages, effort):
    num = INK_EFFORT.get(effort, effort)
    out = [f"<|message_system|><|content_text|>Thinking effort level: {num}<|end_message|>"]
    role = {"user": "<|message_user|>", "system": "<|message_system|>", "assistant": "<|message_model|>"}
    for msg in messages:
        out.append(f"{role[msg['role']]}<|content_text|>{msg['content']}<|end_message|>")
    return "".join(out)


def complete(base, model, prompt, max_tokens, sampling, limit, stop=("<|content_model_end_sampling|>",)):
    """Streaming /v1/completions with the same metrics as chat()."""
    body = {"model": model, "prompt": prompt, "max_tokens": max_tokens, "stream": True,
            "stream_options": {"include_usage": True}, "stop": list(stop)}
    for k in ("temperature", "top_p", "top_k", "min_p", "repeat_penalty", "presence_penalty"):
        if k in sampling:
            body[k] = sampling[k]
    req = urllib.request.Request(base + "/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer local"})
    t0, first, text, usage, finish, err, chunks = time.time(), None, [], None, None, None, 0
    try:
        with urllib.request.urlopen(req, timeout=900) as r:
            for raw in r:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    d = json.loads(data)
                except json.JSONDecodeError:
                    continue
                if d.get("error"):
                    err = str(d["error"])[:500]
                    break
                if d.get("usage"):
                    usage = d["usage"]
                for ch in d.get("choices") or []:
                    piece = ch.get("text") or ""
                    if piece:
                        first = first or time.time()
                        chunks += 1
                        text.append(piece)
                    if ch.get("finish_reason"):
                        finish = ch["finish_reason"]
                if time.time() - t0 > limit:
                    err, finish = f"time limit {limit}s reached", finish or "timeout"
                    break
    except urllib.error.HTTPError as e:
        err = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:500]}"
    except Exception as e:  # noqa: BLE001
        err = f"{type(e).__name__}: {e}"[:500]
    t_end = time.time()
    ptok = usage.get("prompt_tokens") if usage else None
    ctok = usage.get("completion_tokens") if usage else None
    est = ctok is None
    if est:
        ctok = chunks
    ttft = (first - t0) if first else None
    gen = (t_end - first) if first else None
    return {"ttft_s": round(ttft, 2) if ttft else None, "total_s": round(t_end - t0, 1), "prompt_tokens": ptok,
            "completion_tokens": ctok, "tokens_estimated": est,
            "prefill_tps": round(ptok / ttft, 1) if ptok and ttft else None,
            "decode_tps": round((ctok - 1) / gen, 1) if ctok and gen and gen > 0.5 else None,
            "finish_reason": finish, "error": err, "content": INK_SPECIAL.sub("", "".join(text)), "reasoning": "",
            "_gen_s": gen}


def ink_chat(base, model, messages, max_tokens, sampling, limit, mode):
    """mode = {"effort": "none"|..., "think": 0 or token budget}."""
    budget = int(mode.get("think") or 0)
    head = ink_prompt(messages, mode.get("effort", "none"))
    if budget <= 0:
        r = complete(base, model, head + INK_TEXT, max_tokens, sampling, limit, ANSWER_STOP)
        r.pop("_gen_s", None)
        r["think_tokens"] = 0
        return r
    t0 = time.time()
    a = complete(base, model, head + INK_THINK, min(budget, max_tokens), sampling, limit)
    # The model may close its thinking itself; special tokens are not returned as text, so detect the end by
    # finish_reason: "stop" = it finished thinking and answering (the answer is fused into the text).
    if a["finish_reason"] == "stop" or a["error"]:
        a.pop("_gen_s", None)
        text = a["content"] or ""
        cut = max(text.rfind("```python\n"), text.rfind("```py\n"))  # answer = the last code block
        a["reasoning"], a["content"] = (text[:cut], text[cut:]) if cut > 0 else (text, text)
        a["think_tokens"] = a["completion_tokens"]
        return a
    left_t = max(60, limit - (time.time() - t0))
    b = complete(base, model, head + INK_THINK + a["content"] + INK_CLOSE + INK_TEXT,
                 max(1024, max_tokens - (a["completion_tokens"] or 0)), sampling, left_t, ANSWER_STOP)
    ctok = (a["completion_tokens"] or 0) + (b["completion_tokens"] or 0)
    gen = (a["_gen_s"] or 0) + (b["_gen_s"] or 0)
    return {"ttft_s": a["ttft_s"], "total_s": round(time.time() - t0, 1), "prompt_tokens": a["prompt_tokens"],
            "completion_tokens": ctok, "tokens_estimated": a["tokens_estimated"] or b["tokens_estimated"],
            "prefill_tps": a["prefill_tps"], "decode_tps": round((ctok - 1) / gen, 1) if gen > 0.5 else None,
            "finish_reason": b["finish_reason"], "error": b["error"], "content": b["content"],
            "reasoning": a["content"], "think_tokens": a["completion_tokens"], "forced_answer": True}


# ---------------------------------------------------------------- prompts
NAMES = ["Alder", "Birch", "Cedar", "Dahlia", "Elm", "Fern", "Grove", "Hazel", "Iris", "Juniper",
         "Laurel", "Maple", "Nettle", "Olive", "Poplar", "Quince", "Rowan", "Sorrel", "Tansy", "Willow"]
DEPTS = ["logistics", "billing", "research", "support", "security", "legal", "design", "sales"]
PROJECTS = ["Atlas", "Beacon", "Comet", "Delta", "Ember", "Falcon", "Glacier", "Harbor", "Ion", "Jade"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
          "October", "November", "December"]
NEEDLES = [
    (0.12, "IMPORTANT NOTE: the access code for the vault named Kestrel is 4817."),
    (0.53, "IMPORTANT NOTE: the vault named Kestrel is located in the city of Tromsø."),
    (0.88, "IMPORTANT NOTE: the office in Tromsø is managed by a person named Ilse Varga."),
]


def haystack(seed, n_chars, needles=()):
    rnd = random.Random(seed)
    lines, size, i = [], 0, 0
    while size < n_chars:
        i += 1
        line = (f"Record {i}: {rnd.choice(NAMES)} {rnd.choice(NAMES)}son from the {rnd.choice(DEPTS)} "
                f"department logged {rnd.randint(1, 60)} hours on project {rnd.choice(PROJECTS)} in "
                f"{rnd.choice(MONTHS)} {rnd.randint(2019, 2026)}, ticket #{rnd.randint(10000, 99999)}.")
        lines.append(line)
        size += len(line) + 1
    for frac, text in needles:
        lines.insert(int(len(lines) * frac), text)
    return "\n".join(lines)


def extract_code(text):
    blocks = re.findall(r"```(?:python|py)?[^\n]*\n(.*?)```", text, re.S)
    if blocks:
        return max(blocks, key=len)
    m = re.search(r"```(?:python|py)?[^\n]*\n(.*)", text, re.S)  # unterminated block (cut off)
    if m:
        return m.group(1)
    return text


def run_tests(test_file, code, out_dir, name):
    path = out_dir / f"{name}.py"
    path.write_text(code)
    try:
        p = subprocess.run([sys.executable, "-I", str(test_file), str(path)], capture_output=True,
                           text=True, timeout=120, cwd=str(out_dir))
        lines = [ln for ln in p.stdout.strip().splitlines() if ln.startswith("{")]
        if lines:
            return json.loads(lines[-1])
        return {"passed": 0, "total": None, "failures": ["module failed: " + (p.stderr or p.stdout)[-300:]]}
    except subprocess.TimeoutExpired:
        return {"passed": 0, "total": None, "failures": ["tests timed out (120 s)"]}


# ---------------------------------------------------------------- one model
def bench(m, base, model, ctx, quick=False):
    out_dir = OUTPUTS / (m["name"] + TAG)
    out_dir.mkdir(parents=True, exist_ok=True)
    samp, extra = m.get("bench_sampling", m["sampling"]), m.get("extra_body")
    res = {"name": m["name"], "title": m["title"], "runtime": m["runtime"], "ctx": ctx,
           "sampling": samp, "started": time.strftime("%F %T"), "steps": {}}
    mon = Monitor()

    def step(key, messages, max_tokens, limit):
        log(f"  {key}: start")
        mon.start()
        if m.get("inkling_raw"):
            mode = dict(m["inkling_raw"])
            if isinstance(mode.get("think"), dict):
                mode["think"] = mode["think"].get(key, 0)
            r = ink_chat(base, model, messages, max_tokens, samp, limit, mode)
        else:
            r = chat(base, model, messages, max_tokens, samp, extra, limit)
        r.update(mon.stop())
        (out_dir / f"{key}.answer.md").write_text(
            f"# {key}\n\n## reasoning\n\n{r['reasoning']}\n\n## content\n\n{r['content']}\n")
        r["reasoning_chars"] = len(r["reasoning"])
        log(f"  {key}: {r['total_s']}s prompt={r['prompt_tokens']} out={r['completion_tokens']} "
            f"ttft={r['ttft_s']} prefill={r['prefill_tps']} decode={r['decode_tps']} "
            f"finish={r['finish_reason']} err={r['error']}")
        return r

    # warmup (also loads lazy weights)
    w = chat(base, model, [{"role": "user", "content": "Say OK."}], 64, samp, extra, 600)
    res["warmup_s"] = w["total_s"]
    if w["error"]:
        res["fatal"] = "warmup failed: " + w["error"]
        return res

    ratio = 4.0  # chars per token, refined from the speed probe
    if not ONLY or "speed" in ONLY:
        target = 2000 if quick else SPEED_TOKENS
        text = haystack(1, int(target * ratio))
        r = step("speed", [{"role": "user", "content": text + "\n\nWhich department appears most often in the records above? "
                            "Answer with one word."}], MAX_TOKENS["speed"], LIMITS["speed"])
        if r["prompt_tokens"]:
            ratio = len(text) / r["prompt_tokens"]
        res["chars_per_token"] = round(ratio, 2)
        res["steps"]["speed"] = {k: v for k, v in r.items() if k not in ("content", "reasoning")}

    if not quick and (not ONLY or "needle" in ONLY):
        # needle in a haystack at ~85% of the context
        frac = 1.0
        for attempt in range(3):
            n_tokens = int(min(m.get("needle_tokens", NEEDLE_TOKENS), ctx - 4096) * frac)
            text = haystack(2, int(n_tokens * ratio), NEEDLES)
            q = ("\n\nQuestion: using only the IMPORTANT NOTES in the records above, what is the access code of "
                 "the vault Kestrel, in which city is that vault, and who manages the office in that city? "
                 "Answer in exactly this format: code; city; manager")
            r = step("needle", [{"role": "user", "content": text + q}], MAX_TOKENS["needle"], LIMITS["needle"])
            if r["error"] and any(s in (r["error"] or "").lower() for s in ("context", "exceed", "too long", "length")) \
                    and r["prompt_tokens"] is None:
                frac *= 0.8
                log(f"  needle: context error, retry with {frac:.2f} of ctx")
                continue
            break
        ans = (r["content"] or "").lower()
        r["needle_found"] = sum([("4817" in ans), ("troms" in ans), ("varga" in ans)])
        res["steps"]["needle"] = {k: v for k, v in r.items() if k not in ("content", "reasoning")}

    for key, test in (("task_a", "tests_a.py"), ("task_b", "tests_b.py")):
        if quick and key == "task_b":
            break
        if ONLY and key not in ONLY:
            continue
        prompt = (TASKS / f"{key}.md").read_text()
        r = step(key, [{"role": "user", "content": prompt}], MAX_TOKENS[key], LIMITS[key])
        code = extract_code(r["content"] or "")
        if not code.strip():
            r["tests"] = {"passed": 0, "total": None, "failures": ["no code in answer"]}
        else:
            r["tests"] = run_tests(TASKS / test, code, out_dir, key)
        log(f"  {key}: tests {r['tests'].get('passed')}/{r['tests'].get('total')}")
        res["steps"][key] = {k: v for k, v in r.items() if k not in ("content", "reasoning")}
    res["finished"] = time.strftime("%F %T")
    return res


# ---------------------------------------------------------------- runtimes
def stop_everything():
    sh([LMS, "unload", "--all"], timeout=120)
    if (SPLASH_DIR / "stop-splash.sh").exists():
        sh([str(SPLASH_DIR / "stop-splash.sh")], timeout=120)
    if (FORGE_DIR / "stop-forge.sh").exists():
        sh([str(FORGE_DIR / "stop-forge.sh")], timeout=120)
    time.sleep(3)


def start_lmstudio(m):
    sh([LMS, "server", "start"], timeout=60)
    for ctx in m["ctx"]:
        cmd = [LMS, "load", m["key"], "-c", str(ctx), "--parallel", "1", "--identifier", "bench", "-y"]
        if m.get("llama"):
            cmd += ["--gpu", "max"]
        if m.get("mtp"):
            cmd += ["--speculative-draft-mtp"]
        t = time.time()
        rc, out = sh(cmd, timeout=900)
        ok = rc == 0 and "loaded successfully" in out.lower()
        tail = out.replace("\r", "\n").strip().splitlines()[-1:] if out else ""
        log(f"  load ctx={ctx}: {'ok' if ok else 'FAILED'} in {time.time() - t:.0f}s {tail}")
        if ok:
            return ctx, round(time.time() - t, 1), "http://127.0.0.1:1234/v1", "bench"
        sh([LMS, "unload", "--all"], timeout=120)
    return None, None, None, None


def start_script(m):
    script = SPLASH_DIR / "start-splash.sh" if m["runtime"] == "splash" else FORGE_DIR / "start-forge.sh"
    env = {"SPLASH_CTX": str(m["ctx"][0])} if m["runtime"] == "splash" else {"CTX": "64K"}
    t = time.time()
    rc, out = sh([str(script)], timeout=3600, env=env)
    log(f"  start {script.name}: rc={rc} {out.strip().splitlines()[-1:] if out else ''}")
    if rc != 0:
        return None, None, None, None
    # Forge's start script returns before the model is ready; wait for /v1/models.
    for _ in range(600):
        try:
            urllib.request.urlopen(m["base_url"] + "/models", timeout=3).read()
            break
        except Exception:  # noqa: BLE001
            time.sleep(2)
    return m["ctx"][0], round(time.time() - t, 1), m["base_url"], m["model"]


def main():
    args = sys.argv[1:]
    quick = "--quick" in args
    names = [a for a in args if not a.startswith("--")]
    spec = json.loads((HERE / "models.json").read_text())["models"]
    todo = [m for m in spec if not names or m["name"] in names]
    RESULTS.mkdir(exist_ok=True)
    log(f"=== run: {[m['name'] for m in todo]} quick={quick}")
    loaded_ctx = {}
    t_run = time.time()
    for m in todo:
        left = BUDGET_S - (time.time() - t_run)
        if not quick and left < MIN_MODEL_S:
            log(f"### {m['name']} skipped: only {left / 60:.0f} min of the time budget left")
            (RESULTS / f"{m['name']}{TAG}.json").write_text(json.dumps(
                {"name": m["name"], "title": m["title"], "runtime": m["runtime"],
                 "fatal": "skipped: time budget"}, indent=2, ensure_ascii=False))
            continue
        log(f"### {m['name']} ({left / 60:.0f} min of budget left)")
        stop_everything()
        if m["runtime"] == "lmstudio":
            ctx, load_s, base, model = start_lmstudio(m)
        else:
            ctx, load_s, base, model = start_script(m)
        if not ctx:
            res = {"name": m["name"], "title": m["title"], "runtime": m["runtime"], "fatal": "model did not load"}
        else:
            loaded_ctx[m["name"]] = ctx
            try:
                res = bench(m, base, model, ctx, quick)
            except Exception as e:  # noqa: BLE001
                res = {"name": m["name"], "title": m["title"], "runtime": m["runtime"], "ctx": ctx,
                       "fatal": f"{type(e).__name__}: {e}"}
            res["load_s"] = load_s
        suffix = ".quick" if quick else TAG
        (RESULTS / f"{m['name']}{suffix}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
        log(f"### {m['name']} done: {res.get('fatal', 'ok')}")
    stop_everything()
    if not quick and not TAG:
        old = {}
        p = RESULTS / "loaded_ctx.json"
        if p.exists():
            old = json.loads(p.read_text())
        old.update(loaded_ctx)
        p.write_text(json.dumps(old, indent=2))
    log("=== all done")


if __name__ == "__main__":
    main()
