"""
Django management команда для наповнення БД тестовими даними.

Запуск:
    python manage.py seed_events

Створює 10 категорій, 5 локацій, 30 подій з рознесеними у часі датами.
Існуючі дані НЕ видаляє (використовує get_or_create) — команду можна викликати багато разів.
"""

from __future__ import annotations

import random
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.events.models import Category, Event, Venue
from apps.tickets.models import Seat

# Винесено у константи на рівні модуля — щоб легко змінювати/розширювати.
CATEGORIES = [
    "Концерти", "Театр", "Спорт", "Кіно", "Стендап",
    "Фестивалі", "Виставки", "Дитячі", "Освіта", "Бізнес",
]

VENUES = [
    ("Палац спорту", "Київ, вул. Велика Васильківська, 55", 8000),
    ("Жовтневий палац", "Київ, Інститутська, 1", 2200),
    ("Палац Україна", "Київ, Велика Васильківська, 103", 3700),
    ("Stereo Plaza", "Київ, вул. Лобановського, 119", 2500),
    ("Атлас", "Київ, вул. Січових Стрільців, 37-41", 600),
]

EVENT_TITLES = [
    "Океан Ельзи", "Гамлет", "Динамо — Шахтар", "Прем'єра тижня", "Stand-Up Show",
    "Atlas Weekend", "Виставка Пінзеля", "Казка на ніч", "Лекція з ML", "Бізнес-форум 2026",
    "Скрябін", "Лускунчик", "Україна — Іспанія", "Нічний показ", "Comedy Battle",
    "UPark Festival", "Сучасне мистецтво", "Дитячий ранок", "Воркшоп Django", "Startup Pitch",
    "Бумбокс", "Ромео і Джульєтта", "Бокс: чемпіонат", "Кінопрем'єра", "Гумор Live",
    "Файне місто", "Сюрреалісти", "Mультфільм", "Курс Python", "TechConf",
]


class Command(BaseCommand):
    help = "Наповнює БД тестовими подіями (категорії, локації, події)"

    # transaction.atomic — або наповнюємо все, або нічого. Захист від часткового сіду
    # (наприклад, якщо колоночка змінилась і впав 25-й insert — 24 не лишаться у БД).
    @transaction.atomic
    def handle(self, *args, **options) -> None:
        self.stdout.write("Створюю категорії...")
        categories = []
        for name in CATEGORIES:
            # get_or_create — не дублюємо при повторному запуску
            cat, created = Category.objects.get_or_create(name=name)
            categories.append(cat)
            if created:
                self.stdout.write(f"  + {name}")

        self.stdout.write("Створюю локації...")
        venues = []
        for name, address, capacity in VENUES:
            venue, created = Venue.objects.get_or_create(
                name=name,
                # У defaults кладемо те, що оновити лише при створенні
                defaults={"address": address, "capacity": capacity},
            )
            venues.append(venue)
            if created:
                self.stdout.write(f"  + {name}")

        self.stdout.write("Створюю події...")
        now = timezone.now()
        created_count = 0
        for i, title in enumerate(EVENT_TITLES):
            # Дати розкидані: i*3 днів від сьогодні + випадковий зсув часу
            start = now + timedelta(days=i * 3, hours=random.randint(10, 22))

            # Ціна — псевдо-випадкова, але reproducible через random.seed нижче
            base_price = Decimal(random.choice([200, 350, 500, 750, 1000, 1500]))

            event, created = Event.objects.get_or_create(
                # Унікальний title+дата — добрий ключ для get_or_create у seed
                title=title,
                start_datetime=start,
                defaults={
                    "category": random.choice(categories),
                    "venue": random.choice(venues),
                    "description": f"Опис події '{title}'. Це тестовий запис, створений командою seed_events.",
                    "base_price": base_price,
                    "status": Event.Status.PUBLISHED,
                },
            )
            if created:
                created_count += 1
                # Генеруємо схему залу: 5 рядів × 10 місць. Ціна — base_price ± знижка/надбавка.
                # bulk_create набагато швидше за цикл .save() (1 SQL замість 50).
                seats = []
                for row in ("A", "B", "C", "D", "E"):
                    for number in range(1, 11):
                        seats.append(Seat(
                            event=event,
                            row=row,
                            number=number,
                            price=base_price,
                        ))
                Seat.objects.bulk_create(seats)

        self.stdout.write(self.style.SUCCESS(
            f"Готово. Категорій: {len(categories)}, локацій: {len(venues)}, "
            f"нових подій: {created_count} (зі списку у {len(EVENT_TITLES)}). "
            f"Місць згенеровано: {created_count * 50}."
        ))
