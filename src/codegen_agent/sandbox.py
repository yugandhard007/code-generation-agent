"""Run generated Python against a test file in a separate, limited process.

What the sandbox does:
* a fresh temporary directory per run, deleted afterwards;
* ``python -I`` (isolated mode: ignores PYTHON* env vars and the user site dir);
* an empty environment, so generated code never sees AWS or API credentials;
* a wall-clock timeout, plus CPU-time, memory and file-size limits on POSIX.

What it does not do: block the network or the file system outside the temp dir.
For untrusted input in production, run this step in a container without network
(e.g. a separate Lambda in a VPC with no egress, or Firecracker/gVisor).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

# The runner is written next to the solution and test files. It imports the
# solution as module ``solution``, runs every ``test_*`` function in the test
# file, and prints one JSON line with the results. No pytest needed, so the
# Lambda package stays dependency-free.
_RUNNER = r'''
import json, sys, traceback, importlib.util

def apply_limits(cpu_s, mem_mb):
    # Each limit is best effort: macOS, for example, refuses RLIMIT_AS.
    try:
        import resource
    except ImportError:  # Windows
        return
    for name, value in (("RLIMIT_CPU", cpu_s), ("RLIMIT_AS", mem_mb * 2**20), ("RLIMIT_FSIZE", 10 * 2**20)):
        limit = getattr(resource, name, None)
        if limit is None:
            continue
        try:
            resource.setrlimit(limit, (value, value))
        except (ValueError, OSError):
            pass

apply_limits(int(sys.argv[1]), int(sys.argv[2]))

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

out = {"collected": 0, "passed": 0, "failures": [], "error": None}
try:
    load("solution", "solution.py")
except BaseException:
    out["error"] = "solution.py failed to import:\n" + traceback.format_exc(limit=3)
    print("@@RESULT@@" + json.dumps(out)); sys.exit(0)
try:
    tests = load("tests_module", "test_solution.py")
except BaseException:
    out["error"] = "test_solution.py failed to import:\n" + traceback.format_exc(limit=3)
    print("@@RESULT@@" + json.dumps(out)); sys.exit(0)

for name in sorted(n for n in dir(tests) if n.startswith("test_")):
    fn = getattr(tests, name)
    if not callable(fn):
        continue
    out["collected"] += 1
    try:
        fn()
        out["passed"] += 1
    except BaseException as exc:
        tb = traceback.format_exc(limit=2)
        out["failures"].append({"test": name, "error": f"{type(exc).__name__}: {exc}", "trace": tb[-1200:]})
print("@@RESULT@@" + json.dumps(out))
'''


@dataclass
class TestReport:
    collected: int = 0
    passed: int = 0
    failures: list[dict] = field(default_factory=list)
    error: str | None = None
    timed_out: bool = False
    stdout_tail: str = ""

    @property
    def ok(self) -> bool:
        return self.error is None and not self.timed_out and self.collected > 0 and self.passed == self.collected

    def summary(self, limit: int = 3000) -> str:
        """Short human-readable report, fed back to the model on repair."""
        if self.timed_out:
            return "The run timed out (possible infinite loop or very slow code)."
        if self.error:
            return self.error[-limit:]
        if self.collected == 0:
            return "No test functions were found (name them test_...)."
        lines = [f"{self.passed}/{self.collected} tests passed."]
        for f in self.failures[:8]:
            lines.append(f"- {f['test']}: {f['error']}")
        return "\n".join(lines)[:limit]

    def to_dict(self) -> dict:
        return {
            "collected": self.collected, "passed": self.passed, "ok": self.ok,
            "timed_out": self.timed_out, "error": self.error,
            "failures": [{"test": f["test"], "error": f["error"]} for f in self.failures],
        }


def run_python_tests(code: str, tests: str, timeout_s: float = 10.0, mem_mb: int = 512) -> TestReport:
    with tempfile.TemporaryDirectory(prefix="codegen-") as tmp:
        root = Path(tmp)
        (root / "solution.py").write_text(code, encoding="utf-8")
        (root / "test_solution.py").write_text(tests, encoding="utf-8")
        (root / "_runner.py").write_text(_RUNNER, encoding="utf-8")
        # Limits are set by the child itself (no preexec_fn: it is unsafe with
        # threads and failed outright on macOS when a limit was refused).
        cpu = max(1, int(timeout_s))
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "_runner.py", str(cpu), str(mem_mb)],
                cwd=root, env={"PATH": "/usr/bin:/bin"}, capture_output=True, text=True,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            return TestReport(timed_out=True)

        marker = proc.stdout.rfind("@@RESULT@@")
        if marker == -1:
            err = (proc.stderr or proc.stdout or "no output").strip()[-2000:]
            return TestReport(error=f"The test process crashed (exit {proc.returncode}):\n{err}")
        data = json.loads(proc.stdout[marker + len("@@RESULT@@"):].strip().splitlines()[0])
        return TestReport(
            collected=data["collected"], passed=data["passed"], failures=data["failures"],
            error=data["error"], stdout_tail=proc.stdout[:marker][-1000:],
        )


def check_syntax(code: str) -> str | None:
    try:
        compile(code, "solution.py", "exec")
    except SyntaxError as exc:
        return f"SyntaxError: {exc.msg} (line {exc.lineno})"
    return None
