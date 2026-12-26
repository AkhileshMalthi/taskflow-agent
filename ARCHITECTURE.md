# Architecture

This document describes what the code does **today**. Planned features are marked as such.

## Overview

Taskflow reads a conversation message, asks an LLM (large language model, here via Groq) to find tasks, and creates them in a mock platform. Services talk through RabbitMQ (a server that passes messages between programs).

```mermaid
flowchart LR
    CLI[Ingestor CLI] -->|conversation.message_received| EX{{"Exchange: taskflow"}}
    UI[Streamlit UI] -->|conversation.message_received| EX
    EX --> Q1[(conversation_messages)]
    Q1 --> EXT[Extractor]
    EXT <-->|prompt / tasks| LLM[Groq LLM]
    EXT -->|task.extracted| EX
    EX --> Q2[(extracted_tasks)]
    Q2 --> PM[Platform Manager]
    PM -->|task.created| EX
    EX --> Q3[("task_results (no consumer)")]
    PM --> OUT[Terminal output + memory]
```

An exchange (RabbitMQ router that copies messages into queues) receives every event. A queue (a waiting line of messages) holds them until a service reads them.

## Message flow

```mermaid
sequenceDiagram
    participant S as CLI or UI
    participant R as RabbitMQ
    participant E as Extractor
    participant L as LLM
    participant P as Platform Manager

    S->>R: conversation.message_received
    R->>E: message
    E->>L: system prompt + message text
    L-->>E: list of tasks
    loop each task
        E->>R: task.extracted
        R->>P: task
        P->>P: store in memory, print to terminal
        P->>R: task.created
    end
```

Nothing flows back to the UI. The UI cannot show extracted tasks yet.

## Processes

| Process | Started by | Code | Job |
|---|---|---|---|
| Ingestor CLI | `run_service.py ingestor` | `taskflow/backend/ingestor/service.py` | Reads typed messages and publishes them |
| Extractor | `run_service.py extractor` | `taskflow/backend/extractor/service.py` | Turns a message into tasks |
| Platform Manager | `run_service.py platform_manager` | `taskflow/backend/platform_manager/service.py` | Creates mock tasks |
| Frontend | `run_service.py frontend` | `taskflow/frontend/app.py` | Web form that publishes messages |

`run_service.py all` starts the extractor, Platform Manager and frontend as separate processes. It does not start the CLI.

## Events

Event classes live in `taskflow/shared/events.py`. They are Pydantic models (Python classes that validate their data), sent as JSON.

| Routing key (label used to pick queues) | Queue | Sent by | Read by |
|---|---|---|---|
| `conversation.message_received` | `conversation_messages` | Ingestor CLI, UI | Extractor |
| `task.extracted` | `extracted_tasks` | Extractor | Platform Manager |
| `task.created` | `task_results` | Platform Manager | Nobody |
| `task.failed` | `task_results` | Nobody yet: a bug stops the Platform Manager from sending it | Nobody |

A service acknowledges (tells RabbitMQ to delete) a message after its handler returns.

## Supporting modules

| Module | Job | Used today? |
|---|---|---|
| `backend/main.py` | Picks and starts services | Yes |
| `backend/utils/messaging.py` | Connect, publish, consume, create queues | Yes |
| `backend/utils/llms.py` | Creates the LLM client | Yes |
| `backend/utils/prompts.py` | Extraction prompt (no examples in it, despite the function name) | Yes |
| `models/extractor.py` | Shape of the LLM answer | Yes |
| `backend/config/` | Settings and logging | Yes |
| `core/` | Task states, rules and four adapter interfaces | **Not yet.** Built for the next version |
| `storage/` | PostgreSQL tables, migrations and locking | **Not yet.** Built for the next version |
| `adapters/` | Pydantic AI agent that proposes new, changed and rejected tasks | **Not yet.** Built for the next version |

## Configuration

All settings come from environment variables. The application does not read `.env` by itself.

| Variable | Default | Purpose |
|---|---|---|
| `GROQ_API_KEY` | none | Key for the LLM |
| `TASKFLOW_MODEL_PROVIDER` | `groq` | LLM provider. Only the Groq package is installed |
| `TASKFLOW_MODEL_NAME` | `openai/gpt-oss-120b` | Model name |
| `RABBITMQ_HOST`, `RABBITMQ_PORT` | `localhost`, `5672` | Broker address |
| `RABBITMQ_USERNAME`, `RABBITMQ_PASSWORD` | empty | Broker login |
| `RABBITMQ_EXCHANGE` | `taskflow` | Keep the default. Queue setup ignores this value |
| `LOG_LEVEL`, `LOG_DIR`, `LOG_FILE` | `INFO`, `logs`, `taskflow.log` | Logging |

## Known design gaps

| Gap | Effect |
|---|---|
| Tasks exist only in Platform Manager memory | A restart loses them, and the UI cannot read them |
| No dead-letter queue (place where failed messages are kept) | Failed messages are lost |
| LLM errors are caught and ignored | The message is deleted and looks like "no tasks found" |
| `task.failed` cannot be built | A failed task creation loses the task with no event |
| Nobody reads `task_results` | The queue grows without limit |
| Consumers do not reconnect | A broker restart stops the service |
| Only mock platforms | No real Trello, ClickUp or Jira tasks |

The diagrams in `assets/` show the intended design, including task update and delete. The code only creates tasks.
