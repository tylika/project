"""
ASGI-точка входу для асинхронних серверів (uvicorn/daphne).
У нашому стенді не використовується (Gunicorn = WSGI), але залишаємо файл —
це стандарт Django 5, і він може знадобитись для WebSocket'ів у майбутньому.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_asgi_application()
