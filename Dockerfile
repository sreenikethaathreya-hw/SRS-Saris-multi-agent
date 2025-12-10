FROM python:3.12-slim
WORKDIR /app

COPY pyproject.toml .
RUN pip install uv
RUN uv sync

ENV PATH="/app/.venv/bin:$PATH"

RUN adduser --disabled-password --gecos "" saris && \
    chown -R saris:saris /app

COPY . .

USER saris

ENV PATH="/home/saris/.local/bin:$PATH"

CMD ["uv", "run", "python", "main.py"]