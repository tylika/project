"""
Сервісний шар для генерації рекомендацій через OpenAI.

Структура:
- _collect_user_history — що користувач купував раніше (категорії, ціна, дата)
- _get_candidate_events — пул кандидатів для ШІ (майбутні події)
- build_prompt          — формує промт із вимогою JSON-відповіді
- call_openai           — синхронний виклик API з обробкою помилок

Сервіси НЕ знають про Celery — це звичайні функції, які можна викликати з будь-якого місця:
з view, з task'и, з тестів. Тестувати простіше, ніж монолітну Celery-таску.
"""

from __future__ import annotations

import json
import logging
from typing import Any, TypedDict

from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

from apps.events.models import Event
from apps.orders.models import Order, Ticket

# Логер модульного рівня — назва __name__ дасть "apps.recommendations.services" у логах
logger = logging.getLogger(__name__)

User = get_user_model()

# Константи винесено нагору — щоб легко крутити "скільки історії братимемо".
HISTORY_LIMIT = 10
CANDIDATES_LIMIT = 20
RECOMMENDATIONS_LIMIT = 5
OPENAI_MODEL = "gpt-4o-mini"  # дешева й швидка модель — оптимально для рекомендацій


# TypedDict-и описують структуру даних — типи замість "просто dict",
# щоб PyCharm/mypy показували помилку при невірному ключі.
class HistoryItem(TypedDict):
    title: str
    category: str
    price: float
    purchased_at: str


class CandidateItem(TypedDict):
    id: int
    title: str
    category: str
    price: float
    start_datetime: str


def _collect_user_history(user) -> list[HistoryItem]:
    """Останні 10 ОПЛАЧЕНИХ квитків користувача — категорія, ціна, дата покупки.

    Беремо саме Ticket (а не Order), бо так бачимо кожну подію окремо
    (одне замовлення може мати кілька подій у майбутньому).
    """
    tickets = (
        Ticket.objects.filter(
            order__user=user,
            order__status=Order.Status.PAID,
        )
        .select_related("seat__event__category")
        .order_by("-created_at")[:HISTORY_LIMIT]
    )

    history: list[HistoryItem] = []
    for ticket in tickets:
        event = ticket.seat.event
        history.append({
            "title": event.title,
            "category": event.category.name,
            # float — бо JSON не вміє Decimal, а у промт йде саме JSON
            "price": float(ticket.seat.price),
            "purchased_at": ticket.created_at.strftime("%Y-%m-%d"),
        })
    return history


def _get_candidate_events() -> list[CandidateItem]:
    """20 найближчих опублікованих подій — пул, з якого ШІ обирає рекомендації."""
    events = (
        Event.objects.filter(
            status=Event.Status.PUBLISHED,
            start_datetime__gte=timezone.now(),
        )
        .select_related("category")
        .order_by("start_datetime")[:CANDIDATES_LIMIT]
    )

    return [
        {
            "id": event.pk,
            "title": event.title,
            "category": event.category.name,
            "price": float(event.base_price),
            "start_datetime": event.start_datetime.strftime("%Y-%m-%d %H:%M"),
        }
        for event in events
    ]


def build_prompt(history: list[HistoryItem], candidates: list[CandidateItem]) -> str:
    """Формує промт для OpenAI з суворою вимогою JSON-відповіді.

    Ключове рішення: response_format={"type": "json_object"} (передаємо у call_openai)
    змушує модель повернути валідний JSON. Але в промті теж явно описуємо схему —
    бо без цього модель може повернути JSON з довільними ключами.
    """
    history_json = json.dumps(history, ensure_ascii=False, indent=2)
    candidates_json = json.dumps(candidates, ensure_ascii=False, indent=2)

    # Промт українською — і запит, і відповідь будуть нею. Це нормально для gpt-4o-mini.
    return (
        "Ти асистент сервісу продажу квитків TicketHub. На основі історії покупок "
        "користувача обери до 5 подій з переліку кандидатів і поясни вибір.\n\n"
        f"Історія покупок (останні {HISTORY_LIMIT}):\n{history_json}\n\n"
        f"Кандидати (доступні майбутні події):\n{candidates_json}\n\n"
        "Поверни ВИКЛЮЧНО валідний JSON у такій схемі:\n"
        '{\n'
        '  "reasoning": "коротко: загальна логіка вибору (1-2 речення)",\n'
        '  "recommendations": [\n'
        '    {"event_id": <int з кандидатів>, "reason": "чому саме ця подія (1 речення)"}\n'
        '  ]\n'
        '}\n'
        "Жодного тексту поза JSON. Лише ID, що ПРИСУТНІ у списку кандидатів."
    )


def call_openai(prompt: str) -> dict[str, Any]:
    """Синхронний виклик OpenAI з JSON-mode.

    Повертає розпарсений dict або кидає виняток — обробку логіруємо нагорі (у tasks.py).
    """
    # Ліниво імпортуємо openai — щоб модуль не ламався на старті, якщо пакет не встановлено
    # (хоч він і в requirements.txt, в окремих оточеннях для тестів його може не бути).
    from openai import OpenAI

    if not settings.OPENAI_API_KEY:
        # Явна помилка краща за виклик з порожнім ключем — отримаємо 401 від API
        raise RuntimeError("OPENAI_API_KEY не налаштовано")

    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    # response_format={"type": "json_object"} — гарантує, що відповідь буде валідним JSON.
    # temperature=0.5 — невелика "креативність" без втрати стабільності.
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": "Ти повертаєш ЛИШЕ валідний JSON без markdown."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.5,
    )

    content = response.choices[0].message.content or "{}"
    # json.loads кине ValueError, якщо щось пішло не так — викликач це обробить
    return json.loads(content)
