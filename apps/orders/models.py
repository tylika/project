"""
Моделі замовлення.

Order — це одне замовлення користувача (один або кілька квитків на одну подію).
Ticket — конкретний квиток у складі Order, прив'язаний до Seat. У ticket'а є власний UUID
(unique_code), щоб публічна посилання на верифікацію не виказувала ID із БД.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.tickets.models import Seat


class Order(models.Model):
    """Замовлення користувача. Статус відображає поточний стан угоди."""

    class Status(models.TextChoices):
        # PENDING — кошик підтверджено, місця тримаються, але ще не оплачено
        PENDING = "pending", "Очікує оплати"
        PAID = "paid", "Оплачено"
        CANCELLED = "cancelled", "Скасовано"

    # Користувач може видалити акаунт — тоді нам історично важливо лишити Order для звітності,
    # тому SET_NULL + null=True (а не CASCADE).
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Користувач",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )

    total_price = models.DecimalField(
        verbose_name="Сума",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
    )

    status = models.CharField(
        verbose_name="Статус",
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Замовлення"
        verbose_name_plural = "Замовлення"
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"Замовлення #{self.pk} ({self.get_status_display()})"


class Ticket(models.Model):
    """Один квиток = одне місце у складі Order.

    unique_code (UUID) — публічний ідентифікатор, який зашитий у QR-код.
    Не використовуємо звичайний pk, бо за послідовним ID можна вгадати чужі квитки.
    """

    order = models.ForeignKey(
        Order,
        verbose_name="Замовлення",
        on_delete=models.CASCADE,
        related_name="tickets",
    )

    # Seat прив'язаний до конкретного квитка через OneToOne не зробимо — формально один Seat
    # може опинитися у скасованому замовленні і потім у новому. Тому ForeignKey + перевірка
    # цілісності на рівні Seat.is_reserved.
    seat = models.ForeignKey(
        Seat,
        verbose_name="Місце",
        on_delete=models.PROTECT,
        related_name="tickets",
    )

    # uuid4 — криптографічно випадковий, неможливо перебрати
    unique_code = models.UUIDField(
        verbose_name="Унікальний код",
        default=uuid.uuid4,
        editable=False,
        unique=True,
    )

    # ImageField зі шляхом media/qrcodes/. blank=True — поки оплата не пройде, QR не генерується.
    qr_code = models.ImageField(
        verbose_name="QR-код",
        upload_to="qrcodes/",
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Квиток"
        verbose_name_plural = "Квитки"
        ordering = ("seat__row", "seat__number")

    def __str__(self) -> str:
        return f"Квиток {self.unique_code} ({self.seat})"
