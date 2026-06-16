FROM python:3.14-slim

WORKDIR /app

# Устанавливаем системные зависимости для sentence-transformers
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

# Устанавливаем uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Копируем только файлы зависимостей
COPY pyproject.toml uv.lock* ./

# Устанавливаем зависимости
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    uv sync --no-dev

# Копируем код
COPY . .

# Создаём папки для хранения
RUN mkdir -p /app/storage /app/temp_repos

# Точка входа — наш CLI
ENTRYPOINT ["python", "cli.py"]

# По умолчанию показываем help
CMD ["--help"]
