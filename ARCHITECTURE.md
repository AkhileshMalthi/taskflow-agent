# Architecture

Taskflow is being rebuilt. This page separates what exists from what is planned.

## Flow

```mermaid
flowchart LR
    S[Message source] --> E[Extractor agent]
    E -->|proposed changes| C[Core rules]
    C --> D[(PostgreSQL)]
    C --> A[Approval channel]
    A -->|yes / no / wait| D
    D --> W[Worker]
    W --> T[Task target]
```

An adapter (a small class that connects one outside tool) implements each outer box.

| Box | Interface in `core/ports.py` | Adapter today |
|---|---|---|
| Message source | `MessageSource` | None |
| Extractor agent | `TaskExtractor` | `adapters/pydantic_ai_extractor.py` |
| Approval channel | `ApprovalChannel` | None |
| Task target | `TaskTarget` | None (GitHub Issues planned) |

The worker (a background program that runs queued jobs) is not built.

## Task states

```mermaid
stateDiagram-v2
    [*] --> approval
    [*] --> accepted: approval turned off
    approval --> accepted: yes
    approval --> denied: no, or rejected in discussion
    approval --> waiting: wait
    waiting --> accepted: yes
    waiting --> denied: no, or rejected in discussion
    waiting --> approval: discussion settles it
    accepted --> created
    accepted --> failed
```

## Code

| Folder | Job |
|---|---|
| `taskflow/core/` | Data models, state rules, applying proposed changes. Imports no adapter |
| `taskflow/storage/` | Tables, Alembic migrations (versioned database changes), row locks |
| `taskflow/adapters/` | Outside tools |
| `evals/` | Labelled examples that score the agent |

## Rules the design depends on

- Task states live in PostgreSQL, not in the agent's memory.
- The agent only proposes changes. Plain code checks and applies them.
- The LLM call runs outside any database transaction. Tasks are reloaded and locked before changes are applied.
- A task target must find an item by task ID before creating one, so a retry makes no duplicate.

## Planned next

1. An API (FastAPI) and the worker.
2. The GitHub Issues adapter.
3. A React or Next.js client.
4. Slack input and approval.

The diagrams in `assets/` show the original design idea.
