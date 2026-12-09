import base64
import json

import boto3
import pytest
from moto import mock_aws

from codegen_agent import handler
from codegen_agent.llm import ScriptedLLM
from codegen_agent.storage import S3Store

FIXED = "```python\ndef add(a, b):\n    return a + b\n```"
TESTS = "```python\nfrom solution import add\n\ndef test_add():\n    assert add(2, 3) == 5\n```"


@pytest.fixture
def s3(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-west-2")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    with mock_aws():
        client = boto3.client("s3", region_name="us-west-2")
        client.create_bucket(Bucket="out", CreateBucketConfiguration={"LocationConstraint": "us-west-2"})
        monkeypatch.setattr(handler, "_store", S3Store("out", client))
        yield client


def event(body, b64=False):
    raw = json.dumps(body)
    if b64:
        return {"body": base64.b64encode(raw.encode()).decode(), "isBase64Encoded": True}
    return {"body": raw}


def test_end_to_end_saves_code_tests_and_metadata(s3, monkeypatch):
    monkeypatch.setattr(handler, "_llm", ScriptedLLM([FIXED, TESTS]))
    resp = handler.lambda_handler(event({"task": "add two numbers", "language": "python"}, b64=True), None)
    body = json.loads(resp["body"])
    assert resp["statusCode"] == 200 and body["status"] == "verified"
    keys = sorted(o["Key"] for o in s3.list_objects_v2(Bucket="out")["Contents"])
    assert len(keys) == 3 and keys[0].startswith("code-output/")
    assert {k.rsplit("/", 1)[1] for k in keys} == {"solution.py", "test_solution.py", "result.json"}


def test_starter_field_names_still_work(s3, monkeypatch):
    monkeypatch.setattr(handler, "_llm", ScriptedLLM(["```js\nconst x = 1;\n```"]))
    resp = handler.lambda_handler(event({"key": "javascript", "message": "a constant"}), None)
    body = json.loads(resp["body"])
    assert resp["statusCode"] == 200 and body["status"] == "not_executed"
    assert body["saved_to"]["code"].endswith("solution.js")  # not .py, as the starter did


@pytest.mark.parametrize("bad", [
    {"body": "not json"},
    {"body": "[1, 2]"},
    event({"language": "python"}),
    event({"task": "x" * 5000}),
    event({"task": "ok", "max_rounds": "many"}),
])
def test_bad_requests_get_400(bad, monkeypatch):
    monkeypatch.setattr(handler, "_llm", ScriptedLLM([]))
    assert handler.lambda_handler(bad, None)["statusCode"] == 400


def test_rounds_are_capped():
    req = handler.parse_request(event({"task": "x", "max_rounds": 50}))
    assert req["max_rounds"] == handler.MAX_ROUNDS_LIMIT


def test_model_failure_returns_502(s3, monkeypatch):
    monkeypatch.setattr(handler, "_llm", ScriptedLLM([]))
    resp = handler.lambda_handler(event({"task": "add"}), None)
    assert resp["statusCode"] == 502
