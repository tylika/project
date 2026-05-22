"""
Генерація QR-кодів для квитків.

Окремий модуль — щоб не мішати логіку рендеру з view'ами і легко тестувати/мокати.
"""

from __future__ import annotations

from io import BytesIO

import qrcode
from django.core.files.base import ContentFile

from .models import Ticket


def build_verify_url(request, unique_code) -> str:
    """Формує абсолютний URL для верифікації квитка.

    Окрема функція — щоб мати єдине джерело правди (бо URL зашитий у QR-зображення,
    змінити його після генерації не вийде).
    """
    # request.build_absolute_uri додає схему+хост, з урахуванням SECURE_PROXY_SSL_HEADER
    from django.urls import reverse
    relative = reverse("tickets:verify", kwargs={"unique_code": unique_code})
    return request.build_absolute_uri(relative)


def generate_qr_for_ticket(ticket: Ticket, verify_url: str) -> None:
    """Створює PNG зі QR-кодом і зберігає у ticket.qr_code.

    Параметр verify_url передається ззовні (а не береться з request), щоб функцію
    можна було викликати з Celery-таски, де request недоступний.
    """
    # qrcode.make повертає PilImage-обгортку; box_size — піксель на клітинку.
    img = qrcode.make(verify_url, box_size=8, border=2)

    # Зберігаємо у BytesIO (тимчасовий буфер), бо ImageField очікує файлоподібний об'єкт
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    # Ім'я файлу — на основі unique_code, щоб не було колізій
    filename = f"{ticket.unique_code}.png"

    # save=True викликає ticket.save() — пишемо файл у MEDIA_ROOT/qrcodes/ і оновлюємо поле
    ticket.qr_code.save(filename, ContentFile(buffer.getvalue()), save=True)
