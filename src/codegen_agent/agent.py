"""The agent loop: generate -> test -> repair.

    task ──► coder ──► code ─┐
                              ├─► sandbox ──► all pass? ── yes ──► done ("verified")
    task ──► tester ─► tests ─┘        │
                                       no
                                       ▼
                         failures fed back to coder (up to N rounds)

The tester never sees the implementation and the coder never writes its own
tests, so one wrong idea is less likely to end up in both. If the caller sends
tests, those are used instead of model-written ones.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from . import prompts
from .extract import extract_code, normalise_language
from .llm import LLM, LLMResponse, Message
from .sandbox import TestReport, check_syntax, run_python_tests

EXECUTABLE_LANGUAGES = {"python"}


@dataclass
class Attempt:
    round: int
    code: str
    report: dict | None


@dataclass
class AgentResult:
    task: str
    language: str
    code: str
    tests: str | None
    status: str  # "verified" | "unverified" | "not_executed" | "failed"
    rounds: int
    llm_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    latency_s: float = 0.0
    final_report: dict | None = None
    attempts: list[Attempt] = field(default_factory=list)
    error: str | None = None

    def to_dict(self, include_attempts: bool = False) -> dict:
        data = asdict(self)
        if not include_attempts:
            data.pop("attempts")
        return data


class CodeGenAgent:
    def __init__(self, llm: LLM, max_rounds: int = 3, test_timeout_s: float = 10.0):
        if max_rounds < 1:
            raise ValueError("max_rounds must be at least 1")
        self.llm = llm
        self.max_rounds = max_rounds
        self.test_timeout_s = test_timeout_s

    # -- public -------------------------------------------------------------
    def run(self, task: str, language: str = "python", tests: str | None = None, verify: bool = True) -> AgentResult:
        language = normalise_language(language) or "python"
        start = time.perf_counter()
        result = AgentResult(task=task, language=language, code="", tests=tests, status="failed", rounds=0)
        try:
            self._run(result, verify)
        except Exception as exc:  # model/API errors end the run but keep partial work
            result.error = f"{type(exc).__name__}: {exc}"
            result.status = "failed" if not result.code else result.status
        result.latency_s = round(time.perf_counter() - start, 3)
        return result

    # -- internals ----------------------------------------------------------
    def _call(self, result: AgentResult, system: str, messages: list[Message]) -> LLMResponse:
        response = self.llm.complete(system, messages)
        result.llm_calls += 1
        result.input_tokens += response.input_tokens
        result.output_tokens += response.output_tokens
        return response

    def _run(self, result: AgentResult, verify: bool) -> None:
        lang = result.language
        system = prompts.CODER_SYSTEM.format(language=lang)
        history = [Message("user", prompts.CODER_USER.format(language=lang, task=result.task))]

        reply = self._call(result, system, history)
        code = extract_code(reply.text, lang)
        history.append(Message("assistant", reply.text))
        result.code, result.rounds = code, 1

        if not verify or lang not in EXECUTABLE_LANGUAGES:
            result.status = "not_executed"
            result.attempts.append(Attempt(1, code, None))
            return

        if result.tests is None:
            t_reply = self._call(
                result, prompts.TESTER_SYSTEM, [Message("user", prompts.TESTER_USER.format(task=result.task))]
            )
            result.tests = extract_code(t_reply.text, "python")

        best: tuple[int, str, TestReport] | None = None
        for round_no in range(1, self.max_rounds + 1):
            report = self._check(code, result.tests)
            result.attempts.append(Attempt(round_no, code, report.to_dict()))
            score = report.passed if report.error is None and not report.timed_out else -1
            if best is None or score > best[0]:
                best = (score, code, report)
            if report.ok or round_no == self.max_rounds:
                break
            history.append(Message("user", prompts.REPAIR_USER.format(tests=result.tests, report=report.summary())))
            reply = self._call(result, system, history)
            code = extract_code(reply.text, lang)
            history.append(Message("assistant", reply.text))
            result.rounds = round_no + 1

        _, result.code, final = best
        result.final_report = final.to_dict()
        result.status = "verified" if final.ok else "unverified"

    def _check(self, code: str, tests: str) -> TestReport:
        syntax = check_syntax(code)
        if syntax:
            return TestReport(error=syntax)
        return run_python_tests(code, tests, timeout_s=self.test_timeout_s)
