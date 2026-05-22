"""
Кастомна модель користувача.

Чому AbstractUser, а не AbstractBaseUser?
- AbstractUser уже має поля first_name/last_name/is_staff/is_active/groups/permissions.
  Нам залишається лише замінити username на email і додати свої поля.
- AbstractBaseUser — низькорівневий варіант, де треба все писати з нуля. Для цього проєкту overkill.
"""

from __future__ import annotations

from django.contrib.auth.models import AbstractUser
from django.db import models

from .managers import UserManager


class User(AbstractUser):
    """Користувач системи TicketHub.

    Вхід виконується за email, а не за username. Поле username вимикаємо (`username = None`),
    щоб Django не створював зайвої колонки і не намагався робити її обов'язковою.
    """

    # Перекриваємо username батьківського класу — кажемо: цього поля не існує.
    username = None  # type: ignore[assignment]

    # unique=True — інакше не зможемо використовувати email як логін
    # (Django вимагає унікальності для USERNAME_FIELD).
    email = models.EmailField(
        verbose_name="Email",
        unique=True,
        help_text="Використовується як логін",
    )

    # Телефон — необов'язковий; формат не валідуємо суворо, бо номери бувають різні (UA/EU/UK).
    # blank=True дозволяє порожнє значення у формах, default='' — у БД (не NULL для CharField).
    phone = models.CharField(
        verbose_name="Телефон",
        max_length=32,
        blank=True,
        default="",
    )

    # Дата народження — потрібна, щоб у майбутньому фільтрувати події 18+.
    # null=True для DateField (на відміну від CharField, де use default='').
    date_of_birth = models.DateField(
        verbose_name="Дата народження",
        null=True,
        blank=True,
    )

    # Кажемо Django: ідентифікатор — це email
    USERNAME_FIELD = "email"
    # REQUIRED_FIELDS — поля, які `createsuperuser` запитає КРІМ USERNAME_FIELD і password.
    # email тут не дублюємо (він і так у USERNAME_FIELD), інакше Django видасть помилку.
    REQUIRED_FIELDS: list[str] = []

    # Підключаємо наш менеджер — інакше .objects.create_user() не працюватиме як треба
    objects = UserManager()

    class Meta:
        verbose_name = "Користувач"
        verbose_name_plural = "Користувачі"

    def __str__(self) -> str:
        # Зручне відображення в адмінці та логах
        return self.email
