#!/usr/bin/env python
"""manage.py — стандартна Django CLI-утиліта (runserver, makemigrations, тощо)."""

import os
import sys


def main() -> None:
    # Завжди вказуємо, де лежать налаштування — без цього Django не стартує
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        # Часта помилка джунів: забутий venv або не встановлений Django
        raise ImportError(
            "Не вдалося імпортувати Django. Переконайся, що він встановлений "
            "та активований правильний віртуальний environment (або запускаєш через docker)."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
