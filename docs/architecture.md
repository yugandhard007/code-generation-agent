# Architecture

## Request path (deployed)

```mermaid
flowchart LR
    C[Client<br/>SigV4-signed POST] -->|/dev/generate| G[API Gateway<br/>HTTP API<br/>IAM auth + throttling]
    G --> L[Lambda<br/>codegen_agent.handler]
    subgraph L2[Inside the Lambda]
      direction TB
      A1[Coder call] --> X[Extract code]
      A2[Tester call<br/>spec only] --> T[Unit tests]
      X --> S[Sandbox<br/>subprocess, no env,<br/>CPU/mem/time limits]
      T --> S
      S -->|fail: report| A1
    end
    L --- L2
    L2 <-->|Converse API| B[Amazon Bedrock<br/>Claude]
    L2 -->|solution, tests,<br/>result.json| S3[(S3<br/>encrypted, private,<br/>30-day expiry)]
    L -.logs, traces.-> CW[CloudWatch + X-Ray]
```

## The loop

```mermaid
sequenceDiagram
    participant U as Caller
    participant A as Agent
    participant M as Claude (Bedrock)
    participant S as Sandbox
    U->>A: task, language, optional tests
    A->>M: coder prompt (task)
    M-->>A: code
    alt caller sent no tests
        A->>M: tester prompt (task only, never the code)
        M-->>A: test_* functions
    end
    loop up to max_rounds
        A->>S: run code against tests
        S-->>A: passed / failures / timeout
        alt all pass
            A-->>U: code, status "verified"
        else failures and rounds left
            A->>M: same conversation + failure report
            M-->>A: revised code
        end
    end
    A-->>U: best attempt, status "unverified"
```

## Design decisions

| Decision | Why |
|---|---|
| Separate tester call that never sees the code | If one call writes both, the same misunderstanding ends up in code and tests, and the tests pass anyway. |
| Repair prompt lets the model reject a wrong test | Model-written tests are sometimes wrong. Without this the agent "fixes" correct code to satisfy a bad test. |
| Keep the best attempt, not the last | A repair round can make things worse; the agent returns the version that passed the most tests. |
| Sandbox gets an empty environment | Lambda puts AWS credentials in env vars. Generated code must never read them. |
| No pytest in the sandbox | A 60-line runner keeps the Lambda package dependency-free (boto3 is in the runtime). |
| boto3 Converse for Bedrock | One request shape for every Bedrock chat model; switching models is a config change. |
| IAM auth + throttling + reserved concurrency | An open URL lets anyone spend your Bedrock budget. |
| `max_rounds` capped at 2 behind the API | API Gateway HTTP APIs time out at 30 s. Longer runs use the CLI, or an async job (see Roadmap in README). |

## Limits of the sandbox

The subprocess cannot see credentials and is time, CPU, memory and file-size limited, but it can still open network connections and read the Lambda's file system. That is acceptable for a single-tenant tool where the caller writes the task. For a multi-tenant service, move execution into an isolated runner with no network (Firecracker/gVisor, or a separate Lambda in a VPC without egress).
