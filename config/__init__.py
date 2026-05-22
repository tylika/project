# Імпортуємо Celery app, щоб @shared_task знаходив його одразу при старті Django.
# Без цього імпорту таски можуть не зареєструватися у воркері.
from .celery import app as celery_app

__all__ = ("celery_app",)
