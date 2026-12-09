"""The hidden tests are only trustworthy if a correct solution passes them."""

import pytest

from codegen_agent.sandbox import run_python_tests
from evals.reference import REFERENCE
from evals.tasks import TASKS


def test_every_task_has_a_reference():
    assert {t["id"] for t in TASKS} == set(REFERENCE)
    assert len({t["id"] for t in TASKS}) == len(TASKS)


@pytest.mark.parametrize("task", TASKS, ids=[t["id"] for t in TASKS])
def test_reference_passes_hidden_tests(task):
    report = run_python_tests(REFERENCE[task["id"]], task["hidden_tests"], timeout_s=20)
    assert report.ok, report.summary()
