from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    label = "core"
    # 'core' — спільні утиліти, базові view (главна сторінка, помилки 404/500),
    # context processors. Корисно, щоб не пхати все це в config/.
    verbose_name = "Базові утиліти"
