from codegen_agent.sandbox import check_syntax, run_python_tests

GOOD = "def add(a, b):\n    return a + b\n"
TESTS = "from solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n\ndef test_neg():\n    assert add(-1, 1) == 0\n"


def test_passing_code():
    r = run_python_tests(GOOD, TESTS)
    assert r.ok and r.passed == 2 and r.collected == 2


def test_failing_code_reports_which_test():
    r = run_python_tests("def add(a, b):\n    return a - b\n", TESTS)
    assert not r.ok and r.passed == 0
    assert {f["test"] for f in r.failures} == {"test_add", "test_neg"}
    assert "AssertionError" in r.summary()


def test_import_error_is_reported():
    r = run_python_tests("import does_not_exist_pkg\n", TESTS)
    assert not r.ok and "failed to import" in r.error


def test_infinite_loop_times_out():
    r = run_python_tests("def add(a, b):\n    while True:\n        pass\n", TESTS, timeout_s=2)
    assert not r.ok
    assert r.timed_out or r.error  # wall clock or CPU limit, whichever fires first


def test_generated_code_sees_no_credentials(monkeypatch):
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "super-secret")
    code = "import os\nLEAK = os.environ.get('AWS_SECRET_ACCESS_KEY')\n"
    tests = "from solution import LEAK\n\ndef test_no_leak():\n    assert LEAK is None\n"
    assert run_python_tests(code, tests).ok


def test_no_tests_found_is_not_ok():
    r = run_python_tests(GOOD, "x = 1\n")
    assert not r.ok and "No test functions" in r.summary()


def test_check_syntax():
    assert check_syntax(GOOD) is None
    assert "SyntaxError" in check_syntax("def f(:\n")


def test_memory_limit_applies_on_linux():
    import sys

    import pytest

    if not sys.platform.startswith("linux"):
        pytest.skip("RLIMIT_AS is only enforced on Linux")
    code = "def add(a, b):\n    x = bytearray(2 * 1024**3)\n    return a + b\n"
    assert not run_python_tests(code, TESTS, mem_mb=256).ok


def test_runs_from_threads():
    # the eval runs the sandbox from a thread pool; this used preexec_fn before
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(4) as pool:
        assert all(r.ok for r in pool.map(lambda _: run_python_tests(GOOD, TESTS), range(8)))
