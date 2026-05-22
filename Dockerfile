# Базовий образ: slim — компактний варіант із мінімумом системних пакетів
FROM python:3.11-slim

# Налаштування Python для контейнеризованого запуску:
# PYTHONDONTWRITEBYTECODE — не створювати .pyc файли
# PYTHONUNBUFFERED — друкувати логи одразу, без буферизації (інакше їх не видно у docker logs)
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Системні бібліотеки: libpq для psycopg2, gcc на випадок збірки колес
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Робоча директорія усередині контейнера
WORKDIR /app

# Спочатку копіюємо тільки requirements — Docker кешуватиме шар із залежностями,
# якщо файл не змінився, і не перевстановлюватиме їх при кожному білді коду.
COPY requirements.txt /app/
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Тепер копіюємо весь код проєкту
COPY . /app/

# Робимо entrypoint виконуваним. CRLF→LF — щоб не зловити "bad interpreter" на Windows-хостах.
RUN sed -i 's/\r$//' /app/scripts/entrypoint.sh \
    && chmod +x /app/scripts/entrypoint.sh

# Створюємо не-root користувача — запускати веб-сервіси під root небезпечно
RUN useradd --create-home --shell /bin/bash appuser

# Створюємо директорії для media (постери, QR-коди) і статики з правильними правами.
# Без цього блоку Django не зможе писати QR-коди / постери — буде PermissionError.
RUN mkdir -p /app/media/qrcodes /app/media/posters /app/staticfiles \
    && chown -R appuser:appuser /app

USER appuser

# Gunicorn слухатиме 8000 — публікуємо порт для nginx
EXPOSE 8000

# ENTRYPOINT робить migrate + collectstatic, потім exec'ить CMD
ENTRYPOINT ["/app/scripts/entrypoint.sh"]

# Дефолтна команда: gunicorn для WSGI-додатку.
# У docker-compose можемо перевизначати (для celery worker'а — там entrypoint все одно
# зробить migrate, що безпечно: ідемпотентно).
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3"]
