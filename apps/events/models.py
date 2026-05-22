

from __future__ import annotations

from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    """Категорія подій. Сама по собі сторінок не має — використовується як фільтр."""

    name = models.CharField(
        verbose_name="Назва",
        max_length=64,
        unique=True,
    )
    # slug — для URL виду /?category=concert. unique для надійності при доборі по slug.
    slug = models.SlugField(
        verbose_name="Слаг (для URL)",
        max_length=80,
        unique=True,
    )

    class Meta:
        verbose_name = "Категорія"
        verbose_name_plural = "Категорії"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            import uuid
            base = slugify(self.name)
            if not base:
                base = "cat"
            self.slug = f"{base}-{uuid.uuid4().hex[:6]}"
        super().save(*args, **kwargs)


class Venue(models.Model):
    """Локація проведення. Один Venue може мати багато Event."""

    name = models.CharField(verbose_name="Назва", max_length=128)
    address = models.CharField(verbose_name="Адреса", max_length=255, blank=True, default="")
    # Місткість залу — пригодиться у звітах і коли робитимемо схему залу (Етап 4)
    capacity = models.PositiveIntegerField(verbose_name="Місткість", default=0)

    class Meta:
        verbose_name = "Локація"
        verbose_name_plural = "Локації"
        ordering = ("name",)

    def __str__(self) -> str:
        return self.name


class Event(models.Model):
    """Подія в афіші. Має статус — щоб приховати незавершені/скасовані без видалення з БД."""

    # TextChoices зручний: і вибір в адмінці, і константи в коді (Event.Status.PUBLISHED).
    class Status(models.TextChoices):
        DRAFT = "draft", "Чернетка"
        PUBLISHED = "published", "Опубліковано"
        CANCELLED = "cancelled", "Скасовано"
        FINISHED = "finished", "Завершено"

    title = models.CharField(verbose_name="Назва", max_length=200)
    slug = models.SlugField(
        verbose_name="Слаг",
        max_length=220,
        unique=True,
        help_text="Згенерується автоматично, якщо залишити порожнім",
    )
    description = models.TextField(verbose_name="Опис", blank=True, default="")

    # on_delete=PROTECT — щоб не зламати афішу випадковим видаленням категорії з даними
    category = models.ForeignKey(
        Category,
        verbose_name="Категорія",
        on_delete=models.PROTECT,
        related_name="events",
    )
    venue = models.ForeignKey(
        Venue,
        verbose_name="Локація",
        on_delete=models.PROTECT,
        related_name="events",
    )

    # ImageField — інша назва для FileField з валідацією, що це зображення (Pillow перевіряє).
    # upload_to — куди фізично класти файл (під MEDIA_ROOT/posters/).
    poster = models.ImageField(
        verbose_name="Постер",
        upload_to="posters/",
        blank=True,
        null=True,
    )

    # start_datetime з TimeZone-aware (USE_TZ=True у settings) — у БД зберігаємо UTC
    start_datetime = models.DateTimeField(verbose_name="Початок")

    # base_price — мінімальна ціна для відображення в картці афіші ("від 200 грн").
    # Реальні ціни підуть з моделі Seat (Етап 4).
    base_price = models.DecimalField(
        verbose_name="Базова ціна",
        max_digits=10,
        decimal_places=2,
        default=0,
    )

    status = models.CharField(
        verbose_name="Статус",
        max_length=16,
        choices=Status.choices,
        default=Status.DRAFT,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Подія"
        verbose_name_plural = "Події"
        # Найближчі за датою — згори. Сортування на рівні Meta уніфікує всі запити.
        ordering = ("start_datetime",)
        # Часто шукатимемо за статусом + датою — індекс пришвидшить фільтр у списку афіші
        indexes = [
            models.Index(fields=("status", "start_datetime")),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.start_datetime:%d.%m.%Y})"

    def save(self, *args, **kwargs) -> None:
        if not self.slug:
            # Включаємо ID можна було б, але slug мусить бути до першого save.
            # Тому беремо назву + дату — це дає унікальний рядок навіть для однойменних подій.
            base = slugify(self.title, allow_unicode=False)
            self.slug = f"{base}-{self.start_datetime:%Y%m%d}" if self.start_datetime else base
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        # Зручно для шаблонів {{ event.get_absolute_url }} і для admin "Переглянути на сайті".
        return reverse("events:detail", kwargs={"slug": self.slug})
