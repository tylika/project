# TicketHub

Веб-сервіс продажу квитків на події з ШІ-рекомендаціями.

## Стек

- **Python 3.11** + **Django 5.0**
- **PostgreSQL 16** (через `psycopg2-binary`)
- **Redis 7** (брокер Celery + кеш сесій у майбутньому)
- **Celery 5** — фонові задачі (рекомендації)
- **Gunicorn** — WSGI-сервер
- **Nginx** — статика, проксі, єдина точка входу
- **Bootstrap 5** — UI без npm/збірки
- **OpenAI API** (`gpt-4o-mini`) — генерація рекомендацій
- **qrcode + Pillow** — QR-коди для квитків
- **Docker Compose** — локальний стенд

## Швидкий старт

### 1. Налаштування оточення

Скопіюй приклад env і заповни значення:

```bash
cp .env.example .env       # Linux / Mac
copy .env.example .env     # Windows PowerShell
```

Обов'язково задай:

- `SECRET_KEY` — будь-який довгий випадковий рядок (наприклад: `python -c "import secrets; print(secrets.token_urlsafe(50))"`)
- `OPENAI_API_KEY` — отримати на [platform.openai.com](https://platform.openai.com/api-keys). Якщо ключа немає — сервіс впаде у fallback (топ за продажами).

Решта дефолтів придатні для локальної розробки.

### 2. Підняти стенд

```bash
docker compose up --build
```

Підіймуться п'ять контейнерів: `db`, `redis`, `web`, `celery`, `nginx`. Entrypoint web-контейнера сам виконає `migrate` і `collectstatic`.

### 3. Створити суперкористувача та тестові дані

В окремому терміналі:

```bash
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py seed_events
```

`seed_events` створює 10 категорій, 5 локацій, 30 подій і по 50 місць на кожну подію.

### 4. Відкрити в браузері

- http://localhost/ — афіша подій
- http://localhost/admin/ — адмінка (увійти суперюзером)
- http://localhost/accounts/register/ — реєстрація

## Як отримати OpenAI API ключ

1. Зайти на https://platform.openai.com/
2. Створити обліковий запис → Settings → Billing — поповнити баланс (для `gpt-4o-mini` достатньо $5).
3. Settings → API keys → Create new secret key.
4. Скопіювати `sk-...` у `.env` як `OPENAI_API_KEY=`.

Без ключа TicketHub все одно працює — рекомендації показуються через fallback (топ-5 за продажами).

## Структура проєкту

```
config/         # Django: settings, urls, wsgi, asgi, celery
apps/
  accounts/     # Кастомний User (email замість username), auth
  events/       # Категорії, локації, події, афіша
  tickets/      # Місця (Seat), вибір місць, QR-перевірка
  orders/       # Кошик (session), замовлення, оплата, QR-генерація
  recommendations/  # OpenAI-сервіси + Celery-таска + fallback
  core/         # Спільні утиліти (резерв на майбутнє)
templates/      # Шаблони Django (Bootstrap 5)
static/         # Власні CSS/JS (поки мінімум)
media/          # Завантажені постери та згенеровані QR
nginx/          # Dockerfile та конфіг Nginx
scripts/        # entrypoint.sh — migrate + collectstatic
tests/          # pytest-django тести (12 тестів)
```

## Корисні команди

```bash
# Запуск тестів
docker compose run --rm web pytest

# Створити свіжі міграції після зміни моделей
docker compose run --rm web python manage.py makemigrations

# Зайти у Django shell
docker compose exec web python manage.py shell

# Подивитись логи celery (рекомендації)
docker compose logs -f celery

# Зупинити стенд і знести томи (включаючи БД!)
docker compose down -v
```

## Безпека (production checklist)

Перед деплоєм у прод перевір у `.env`:

- [ ] `DEBUG=False`
- [ ] `SECRET_KEY` — унікальний, не з прикладу
- [ ] `ALLOWED_HOSTS` — реальні домени, не `*`
- [ ] `CSRF_TRUSTED_ORIGINS` — твої HTTPS-домени
- [ ] `SECURE_SSL=True` — лише після того, як Nginx налаштовано на HTTPS

Файл `.env` НЕ повинен потрапляти у git (вже у `.gitignore`).

## Тести

```bash
docker compose run --rm web pytest -v
```

Покриваємо: моделі (Event, Seat unique constraint), створення Order, генерацію QR, мок OpenAI, доступ до приватних view'ів для анонімних користувачів.

## Архітектурні замітки

- **Кастомний User з email-логіном** (`apps/accounts/models.py`): `username=None`, `USERNAME_FIELD='email'`.
- **Кошик у сесії, а не моделі** (`apps/orders/cart.py`): простіше для джуна, "вмирає" з сесією.
- **Checkout у `transaction.atomic + select_for_update`** (`apps/orders/views.py::CheckoutView`): захист від гонки за одне місце.
- **UUID у URL квитка та `/verify/`** (`apps/tickets/models.py::Ticket.unique_code`): неможливо перебрати.
- **Рекомендації через Celery + кеш 24 год** (`apps/recommendations/tasks.py`): не дзвонимо в OpenAI на кожен перегляд профілю.
- **Three-tier fallback** для рекомендацій: пуста історія → топ продажів; виняток OpenAI → топ продажів; пуста AI-відповідь → топ продажів.
