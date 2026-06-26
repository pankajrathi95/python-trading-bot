#!/bin/sh
set -eu

PORT="${PORT:-8000}"
WORKERS="${GUNICORN_WORKERS:-2}"
THREADS="${GUNICORN_THREADS:-4}"
TIMEOUT="${GUNICORN_TIMEOUT:-60}"
BIND="${GUNICORN_BIND:-0.0.0.0:${PORT}}"

echo "[entrypoint] Running database migrations..."
python manage.py migrate --noinput

if [ "${RUN_COLLECTSTATIC:-1}" = "1" ]; then
  echo "[entrypoint] Collecting static files..."
  python manage.py collectstatic --noinput
fi

if [ "${CREATE_SUPERUSER:-0}" = "1" ] && [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]; then
  echo "[entrypoint] Ensuring superuser exists..."
  python manage.py shell <<'PY'
import os
from django.contrib.auth import get_user_model

User = get_user_model()
username = os.environ["DJANGO_SUPERUSER_USERNAME"]
email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")
password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")
if username and password and not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f"Created superuser {username}")
else:
    print("Superuser already exists or credentials incomplete; skipping")
PY
fi

cmd="${1:-gunicorn}"
if [ "$cmd" = "gunicorn" ]; then
  shift || true
  echo "[entrypoint] Starting gunicorn on ${BIND}..."
  exec gunicorn python_trading_bot.wsgi:application \
    --bind "$BIND" \
    --workers "$WORKERS" \
    --threads "$THREADS" \
    --timeout "$TIMEOUT" \
    --access-logfile - \
    --error-logfile - \
    --capture-output \
    "$@"
fi

echo "[entrypoint] Exec: $*"
exec "$@"
