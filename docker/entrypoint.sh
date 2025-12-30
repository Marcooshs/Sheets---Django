#!/usr/bin/env sh
set -eu

echo "Aguardando o banco de dados em ${DB_HOST:-db}:${DB_PORT:-5432}..."

python - <<'PY'
import os
import time
import psycopg

host = os.getenv('DB_HOST', 'db')
port = os.getenv('DB_PORT', '5432')
dbname = os.getenv('DB_NAME', os.getenv('POSTGRES_DB', 'sheets_db'))
user = os.getenv('DB_USER', os.getenv('POSTGRES_USER', 'sheets_user'))
password = os.getenv('DB_PASSWORD', os.getenv('POSTGRES_PASSWORD', 'sheets_pass'))

retries = 30
for i in range(retries):
    try:
        psycopg.connect(
            host=host,
            port=port,
            dbname=dbname,
            user=user,
            password=password,
        ).close()
        print('Banco disponível! ✅')
        raise SystemExit(0)
    except Exception:
        time.sleep(2)

print('Erro: não consegui conectar ao Postgres.')
raise SystemExit(1)
PY

echo 'Aplicando migrações...'
python manage.py migrate --noinput

echo 'Coletando estáticos (se configurado)...'
python manage.py collectstatic --noinput || true

echo "Iniciando: $*"
exec "$@"
