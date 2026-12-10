#!/usr/bin/env bash
# Run from any directory; preserve the user's existing .env and database volume.
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v docker >/dev/null 2>&1; then
  echo "Установите и запустите Docker Desktop, затем повторите ./run.sh" >&2
  exit 1
fi
if ! docker info >/dev/null 2>&1; then
  echo "Docker недоступен. Запустите Docker Desktop и повторите ./run.sh" >&2
  exit 1
fi
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
PYTHON=.venv/bin/python
if ! "$PYTHON" -c 'import fastapi, uvicorn, sqlalchemy, psycopg, alembic, pydantic_settings, jinja2, httpx' >/dev/null 2>&1; then
  "$PYTHON" -m pip install -r requirements.lock
  "$PYTHON" -m pip install --no-deps -e .
fi
if [ ! -f .env ]; then
  cp .env.example .env
fi
docker compose up -d --wait db
"$PYTHON" -m alembic upgrade head
echo "Кабинет: http://127.0.0.1:${PORT:-8000}/ · остановить: Ctrl+C"
exec "$PYTHON" -m uvicorn app.main:app --reload --host 127.0.0.1 --port "${PORT:-8000}" "$@"
