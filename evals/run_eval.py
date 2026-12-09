"""Benchmark: does the test-and-repair loop beat a single generation?

Three modes, all scored on hidden tests the model never sees:

* ``starter``  the original tutorial Lambda: its one-line prompt and its fence
               handling (strip only if the reply starts with ```).
* ``single``   this repo's prompt and extractor, one generation, no tests.
* ``agent``    the full loop: generate, write tests, run, repair (``--rounds``).

Usage
    python -m evals.run_eval --provider bedrock --model us.anthropic.claude-haiku-4-5-20251001-v1:0
    python -m evals.run_eval --provider anthropic --model claude-opus-5-5
    python -m evals.run_eval --provider reference   # offline smoke test, no API calls
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from codegen_agent.agent import CodeGenAgent
from codegen_agent.llm import LLMResponse, Message, ScriptedLLM, build_llm
from codegen_agent.sandbox import run_python_tests

from .reference import REFERENCE
from .tasks import TASKS

# USD per million tokens (input, output). Check current Bedrock pricing for your region.
PRICES = {
    "haiku-4-5": (1.0, 5.0), "haiku-5-5": (0.10, 0.50), "sonnet-5-5": (2.0, 10.0),
    "opus-5-5": (4.0, 20.0), "sonnet-4-6": (3.0, 15.0),
}


def price_for(model_id: str) -> tuple[float, float] | None:
    for key, price in PRICES.items():
        if key in model_id:
            return price
    return None


def starter_generate(llm, task: str) -> tuple[str, LLMResponse]:
    """The original Lambda's prompt and post-processing, unchanged (no system prompt)."""
    prompt = (f"Write python code for the following instructions: {task}.\n"
              "Reply with only the code. Comments inside the code are fine. No markdown fences.")
    r = llm.complete("", [Message("user", prompt)])
    code = r.text.strip()
    if code.startswith("```"):
        code = code.split("\n", 1)[-1].rsplit("```", 1)[0]
    return code.strip(), r


