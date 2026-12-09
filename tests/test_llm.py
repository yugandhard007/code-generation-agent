from types import SimpleNamespace

import boto3
from botocore.stub import Stubber

from codegen_agent.llm import AnthropicLLM, BedrockConverseLLM, Message


def test_bedrock_converse_request_and_parsing():
    client = boto3.client("bedrock-runtime", region_name="us-west-2",
                          aws_access_key_id="x", aws_secret_access_key="x")
    stub = Stubber(client)
    stub.add_response(
        "converse",
        {
            "output": {"message": {"role": "assistant", "content": [{"text": "```python\nx=1\n```"}]}},
            "stopReason": "end_turn",
            "usage": {"inputTokens": 12, "outputTokens": 7, "totalTokens": 19},
            "metrics": {"latencyMs": 10},
        },
        {
            "modelId": "m",
            "system": [{"text": "sys"}],
            "messages": [{"role": "user", "content": [{"text": "hi"}]}],
            "inferenceConfig": {"maxTokens": 4096},
        },
    )
    with stub:
        r = BedrockConverseLLM(model_id="m", client=client).complete("sys", [Message("user", "hi")])
    assert r.text == "```python\nx=1\n```" and (r.input_tokens, r.output_tokens) == (12, 7)


def test_anthropic_backend_reads_text_blocks_only():
    class FakeMessages:
        def create(self, **kw):
            self.kw = kw
            return SimpleNamespace(
                stop_reason="end_turn",
                content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text="ok")],
                usage=SimpleNamespace(input_tokens=3, output_tokens=1),
            )

    fake = SimpleNamespace(messages=FakeMessages())
    r = AnthropicLLM(model_id="claude-opus-5-5", client=fake).complete("sys", [Message("user", "hi")])
    assert r.text == "ok"
    assert fake.messages.kw["model"] == "claude-opus-5-5" and fake.messages.kw["system"] == "sys"
