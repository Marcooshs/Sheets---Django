#!/bin/sh
set -e

if [ -n "$POSTGRES_HOST" ]; then
  echo 'aguardando postgres...'
  python - <<'PY'
import sys, time, os
try:
    import psycopg
except Exception:
    sys.exit(0)

host=os.environ.get('POSTGRES_HOST','127.0.0.1')
port=int(os.environ.get('POSTGRES_PORT','5432'))
user=os.environ.get('POSTGRES_USER','postgres')
password=os.environ.get('POSTGRES_PASSWORD','postgres')
dbname=os.environ.get('POSTGRES_DB','postgres')

for _ in range(60):
    try:
        psycopg.connect(host=host, port=port, user=user, password=password, dbname=dbname).close()
        sys.exit(0)
    except Exception:
        time.sleep(1)
sys.exit(1)
PY
fi

python manage.py migrate --noinput
exec "$@"