def run_one(llm, task: dict, mode: str, rounds: int) -> dict:
    start = time.perf_counter()
    row = {"id": task["id"], "category": task["category"], "mode": mode}
    try:
        if mode == "starter":
            code, r = starter_generate(llm, task["task"])
            row |= {"llm_calls": 1, "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                    "status": "not_executed", "rounds": 1}
        else:
            res = CodeGenAgent(llm, max_rounds=rounds).run(task["task"], "python", verify=(mode == "agent"))
            code = res.code
            row |= {"llm_calls": res.llm_calls, "input_tokens": res.input_tokens, "output_tokens": res.output_tokens,
                    "status": res.status, "rounds": res.rounds, "error": res.error,
                    "own_tests": res.final_report}
        hidden = run_python_tests(code, task["hidden_tests"], timeout_s=20)
        row |= {"passed": hidden.ok, "hidden_passed": hidden.passed, "hidden_total": hidden.collected,
                "hidden_summary": None if hidden.ok else hidden.summary(600)}
    except Exception as exc:  # API or sandbox failure: not a model failure, must not be scored
        row |= {"passed": False, "harness_error": True, "error": f"{type(exc).__name__}: {exc}"}
    row["latency_s"] = round(time.perf_counter() - start, 2)
    return row


def summarise(rows: list[dict], model_id: str) -> dict:
    price = price_for(model_id)
    out = {}
    for mode in dict.fromkeys(r["mode"] for r in rows):
        rs = [r for r in rows if r["mode"] == mode]
        lat = sorted(r["latency_s"] for r in rs)
        tin = sum(r.get("input_tokens", 0) for r in rs)
        tout = sum(r.get("output_tokens", 0) for r in rs)
        s = {
            "tasks": len(rs),
            "pass_rate": round(sum(r["passed"] for r in rs) / len(rs), 3),
            "passed": sum(r["passed"] for r in rs),
            "avg_llm_calls": round(statistics.mean(r.get("llm_calls", 0) for r in rs), 2),
            "avg_rounds": round(statistics.mean(r.get("rounds", 1) for r in rs), 2),
            "latency_p50_s": lat[len(lat) // 2],
            "latency_p90_s": lat[min(len(lat) - 1, int(len(lat) * 0.9))],
            "tokens_in": tin, "tokens_out": tout,
        }
        if price:
            s["cost_per_task_usd"] = round((tin * price[0] + tout * price[1]) / 1e6 / len(rs), 5)
        if mode == "agent":
            verified = [r for r in rs if r.get("status") == "verified"]
            s["self_verified"] = len(verified)
            # How often "verified" was right: precision of the agent's own tests.
            s["verified_precision"] = round(sum(r["passed"] for r in verified) / len(verified), 3) if verified else None
        out[mode] = s
    return out


def to_markdown(summary: dict, model_id: str, rows: list[dict]) -> str:
    lines = [f"## Results: `{model_id}`", "",
             "| Mode | Pass rate (hidden tests) | Avg LLM calls | p50 latency | p90 latency | Cost / task |",
             "|---|---|---|---|---|---|"]
    for mode, s in summary.items():
        cost = f"${s['cost_per_task_usd']:.4f}" if "cost_per_task_usd" in s else "n/a"
        lines.append(f"| {mode} | **{s['passed']}/{s['tasks']} ({s['pass_rate']:.0%})** | {s['avg_llm_calls']} | "
                     f"{s['latency_p50_s']}s | {s['latency_p90_s']}s | {cost} |")
    if "agent" in summary and summary["agent"].get("verified_precision") is not None:
        a = summary["agent"]
        lines += ["", f"The agent marked {a['self_verified']} tasks as verified; "
                      f"{a['verified_precision']:.0%} of those also passed the hidden tests."]
    modes = list(summary)
    lines += ["", "| Task | " + " | ".join(modes) + " |", "|---|" + "---|" * len(modes)]
    by_task: dict[str, dict] = {}
    for r in rows:
        by_task.setdefault(r["id"], {})[r["mode"]] = "pass" if r["passed"] else "fail"
    for tid, res in by_task.items():
        lines.append(f"| {tid} | " + " | ".join(res.get(m, "-") for m in modes) + " |")
    return "\n".join(lines) + "\n"


def reference_llm() -> ScriptedLLM:
    """Offline stand-in: answers with reference solutions and simple tests."""
    by_task = {t["task"]: t for t in TASKS}

    def respond(system, messages):
        text = messages[0].text
        for spec, t in by_task.items():
            if spec in text:
                if system and "test engineer" in system:
                    return "```python\n" + t["hidden_tests"] + "\n```"
                return "```python\n" + REFERENCE[t["id"]] + "\n```"
        raise KeyError("unknown task")

    return ScriptedLLM(responder=respond, model_id="reference")


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--provider", default="bedrock", choices=["bedrock", "anthropic", "reference"])
    p.add_argument("--model")
    p.add_argument("--modes", default="starter,single,agent")
    p.add_argument("--rounds", type=int, default=3)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--only", help="Comma-separated task ids")
    p.add_argument("--out", default="evals/results")
    p.add_argument("--update-readme", action="store_true", help="Write the results table into README.md")
    args = p.parse_args(argv)

    llm = reference_llm() if args.provider == "reference" else build_llm(args.provider, args.model)
    tasks = [t for t in TASKS if not args.only or t["id"] in args.only.split(",")]
    modes = args.modes.split(",")
    jobs = [(t, m) for t in tasks for m in modes]
    print(f"Running {len(jobs)} jobs on {llm.model_id} ...")
    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(lambda job: run_one(llm, job[0], job[1], args.rounds), jobs))
    for r in rows:
        print(f"  {r['mode']:8} {r['id']:16} {'PASS' if r['passed'] else 'FAIL'}  {r['latency_s']}s")

    broken = [r for r in rows if r.get("harness_error")]
    if broken:
        print(f"\n{len(broken)}/{len(rows)} runs hit an API or sandbox error, so the scores would be meaningless.")
        for r in broken[:5]:
            print(f"  {r['mode']} {r['id']}: {r['error']}")
        print("Nothing was written. Fix the error and run again.")
        return 2

    summary = summarise(rows, llm.model_id)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    slug = llm.model_id.replace(":", "-").replace("/", "-")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}-{stamp}.json").write_text(json.dumps(
        {"model": llm.model_id, "rounds": args.rounds, "summary": summary, "rows": rows}, indent=2))
    md = to_markdown(summary, llm.model_id, rows)
    (out / f"{slug}-{stamp}.md").write_text(md)
    print("\n" + md)
    if args.update_readme:
        update_readme(Path("README.md"), md)
    return 0


def update_readme(path: Path, md: str) -> None:
    start, end = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"
    text = path.read_text()
    a, b = text.index(start) + len(start), text.index(end)
    path.write_text(text[:a] + "\n" + md + text[b:])


if __name__ == "__main__":
    raise SystemExit(main())
