"""
RecommendationLog — один запис означає одну сесію генерації рекомендацій для користувача.

Чому окрема модель з M2M, а не просто список ID у JSONField?
- Зручно робити запити "які події рекомендували саме цьому юзеру";
- M2M через through-таблицю — дає змогу зберегти reason для кожної пари (log, event)
  у майбутньому (зараз тримаємо reason одним полем у самому Log — для простоти джуна).
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.events.models import Event


class RecommendationLog(models.Model):
    """Снапшот рекомендацій для користувача у конкретний момент часу.

    reasoning — текст від ШІ, що пояснює загальну логіку (а конкретні reason'и
    для кожної події тримаємо у through-таблиці RecommendedEvent).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="Користувач",
        on_delete=models.CASCADE,
        related_name="recommendation_logs",
    )

    # Текстове "загальне" пояснення (наприклад: "За історією переваги до концертів та театру...")
    reasoning = models.TextField(
        verbose_name="Загальне пояснення",
        blank=True,
        default="",
    )

    # M2M через явну through-модель — щоб зберігати індивідуальний reason для кожної події
    events = models.ManyToManyField(
        Event,
        verbose_name="Рекомендовані події",
        through="RecommendedEvent",
        related_name="recommendation_logs",
    )

    # Через source ми відрізняємо реальні AI-рекомендації від fallback-результату
    class Source(models.TextChoices):
        AI = "ai", "Згенеровано ШІ"
        FALLBACK = "fallback", "Резервний підбір (топ продажів)"

    source = models.CharField(
        verbose_name="Джерело",
        max_length=16,
        choices=Source.choices,
        default=Source.AI,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Лог рекомендацій"
        verbose_name_plural = "Логи рекомендацій"
        # Найсвіжіший лог — згори; так get-перший повертає актуальний
        ordering = ("-created_at",)
        indexes = [
            # Часто шукатимемо "останній лог цього юзера"
            models.Index(fields=("user", "-created_at")),
        ]

    def __str__(self) -> str:
        return f"Рекомендації {self.user} від {self.created_at:%d.%m.%Y %H:%M}"


class RecommendedEvent(models.Model):
    """Through-таблиця для M2M RecommendationLog ↔ Event з reason для кожної пари."""

    log = models.ForeignKey(RecommendationLog, on_delete=models.CASCADE)
    event = models.ForeignKey(Event, on_delete=models.CASCADE)

    # Окремий "reason" від ШІ для конкретної події ("підійде, бо ти любиш стендап")
    reason = models.CharField(
        verbose_name="Чому рекомендуємо",
        max_length=500,
        blank=True,
        default="",
    )

    # position — щоб зберігати порядок, у якому ШІ повернув рекомендації
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = "Рекомендована подія"
        verbose_name_plural = "Рекомендовані події"
        ordering = ("position",)
        # Не дублюємо одну й ту ж подію в одному лозі
        constraints = [
            models.UniqueConstraint(fields=("log", "event"), name="unique_event_per_log"),
        ]
