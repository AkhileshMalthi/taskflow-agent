FROM python:3.11-slim

WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY taskflow/ ./taskflow/

RUN pip install --no-cache-dir uv

# Install the exact versions from uv.lock
RUN uv sync --frozen --no-dev
ENV PATH="/app/.venv/bin:$PATH"

CMD ["python", "-m", "taskflow.storage.migrate"]
