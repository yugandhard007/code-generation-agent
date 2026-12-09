"""AWS Lambda entry point behind an API Gateway HTTP API (payload v2.0).

POST /generate
    {"task": "implement binary search", "language": "python",
     "tests": "optional: your own test_* functions", "max_rounds": 2, "verify": true}

The starter's field names ({"key": language, "message": task}) are still accepted.
"""

from __future__ import annotations

import base64
import json
import logging
import os

from .agent import CodeGenAgent
from .extract import normalise_language
from .llm import build_llm
from .storage import S3Store, object_prefix

log = logging.getLogger()
log.setLevel(os.environ.get("LOG_LEVEL", "INFO"))

MAX_TASK_CHARS = 4000
MAX_TESTS_CHARS = 20000
# API Gateway HTTP APIs stop waiting after 30 s. Keep the loop short on the
# synchronous path; run longer jobs from the CLI or an async worker.
MAX_ROUNDS_LIMIT = int(os.environ.get("MAX_ROUNDS_LIMIT", "2"))

_llm = None
_store = None


class BadRequest(ValueError):
    pass


def _response(status: int, body: dict) -> dict:
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def parse_request(event: dict) -> dict:
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8")
    try:
        body = json.loads(raw) if raw else {}
    except json.JSONDecodeError as exc:
        raise BadRequest(f"Body is not valid JSON: {exc.msg}") from exc
    if not isinstance(body, dict):
        raise BadRequest("Body must be a JSON object.")

    task = body.get("task", body.get("message"))
    language = body.get("language", body.get("key", "python"))
    tests = body.get("tests")
    if not isinstance(task, str) or not task.strip():
        raise BadRequest("'task' is required: describe the code to write.")
    if len(task) > MAX_TASK_CHARS:
        raise BadRequest(f"'task' is longer than {MAX_TASK_CHARS} characters.")
    if not isinstance(language, str) or not language.strip():
        raise BadRequest("'language' must be a string such as 'python'.")
    if tests is not None and (not isinstance(tests, str) or len(tests) > MAX_TESTS_CHARS):
        raise BadRequest(f"'tests' must be a string under {MAX_TESTS_CHARS} characters.")
    try:
        rounds = int(body.get("max_rounds", MAX_ROUNDS_LIMIT))
    except (TypeError, ValueError) as exc:
        raise BadRequest("'max_rounds' must be an integer.") from exc
    return {
        "task": task.strip(),
        "language": normalise_language(language),
        "tests": tests,
        "max_rounds": max(1, min(rounds, MAX_ROUNDS_LIMIT)),
        "verify": bool(body.get("verify", True)),
    }


def lambda_handler(event, context):
    global _llm, _store
    request_id = getattr(context, "aws_request_id", "local")
    try:
        req = parse_request(event)
    except BadRequest as exc:
        return _response(400, {"error": str(exc)})

    _llm = _llm or build_llm()
    _store = _store or S3Store(os.environ["OUTPUT_BUCKET"])
    agent = CodeGenAgent(_llm, max_rounds=req["max_rounds"])
    result = agent.run(req["task"], req["language"], tests=req["tests"], verify=req["verify"])

    log.info(json.dumps({
        "request_id": request_id, "model": _llm.model_id, "language": result.language,
        "status": result.status, "rounds": result.rounds, "llm_calls": result.llm_calls,
        "input_tokens": result.input_tokens, "output_tokens": result.output_tokens,
        "latency_s": result.latency_s, "error": result.error,
    }))
    if not result.code:
        return _response(502, {"error": "Code generation failed.", "detail": result.error, "request_id": request_id})

    meta = result.to_dict(include_attempts=True) | {"model": _llm.model_id, "request_id": request_id}
    try:
        locations = _store.save(object_prefix(), result.code, result.language, result.tests, meta)
    except Exception as exc:  # still return the code if saving fails
        log.exception("Saving to S3 failed")
        locations = {"error": f"Saving failed: {type(exc).__name__}"}

    body = result.to_dict() | {"model": _llm.model_id, "request_id": request_id, "saved_to": locations}
    return _response(200, body)
