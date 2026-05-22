"""
WSGI-точка входу для gunicorn (синхронний сервер).
Викликається при старті 'gunicorn config.wsgi:application'.
"""

import os

from django.core.wsgi import get_wsgi_application

# Стандартний прийом: вказуємо Django, який settings-модуль використовувати.
# Якщо змінна вже є в env — не перетираємо її.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
