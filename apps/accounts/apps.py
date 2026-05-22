from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    # name = повний шлях до пакета (apps.accounts), а не просто 'accounts',
    # бо ми тримаємо app у вкладеній директорії apps/
    name = "apps.accounts"
    # label = коротка унікальна назва, на яку посилаються міграції та FK
    label = "accounts"
    verbose_name = "Користувачі"
