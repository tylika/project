"""
Кастомний менеджер для моделі User.

Потрібен тому, що дефолтний UserManager Django вимагає поле `username`
для створення користувача. Ми ж робимо вхід за email — тому переписуємо
create_user / create_superuser так, щоб вони працювали саме з email.
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    """Менеджер користувачів з email замість username як ідентифікатором."""

    # Менеджер має використовуватись і у міграціях — інакше там буде стара логіка.
    # Django сам це підхопить, але рядок нижче — добра практика.
    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra_fields: Any):
        """Спільна логіка для create_user і create_superuser — щоб не дублювати код."""
        if not email:
            # Явна помилка краща за NULL у БД, який зловиш на наступному кроці
            raise ValueError("Email обов'язковий для створення користувача")

        # normalize_email опускає в lower-case доменну частину (User@GMAIL.com → User@gmail.com).
        # Це запобігає дублюванню юзерів з різним регістром у домені.
        email = self.normalize_email(email)

        # self.model = User — підставиться автоматично, тут можна не імпортувати клас.
        user = self.model(email=email, **extra_fields)
        # set_password хешує пароль (PBKDF2 за замовчуванням); зберігати plain — критична помилка.
        user.set_password(password)
        # using=self._db — підтримка multi-db; у нас одна БД, але це стандартна практика.
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields: Any):
        """Звичайний користувач: is_staff=False, is_superuser=False."""
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str, password: str | None = None, **extra_fields: Any):
        """Адмін: створюється командою `createsuperuser`. Має повний доступ."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        # Захищаємось від помилки, коли хтось викличе create_superuser з is_staff=False
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Суперкористувач повинен мати is_staff=True")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Суперкористувач повинен мати is_superuser=True")

        return self._create_user(email, password, **extra_fields)
