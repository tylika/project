#!/bin/sh
# Entrypoint для web-контейнера.
# Тут стартові кроки, які треба виконати ПЕРЕД запуском gunicorn/celery.
#
# set -e — будь-яка помилка зупиняє скрипт (інакше можна стартонути сервер навіть
# якщо migrate упав, і отримати неконсистентну БД).
set -e

# Чекаємо, поки PostgreSQL почне приймати з'єднання.
# В docker-compose ми вже маємо healthcheck, але це fallback на випадок,
# якщо контейнер web стартує без docker-compose (наприклад, у Kubernetes).
echo "Чекаю на PostgreSQL..."
python <<'PYEOF'
import os
import time
import sys

import psycopg2
from urllib.parse import urlparse

url = urlparse(os.environ["DATABASE_URL"])
for attempt in range(30):  # 30 спроб по 1 секунді = 30 сек максимум
    try:
        psycopg2.connect(
            dbname=url.path.lstrip("/"),
            user=url.username,
            password=url.password,
            host=url.hostname,
            port=url.port or 5432,
        ).close()
        print("PostgreSQL готовий.")
        sys.exit(0)
    except psycopg2.OperationalError as exc:
        print(f"Спроба {attempt + 1}: {exc}")
        time.sleep(1)

print("PostgreSQL не відповідає 30 сек — здаюся.")
sys.exit(1)
PYEOF

# Застосовуємо міграції. --noinput — не запитуємо confirmation у контейнері.
echo "Застосовую міграції..."
python manage.py migrate --noinput

# Збираємо статику у STATIC_ROOT, звідки її віддає nginx.
# --clear — викидаємо стару статику перед збором (захист від "залежалих" файлів).
#echo "Збираю статику..."
#python manage.py collectstatic --noinput --clear

# exec — замінює процес шелла на gunicorn/celery. Без exec PID 1 — це shell,
# і Ctrl+C / docker stop не дойдуть до самого Python-процесу коректно.
echo "Стартую: $@"
exec "$@"
