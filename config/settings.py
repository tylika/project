"""
Django settings для проєкту TicketHub.

Усі секрети та змінні, що залежать від оточення (DEV/PROD), читаємо через django-environ.
Жодного хардкоду паролів чи ключів — лише з .env або змінних середовища.
"""

from pathlib import Path

import environ

# BASE_DIR — корінь проєкту (там, де лежить manage.py).
# Path(__file__) — це config/settings.py, тому два .parent піднімають нас до кореня.
BASE_DIR = Path(__file__).resolve().parent.parent

# Ініціалізуємо environ і одразу задаємо типи + дефолти для безпеки.
# Якщо змінної немає у .env — буде використано дефолт (там, де він безпечний).
env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CSRF_TRUSTED_ORIGINS=(list, ["http://localhost", "http://127.0.0.1"]),
    SECURE_SSL=(bool, False),
)

# Читаємо .env файл, якщо він є. На проді можна підкладати змінні через docker env_file.
environ.Env.read_env(BASE_DIR / ".env")

# --- Базові налаштування ---

# SECRET_KEY читаємо лише з оточення — інакше Django впаде при старті, і це правильно:
# краще явна помилка, ніж тихий запуск із дефолтним ключем.
SECRET_KEY = env("SECRET_KEY")

DEBUG = env("DEBUG")

ALLOWED_HOSTS = env("ALLOWED_HOSTS")

CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")


# --- Додатки ---

# Розбиваємо на групи для читабельності (Django built-ins / third-party / наші)
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    # Поки що сторонніх додатків, що потребують реєстрації, немає
]

# Локальні apps реєструємо з префіксом 'apps.' — узгоджено зі структурою директорій
LOCAL_APPS = [
    "apps.accounts",
    "apps.events",
    "apps.tickets",
    "apps.orders",
    "apps.recommendations",
    "apps.core",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS


# --- Middleware ---

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "config.urls"


# --- Шаблони ---

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Загальна папка templates/ на рівні кореня — там тримаємо base.html і шаблони apps
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# --- База даних ---

# env.db_url парсить DATABASE_URL у формат, який очікує Django (ENGINE/NAME/USER/...).
# Це зручніше за окремі змінні DB_HOST/DB_PORT/тощо.
DATABASES = {
    "default": env.db_url("DATABASE_URL"),
}


# --- Кастомний користувач (буде реалізований на Етапі 2) ---
# Налаштовуємо одразу, щоб міграції стартували з потрібною моделлю.
AUTH_USER_MODEL = "accounts.User"


# --- Валідатори паролів ---

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# --- Інтернаціоналізація ---

LANGUAGE_CODE = "uk"
TIME_ZONE = "Europe/Kyiv"
USE_I18N = True
# USE_TZ=True — дати у БД зберігаються в UTC, конвертуються при відображенні
USE_TZ = True


# --- Статика та медіа ---

STATIC_URL = "/static/"
# STATICFILES_DIRS — звідки збирати при collectstatic (наша робоча папка зі стилями/js)
STATICFILES_DIRS = [BASE_DIR / "static"]
# STATIC_ROOT — куди збирати (читає nginx); має існувати на проді
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"


# --- Celery ---

# Беремо URL із env, щоб локально/в docker/на проді могло бути різне
CELERY_BROKER_URL = env("REDIS_URL")
CELERY_RESULT_BACKEND = env("REDIS_URL")
# Серіалізатор JSON — безпечніше за pickle (pickle може виконати довільний код при десеріалізації)
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE


# --- OpenAI ---

# Якщо ключа немає — модуль рекомендацій впаде у fallback (Етап 5)
OPENAI_API_KEY = env("OPENAI_API_KEY", default="")


# --- Безпека ---

# Захист від MIME-sniffing: браузер не намагатиметься "вгадати" Content-Type
SECURE_CONTENT_TYPE_NOSNIFF = True
# X-Frame-Options: DENY — захист від clickjacking (нікому не дозволено embed'ити наш сайт у iframe)
X_FRAME_OPTIONS = "DENY"
# Не світимо повний referer на зовнішні домени — захист приватності користувачів
SECURE_REFERRER_POLICY = "same-origin"

# session/csrf-cookie: HttpOnly блокує доступ із JS (захист від XSS-крадіжки сесії)
SESSION_COOKIE_HTTPONLY = True
# SameSite=Lax — CSRF-cookie не відправляється на крос-сайтові POST, але працює для звичайної навігації
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SAMESITE = "Lax"

# На проді працюємо за nginx, який термінує SSL і ставить X-Forwarded-Proto.
# Без цього header'а Django не знатиме, що з'єднання захищене.
if env("SECURE_SSL"):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True
    # HSTS: браузер сам редиректить http→https на цьому домені наступний рік.
    # ВКЛЮЧАТИ ЛИШЕ якщо точно HTTPS працює — інакше домен "залипне" недоступним.
    SECURE_HSTS_SECONDS = 31536000  # 1 рік
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True


# --- Логи ---

# Простий логер у stdout — підхопиться docker logs
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
}


DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Куди редиректить після логіну/логауту — використає accounts на Етапі 2
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "accounts:profile"
LOGOUT_REDIRECT_URL = "events:list"
