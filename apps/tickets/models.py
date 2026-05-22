

from __future__ import annotations

from decimal import Decimal

from django.db import models

from apps.events.models import Event


class Seat(models.Model):
    """Одне посадкове місце для конкретної події."""

    event = models.ForeignKey(
        Event,
        verbose_name="Подія",
        on_delete=models.CASCADE,
        related_name="seats",
    )

    # row — це CharField, а не IntegerField, бо у залах бувають літерні ряди ("A", "B")
    row = models.CharField(verbose_name="Ряд", max_length=8)
    # number — позитивне число, навіть нумерація з 1 (без 0)
    number = models.PositiveSmallIntegerField(verbose_name="Місце")

    price = models.DecimalField(
        verbose_name="Ціна",
        max_digits=10,
        decimal_places=2,
        default=Decimal("0"),
    )

    # is_reserved — простий булевий флаг: True, поки місце "тримається" в чиємусь замовленні.
    # Для прода краще було б TTL-лок у Redis (щоб бронь автоматично знімалася), але для
    # навчального проєкту цього достатньо.
    is_reserved = models.BooleanField(
        verbose_name="Заброньовано",
        default=False,
        help_text="True, якщо місце вже у замовленні (paid або pending)",
    )

    class Meta:
        verbose_name = "Місце"
        verbose_name_plural = "Місця"
        # Захист на рівні БД: на одну подію не може бути двох однакових (ряд, місце).
        # Це fail-safe навіть якщо логіка в коді пропустить дубль.
        constraints = [
            models.UniqueConstraint(
                fields=("event", "row", "number"),
                name="unique_seat_per_event",
            ),
        ]
        # Зручне сортування: ряд → місце
        ordering = ("row", "number")
        # Часто шукатимемо вільні місця на подію
        indexes = [
            models.Index(fields=("event", "is_reserved")),
        ]

    def __str__(self) -> str:
        return f"{self.event.title} — ряд {self.row}, місце {self.number}"

    @property
    def label(self) -> str:
        """Зручне відображення на схемі залу та у кошику."""
        return f"Ряд {self.row}, місце {self.number}"
