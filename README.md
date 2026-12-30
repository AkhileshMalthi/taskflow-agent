# Taskflow Agent

[![CI](https://github.com/AkhileshMalthi/taskflow-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/AkhileshMalthi/taskflow-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

An agent that follows a live discussion, collects tasks, asks for approval and creates them.

> **Under rebuild (0.2.0).** There is no runnable app yet. The `v0.1.0` tag holds the old one.

```
Read messages ──► Extract tasks ──► Ask approval (optional) ──► Create tasks
```

| Part | State |
|---|---|
| Task rules and adapter interfaces | Done |
| PostgreSQL storage and migrations | Done |
| Task extraction agent (Pydantic AI, Groq) | Written, not yet tested against a real model |
| Worker, API, GitHub Issues adapter | Not built |
| Web client, Slack | Not built |

See [ARCHITECTURE.md](ARCHITECTURE.md) for the design.

## Setup

You need Python 3.11+, [uv](https://docs.astral.sh/uv/) and Docker.

```bash
git clone https://github.com/AkhileshMalthi/taskflow-agent.git
cd taskflow-agent
uv sync
cp .env.example .env   # then add your GROQ_API_KEY
```

Start PostgreSQL and create the tables:

```bash
docker compose up
```

## Testing

```bash
uv run pytest              # integration tests start a temporary PostgreSQL in Docker
uv run pytest tests/unit   # no Docker needed
uv run ruff check .
```

Score the agent on labelled examples. This calls Groq, so it needs `GROQ_API_KEY`:

```bash
uv run --env-file .env python -m evals.run
```

## Project layout

```
taskflow/
├── core/       # Task states, rules, adapter interfaces
├── storage/    # PostgreSQL tables, migrations, locking
└── adapters/   # Connections to outside tools
evals/          # Labelled examples for the agent
tests/          # Unit and integration tests
```

## License

MIT, see [LICENSE](LICENSE).
