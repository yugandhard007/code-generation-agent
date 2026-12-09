from codegen_agent.extract import extract_code, normalise_language


def test_plain_reply_is_returned_trimmed():
    assert extract_code("\n def f():\n    return 1\n") == "def f():\n    return 1"


def test_fence_at_start_is_stripped():
    assert extract_code("```python\nx = 1\n```") == "x = 1"


def test_prose_before_fence_is_dropped():
    # The starter only stripped fences when the reply began with them.
    reply = "Here is the code:\n\n```python\nx = 1\n```\nHope this helps!"
    assert extract_code(reply, "python") == "x = 1"


def test_prefers_block_in_requested_language():
    reply = "```bash\npip install x\n```\n```python\nimport x\nx.run()\n```"
    assert extract_code(reply, "python") == "import x\nx.run()"


def test_unterminated_fence_is_handled():
    assert extract_code("```js\nconst a = 1;", "javascript") == "const a = 1;"


def test_language_aliases():
    assert normalise_language("Py") == "python"
    assert normalise_language("TS") == "typescript"
    assert normalise_language("golang") == "go"
