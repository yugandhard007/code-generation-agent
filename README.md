# Code Generation Agent

**A serverless agent on AWS that writes code, writes its own unit tests, runs them in a sandbox and repairs the code until the tests pass.**

**Demo** (live run: two one-line specs turned into code that passed its own tests; recorded with Claude): [full video with captions](assets/demo.mp4)

![Demo](assets/demo.gif)

Send a request like *"parse durations such as 1h30m into seconds, reject repeated units"* to an API. Claude on Amazon Bedrock writes the code, a second call writes tests from the spec alone, the code runs against those tests in a locked-down subprocess, and failures go back to the model for repair. You get the code, the tests, a pass/fail report, and a copy of everything in S3.

![Python](https://img.shields.io/badge/python-3.11%2B-blue) ![AWS](https://img.shields.io/badge/AWS-Lambda%20%7C%20API%20Gateway%20%7C%20Bedrock%20%7C%20S3-orange) ![Tests](https://img.shields.io/badge/tests-59%20passing-brightgreen) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## Why

A one-shot "write me code" call returns something that looks right. Whether it runs, handles the edge cases in the spec, or even parses is left to the user. This project closes that gap the way an engineer would: test first, then fix what fails. It also measures whether the loop is worth its extra calls, on a benchmark with hidden tests.

## How it works

```mermaid
flowchart LR
    C[Client] -->|POST /generate| G[API Gateway<br/>IAM auth, throttled]
    G --> L[Lambda]
    L -->|1. write code| B[Claude on Bedrock]
    L -->|2. write tests from spec| B
    L -->|3. run| S[Sandbox]
    S -->|4. failures| L
    L -->|5. repair| B
    L --> S3[(S3: code, tests,<br/>result.json)]
```

1. **Coder** writes the solution from the task.
2. **Tester** writes 4 to 8 unit tests from the task only. It never sees the code, so a misunderstanding in one is unlikely to be copied into the other.
3. **Sandbox** runs the code against the tests in a separate process with no environment variables (no AWS credentials), and CPU, memory, file-size and wall-clock limits.
4. **Repair**: failures go back to the coder in the same conversation. The prompt allows it to keep its behaviour when a test asserts something the spec never asked for.
5. The best attempt (most tests passed) is returned with status `verified`, `unverified` or, for languages it can't execute yet, `not_executed`.

More detail, the sequence diagram and design trade-offs: [docs/architecture.md](docs/architecture.md).

## Results

Benchmark: 23 tasks in [`evals/tasks.py`](evals/tasks.py) (parsers, data structures, algorithms, a token-bucket rate limiter, a RAG text chunker, an expression evaluator...). Each spec contains the details a quick draft tends to miss. Scoring uses **hidden tests the agent never sees**, and every hidden test suite is checked against a reference solution in CI, so a failure means the generated code is wrong, not the test.

| Mode | What it is |
|---|---|
| `starter` | The baseline Lambda this project grew from: one-line prompt, fence stripping only when the reply starts with a fence |
| `single` | This repo's prompts and code extraction, one call, no tests |
| `agent` | Full loop: code, tests, sandbox, up to 3 repair rounds |

<!-- RESULTS:START -->
_Run `make eval` to fill this table (see "Run the benchmark" below). It runs on the Claude API by default; the deployed service uses Bedrock._
<!-- RESULTS:END -->

## Quick start (local)

```bash
git clone https://github.com/yugandhard007/code-generation-agent.git
cd code-generation-agent
python -m venv .venv && source .venv/bin/activate
make install          # pip install -e ".[dev]"
make test             # 59 offline tests, no API calls

# Bedrock (uses your AWS credentials, region us-west-2 by default)
codegen "write roman_to_int(s); accept lowercase; raise ValueError on bad input"

# or the Claude API directly
export LLM_PROVIDER=anthropic   # after `ant auth login`, or with ANTHROPIC_API_KEY set
codegen "an LRU cache class with O(1) get and put" --model claude-opus-5-5
```

Output: the code on stdout, a one-line status (`status=verified rounds=1 tests=6/6 ...`) on stderr, and `outputs/code-output/<date>/<id>/{solution.py,test_solution.py,result.json}`.

Bring your own tests to skip test generation: `codegen "..." --tests my_tests.py`.

## Deploy to AWS

Needs the [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html) and Bedrock access to an Anthropic model in your region.

```bash
make deploy           # sam build + sam deploy --guided
python scripts/call_api.py <ApiUrl from the stack outputs> "implement binary search returning the first index"
```

What the stack creates ([`infra/template.yaml`](infra/template.yaml)):

| Resource | Settings |
|---|---|
| HTTP API, stage `dev`, `POST /generate` | IAM (SigV4) auth, 2 req/s steady, burst 5 |
| Lambda (Python 3.13, arm64, 1 GB, 60 s) | Reserved concurrency 5, X-Ray tracing, structured JSON logs |
| IAM role | `bedrock:InvokeModel` on Anthropic models and inference profiles, `s3:PutObject` on `code-output/*` only |
| S3 bucket | Private, encrypted, objects expire after 30 days |
| Log group | 14-day retention |

### API

```http
POST /dev/generate
{"task": "implement binary search", "language": "python", "tests": "optional", "max_rounds": 2, "verify": true}
```

```json
{
  "status": "verified", "rounds": 1, "llm_calls": 2,
  "code": "def binary_search(arr, target): ...",
  "tests": "from solution import binary_search ...",
  "final_report": {"collected": 6, "passed": 6, "ok": true, "failures": []},
  "input_tokens": 812, "output_tokens": 655, "latency_s": 5.1,
  "model": "us.anthropic.claude-haiku-4-5-20251001-v1:0",
  "saved_to": {"code": "s3://.../solution.py", "tests": "s3://.../test_solution.py", "meta": "s3://.../result.json"}
}
```

Bad input gets a `400` with a message, model failures a `502`. The old `{"key": "python", "message": "..."}` request shape is still accepted.

## Run the benchmark

The benchmark runs on the Claude API by default, so no AWS account is needed. Bedrock is an option.

```bash
make eval-offline                        # harness check with reference answers, free
ant auth login                           # or: export ANTHROPIC_API_KEY=...
make eval                                # Claude API, claude-opus-5-5 by default
MODEL_ID=claude-sonnet-5-5 make eval     # compare models
make eval-bedrock                        # Amazon Bedrock, Claude Haiku 4.5 by default
```

Each run writes `evals/results/<model>-<time>.{json,md}`: pass rate per mode, average LLM calls, p50/p90 latency, token counts, estimated cost per task, and how often the agent's own "verified" label agreed with the hidden tests. `--update-readme` copies the table into this README. If any run hits an API or sandbox error, nothing is written, so a broken environment never shows up as a 0% score.

## What changed from the baseline

This started from a minimal tutorial Lambda (API Gateway to Lambda to Bedrock, save one `.py` to S3). Everything below is new:

| Area | Baseline | This project |
|---|---|---|
| Correctness | No check at all | Model-written tests run in a sandbox, repair loop, best attempt kept |
| Output parsing | Stripped a fence only if the reply began with one | Finds fenced blocks anywhere, prefers the requested language |
| File naming | `HHMMSS.py`: collisions within a second and across days, `.py` for every language | Date path + random id, right extension per language, tests and metadata saved alongside |
| Security | Public URL, broad role | IAM auth, throttling, reserved concurrency, least-privilege role, credentials stripped from the sandbox, private encrypted bucket |
| Errors | Crashed with a 502 on bad JSON or a missing field | Validation with clear `400`s, `502` on model failure, code still returned if S3 fails |
| Models | One hard-coded Bedrock model | Any Bedrock Converse model or the Claude API, set by env var |
| Proof | One manual curl | 59 unit tests, CI, a 23-task benchmark with verified hidden tests |
| Infra | Clicked together in the console | One SAM template |

## Project layout

```
src/codegen_agent/
  agent.py      generate -> test -> repair loop
  llm.py        Bedrock Converse, Claude API and scripted backends
  sandbox.py    isolated test runner
  extract.py    code extraction from model replies
  prompts.py    all prompts in one place
  handler.py    Lambda entry point
  storage.py    S3 and local storage
  cli.py        `codegen` command
evals/          benchmark tasks, reference solutions, runner, results
infra/          SAM template
tests/          offline test suite
docs/           architecture
```

## Roadmap

- Async jobs (API returns a job id, a worker runs longer loops) to lift the 30-second API limit.
- Execute JavaScript/TypeScript tests in the sandbox, not only Python.
- Run the sandbox in a network-isolated runner for multi-tenant use.
- Add a pass@k mode and a cost/quality comparison across Claude models.

## License

MIT
