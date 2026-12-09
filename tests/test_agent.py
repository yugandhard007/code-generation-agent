from codegen_agent.agent import CodeGenAgent
from codegen_agent.llm import ScriptedLLM

TESTS = "```python\nfrom solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n```"
BUGGY = "```python\ndef add(a, b):\n    return a - b\n```"
FIXED = "```python\ndef add(a, b):\n    return a + b\n```"


def test_verified_first_try():
    llm = ScriptedLLM([FIXED, TESTS])
    r = CodeGenAgent(llm).run("add two numbers")
    assert r.status == "verified" and r.rounds == 1 and r.llm_calls == 2
    assert r.code == "def add(a, b):\n    return a + b"


def test_repairs_after_failing_tests():
    llm = ScriptedLLM([BUGGY, TESTS, FIXED])
    r = CodeGenAgent(llm, max_rounds=3).run("add two numbers")
    assert r.status == "verified" and r.rounds == 2 and r.llm_calls == 3
    # the repair prompt carried the failure back to the model
    repair_msg = llm.calls[2][1][-1].text
    assert "0/1 tests passed" in repair_msg and "test_add" in repair_msg


def test_gives_up_and_returns_best_attempt():
    syntax_error = "```python\ndef add(a, b) return\n```"
    llm = ScriptedLLM([BUGGY, TESTS, syntax_error])
    r = CodeGenAgent(llm, max_rounds=2).run("add two numbers")
    assert r.status == "unverified"
    assert r.code.startswith("def add(a, b):\n    return a - b")  # parses, unlike the last try


def test_caller_tests_skip_test_generation():
    llm = ScriptedLLM([FIXED])
    tests = "from solution import add\n\ndef test_add():\n    assert add(1, 1) == 2\n"
    r = CodeGenAgent(llm).run("add", tests=tests)
    assert r.status == "verified" and r.llm_calls == 1


def test_non_python_is_generated_but_not_executed():
    llm = ScriptedLLM(["```javascript\nconst add = (a, b) => a + b;\n```"])
    r = CodeGenAgent(llm).run("add", language="js")
    assert r.status == "not_executed" and r.language == "javascript"
    assert r.code == "const add = (a, b) => a + b;"


def test_model_error_is_captured():
    llm = ScriptedLLM([])
    r = CodeGenAgent(llm).run("add")
    assert r.status == "failed" and "ran out" in r.error
