"""
Налаштування Celery для проєкту TicketHub.

Celery — це окремий процес (worker), який виконує довгі/фонові задачі,
щоб не блокувати HTTP-запит до Django (наприклад, виклик OpenAI або генерація QR).
"""

import os

from celery import Celery

# Celery теж має знати, де лежать налаштування Django, бо @shared_task
# зчитуватиме CELERY_* змінні саме з django settings.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

# Назва "tickethub" — це просто human-readable ім'я застосунку у Celery
app = Celery("tickethub")

# config_from_object із namespace='CELERY' означає:
# Celery читатиме лише ті змінні з Django settings, які починаються на CELERY_*.
# Так ми тримаємо всю конфігурацію в одному файлі settings.py.
app.config_from_object("django.conf:settings", namespace="CELERY")

# autodiscover_tasks автоматично знаходить файли tasks.py в усіх INSTALLED_APPS.
# Завдяки цьому нам не треба вручну реєструвати кожну таску.
app.autodiscover_tasks()


@app.task(bind=True)
def debug_task(self):
    """Простий тест-таск: 'celery -A config worker' + виклик цього таску → перевірка зв'язку."""
    print(f"Request: {self.request!r}")
