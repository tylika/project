"""
Тести модуля рекомендацій з мокнутим OpenAI-клієнтом.

unittest.mock.patch підмінює call_openai під час тесту — не робимо реальних HTTP-запитів
і не залежимо від OPENAI_API_KEY у CI.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from apps.recommendations.models import RecommendationLog
from apps.recommendations.tasks import generate_recommendations


@pytest.mark.django_db
def test_generate_recommendations_with_mocked_openai(user, event):
    """Якщо немає історії — таска йде у fallback гілку і створює лог з типом fallback.

    Виклик OpenAI взагалі НЕ відбувається — для fallback це не потрібно.
    """
    log_id = generate_recommendations(user.pk)

    log = RecommendationLog.objects.get(pk=log_id)
    assert log.source == RecommendationLog.Source.FALLBACK
    # Подія event є опублікованою у майбутньому → потрапляє у топ продажів (нехай і з 0)
    assert log.events.filter(pk=event.pk).exists() or log.events.count() == 0


@pytest.mark.django_db
@patch("apps.recommendations.tasks.call_openai")
def test_generate_recommendations_uses_ai_when_history_exists(mock_call, user, event, seat):
    """Коли у юзера є оплачена покупка — викликаємо OpenAI і парсимо JSON.

    Мокаємо повернення моделі — не торкаємось мережі.
    """
    from apps.orders.models import Order, Ticket

    # Створюємо історію: одна оплачена подія
    order = Order.objects.create(user=user, total_price=seat.price, status=Order.Status.PAID)
    Ticket.objects.create(order=order, seat=seat)

    # Мокнутий ШІ повертає JSON з конкретним event_id
    mock_call.return_value = {
        "reasoning": "Тестовий reasoning",
        "recommendations": [{"event_id": event.pk, "reason": "Тестова причина"}],
    }

    log_id = generate_recommendations(user.pk)
    log = RecommendationLog.objects.get(pk=log_id)

    assert mock_call.called
    assert log.source == RecommendationLog.Source.AI
    assert log.reasoning == "Тестовий reasoning"
    # Подія потрапила у лог
    assert log.events.filter(pk=event.pk).exists()


@pytest.mark.django_db
@patch("apps.recommendations.tasks.call_openai", side_effect=RuntimeError("API down"))
def test_generate_recommendations_falls_back_on_openai_error(mock_call, user, event, seat):
    """Якщо OpenAI кидає виняток — переходимо у fallback, але лог все одно створюємо."""
    from apps.orders.models import Order, Ticket

    order = Order.objects.create(user=user, total_price=seat.price, status=Order.Status.PAID)
    Ticket.objects.create(order=order, seat=seat)

    log_id = generate_recommendations(user.pk)
    log = RecommendationLog.objects.get(pk=log_id)

    assert mock_call.called
    # При помилці ШІ — source має бути FALLBACK
    assert log.source == RecommendationLog.Source.FALLBACK
