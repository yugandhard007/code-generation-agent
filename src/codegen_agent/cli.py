"""Command line: run the agent locally.

    codegen "implement an LRU cache class with get and put" --language python
    codegen "debounce function" --language typescript --no-verify
"""

from __future__ import annotations

import argparse
import json
import sys

from .agent import CodeGenAgent
from .llm import build_llm
from .storage import LocalStore, object_prefix


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="codegen", description="Generate code, test it, repair it.")
    p.add_argument("task", help="What the code should do")
    p.add_argument("--language", "-l", default="python")
    p.add_argument("--tests", help="Path to a file of test_* functions to use instead of generated tests")
    p.add_argument("--max-rounds", type=int, default=3)
    p.add_argument("--no-verify", action="store_true", help="Generate only, skip tests")
    p.add_argument("--provider", choices=["bedrock", "anthropic"], help="Default: $LLM_PROVIDER or bedrock")
    p.add_argument("--model", help="Model id; default: $MODEL_ID or the provider default")
    p.add_argument("--out", default="outputs", help="Folder for results")
    p.add_argument("--json", action="store_true", help="Print the full result as JSON")
    args = p.parse_args(argv)

    tests = open(args.tests, encoding="utf-8").read() if args.tests else None
    llm = build_llm(args.provider, args.model)
    result = CodeGenAgent(llm, max_rounds=args.max_rounds).run(
        args.task, args.language, tests=tests, verify=not args.no_verify
    )
    paths = LocalStore(args.out).save(object_prefix(), result.code, result.language, result.tests,
                                      result.to_dict(include_attempts=True) | {"model": llm.model_id})
    if args.json:
        print(json.dumps(result.to_dict() | {"saved_to": paths}, indent=2))
    else:
        print(result.code)
        r = result.final_report or {}
        print(f"\n# status={result.status} rounds={result.rounds} tests={r.get('passed', '-')}/{r.get('collected', '-')} "
              f"tokens={result.input_tokens}+{result.output_tokens} time={result.latency_s}s", file=sys.stderr)
        print(f"# saved: {paths['code']}", file=sys.stderr)
    return 0 if result.status in {"verified", "not_executed"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
