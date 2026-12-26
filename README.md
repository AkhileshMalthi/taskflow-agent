

# Taskflow Agent 2.0 (Event-Driven MVP)

[![CI](https://github.com/AkhileshMalthi/taskflow-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/AkhileshMalthi/taskflow-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

An event-driven MVP that extracts tasks from conversation messages with an LLM and RabbitMQ. Task creation is simulated.

---

## 🎯 MVP Features

- **📝 Message Ingestion**: Submit conversation messages through CLI or web UI
- **🤖 AI Task Extraction**: LLM-powered task extraction (Groq)
- **🏗️ Task Management**: Simulated task creation, printed to the console
- **⚡ Event-Driven**: RabbitMQ-based microservices architecture
- **🌐 Web Interface**: Streamlit form for submitting messages

---

## 🏗️ Architecture

```
[Ingestor Service] ---(RabbitMQ)---> [AI Task Extractor] ---(RabbitMQ)---> [Platform Manager]
        |                                     |                                    |
   Message Input                        Task Extraction                    Task Creation
    (CLI/Web UI)                        (LLM-powered AI)                 (Console/Mock)
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for details.

**Event Flow:**
1. **Ingestor** publishes `conversation.message_received` events
2. **AI Extractor** subscribes to messages, extracts tasks, publishes `task.extracted`  
3. **Platform Manager** subscribes to tasks, creates them, publishes `task.created` (`task.failed` does not work yet)

---

## Service Architecture

These diagrams show the intended design. Today the code only creates mock tasks.

### Services Design

![Services Design](assets/services-design.svg)

### AI Service

![AI Service](assets/AI-service.svg)

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- RabbitMQ (local or cloud)
- A [Groq API key](https://console.groq.com/keys)

### Steps

```bash
git clone https://github.com/AkhileshMalthi/taskflow-agent.git
cd taskflow-agent
uv sync

# Create your settings file, then add GROQ_API_KEY=... to it
cp .env.example .env

# Start RabbitMQ (keep this terminal open)
docker run -it --rm --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:4-management

# In a second terminal: start extractor, platform manager and web UI
uv run --env-file .env python run_service.py all
```

The application does not read `.env` by itself, so keep `--env-file .env`.

RabbitMQ management page: http://localhost:15672 (login `guest` / `guest`).

Open http://localhost:8501 and submit a message. **Created tasks are printed in the terminal.** The web UI does not show them yet.

### Example Messages to Try
- "We need to fix the login bug"
- "Can someone please review the new design?"
- "@john please update the documentation ASAP"

### Docker Compose (partly working)

The image builds. The full stack has not been tested, and the `ingestor` container stops because it has no keyboard input. Use the local setup above.

---

## 📋 Service Commands

```bash
uv run --env-file .env python run_service.py ingestor          # CLI message input
uv run --env-file .env python run_service.py extractor         # Task extraction service
uv run --env-file .env python run_service.py platform_manager  # Task creation service
uv run --env-file .env python run_service.py frontend          # Streamlit web UI
uv run --env-file .env python run_service.py all               # All except the CLI
```

To test without the web UI, run `extractor`, `platform_manager` and `ingestor` in three terminals. Tasks appear in the `platform_manager` terminal.

---

## ⚙️ Configuration

Put these in the `.env` file from [Quick Start](#-quick-start).

**Environment Variables:**
```bash
RABBITMQ_HOST=localhost
RABBITMQ_PORT=5672
RABBITMQ_USERNAME=
RABBITMQ_PASSWORD=
RABBITMQ_EXCHANGE=taskflow
LOG_LEVEL=INFO
GROQ_API_KEY=
TASKFLOW_MODEL_PROVIDER=groq
TASKFLOW_MODEL_NAME=openai/gpt-oss-120b
```

Keep `RABBITMQ_EXCHANGE=taskflow`; other values do not work yet. Set the log level with `LOG_LEVEL`, because the `--log-level` flag does not affect service logs.

---

## 🧪 Testing

No test needs RabbitMQ or an API key. The integration tests start a temporary PostgreSQL, so they need Docker. `uv run pytest tests/unit` does not.

```bash
uv run pytest
uv run pytest tests/unit/extractor/test_task_extractor.py
uv run pytest --cov=taskflow --cov-report=html
```

To score the new agent on labelled examples (calls Groq, so it needs `GROQ_API_KEY`):

```bash
uv run --env-file .env python -m evals.run
```

---

## 📊 What's Included

- **Ingestor**: Publishes messages from the CLI or web UI
- **AI Extractor**: LLM-powered task extraction (Groq)
- **Platform Manager**: Mock task creation, kept in memory
- **Streamlit UI**: Message submission only
- **Next version (not used by the app yet)**: task rules in `taskflow/core/`, PostgreSQL storage in `taskflow/storage/`, the agent in `taskflow/adapters/`
- **Containers**: The image builds; the Compose ingestor does not run yet

---

## 🔮 Next Steps (Beyond MVP)

- **Advanced LLM Features**: Add prompt engineering, few-shot learning, and support for more providers (OpenAI, Anthropic, Google)
- **Real Platforms**: Integrate with Trello, ClickUp, Jira APIs (replace mock integration)
- **Live Sources**: Slack/Teams webhooks for real-time ingestion (currently manual/CLI/web UI only)
- **Advanced UI**: React frontend with real-time WebSocket updates
- **Persistence**: Connect the new storage to the app (tasks are in memory today)
- **Authentication**: User management and multi-tenancy
- **Monitoring & Logging**: Improve observability, metrics, and logging configuration

---

## 🏗️ Project Structure

```
taskflow/
├── backend/
│   ├── ingestor/           # Message ingestion service
│   ├── extractor/          # AI task extraction service  
│   ├── platform_manager/   # Task creation service
│   ├── utils/              # Messaging, LLM client, prompts
│   ├── config/             # Configuration management
│   └── main.py             # Service orchestration
├── frontend/
│   └── app.py              # Streamlit web interface
├── core/                   # Task rules and adapter interfaces (next version)
├── storage/                # PostgreSQL tables and migrations (next version)
├── adapters/               # Pydantic AI task extractor (next version)
├── models/                 # LLM answer shapes
└── shared/
    └── events.py           # Event schemas and serialization
```

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality  
4. Submit a pull request

---

## 📄 License

MIT License - see LICENSE file for details

