"""
Спільні pytest fixtures.

Фікстура — підготовлений стан, який pytest сам інжектить у тест за іменем параметра.
Так не дублюємо створення User/Event/Seat у кожному тесті.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.events.models import Category, Event, Venue
from apps.tickets.models import Seat


@pytest.fixture
def user(db):
    """Тестовий користувач. db — фікстура pytest-django, що дає доступ до БД."""
    return get_user_model().objects.create_user(
        email="test@example.com",
        password="StrongPass123!",
    )


@pytest.fixture
def category(db):
    return Category.objects.create(name="Тестова категорія", slug="test-cat")


@pytest.fixture
def venue(db):
    return Venue.objects.create(name="Тестовий зал", capacity=100)


@pytest.fixture
def event(db, category, venue):
    """Опублікована подія у майбутньому."""
    return Event.objects.create(
        title="Тестова подія",
        slug="test-event",
        category=category,
        venue=venue,
        start_datetime=timezone.now() + timedelta(days=7),
        base_price=Decimal("500"),
        status=Event.Status.PUBLISHED,
    )


@pytest.fixture
def seat(db, event):
    return Seat.objects.create(event=event, row="A", number=1, price=Decimal("500"))
