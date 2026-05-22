"""
Тести створення Order і генерації QR.

QR-тест використовує тимчасову папку (tmp_path/MEDIA_ROOT через settings), щоб не пхати
файли в реальний MEDIA_ROOT.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.orders.models import Order, Ticket
from apps.orders.qr import generate_qr_for_ticket


@pytest.mark.django_db
def test_create_order_with_tickets(user, seat):
    """Можемо створити Order і прив'язати до нього Ticket — основа покупки."""
    order = Order.objects.create(
        user=user,
        total_price=seat.price,
        status=Order.Status.PENDING,
    )
    ticket = Ticket.objects.create(order=order, seat=seat)

    # unique_code генерується автоматично (default=uuid4)
    assert ticket.unique_code is not None
    # Зв'язок працює в обидва боки
    assert order.tickets.count() == 1
    assert ticket.order_id == order.pk


@pytest.mark.django_db
def test_generate_qr_creates_image_file(user, seat, settings, tmp_path):
    """generate_qr_for_ticket створює PNG-файл і пише в ticket.qr_code."""
    # Переадресовуємо MEDIA_ROOT у тимчасову папку — тест ізольований від реальних файлів
    settings.MEDIA_ROOT = str(tmp_path)

    order = Order.objects.create(user=user, total_price=Decimal("500"), status=Order.Status.PAID)
    ticket = Ticket.objects.create(order=order, seat=seat)

    generate_qr_for_ticket(ticket, "http://example.com/verify/abc/")

    ticket.refresh_from_db()
    assert ticket.qr_code  # FieldFile truthy = файл прив'язаний
    # Файл фактично існує і не порожній
    assert ticket.qr_code.size > 0
