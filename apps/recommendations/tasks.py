"""
Celery-таска генерації рекомендацій.

Жодної бізнес-логіки тут — лише оркестрація: викликати сервіси, обробити помилки,
зберегти результат у БД. Завдяки цьому ту ж логіку можна тестувати без Celery
(виклик функцій із services.py напряму).
"""

from __future__ import annotations

import logging
from typing import Any

from celery import shared_task
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from apps.events.models import Event
from apps.orders.models import Order

from .models import RecommendationLog, RecommendedEvent
from .services import (
    RECOMMENDATIONS_LIMIT,
    _collect_user_history,
    _get_candidate_events,
    build_prompt,
    call_openai,
)

logger = logging.getLogger(__name__)
User = get_user_model()


def _build_fallback_event_ids() -> list[tuple[int, str]]:
    """Резервний підбір: топ-5 майбутніх подій за кількістю проданих квитків.

    Повертає список (event_id, reason) — формат, сумісний з AI-результатом,
    щоб _save_log() було однаковим для обох гілок.

    Як працює annotate(Count(..., filter=Q(...))):
        для кожної події рахуємо квитки, прив'язані до її місць (seats__tickets),
        але лише з оплачених замовлень. Без filter Pending-замовлення накручували б топ.
    """
    return [
        (event.pk, "Один із топових за продажами")
        for event in (
            Event.objects
            .filter(
                status=Event.Status.PUBLISHED,
                start_datetime__gte=timezone.now(),
            )
            .annotate(
                sold_count=Count(
                    "seats__tickets",
                    filter=Q(seats__tickets__order__status=Order.Status.PAID),
                )
            )
            .order_by("-sold_count", "start_datetime")[:RECOMMENDATIONS_LIMIT]
        )
    ]


@transaction.atomic
def _save_log(user, source: str, reasoning: str, items: list[tuple[int, str]]) -> RecommendationLog:
    """Створює RecommendationLog + через-записи. Атомарно — щоб не лишити "напівсейв".

    items — список (event_id, reason) у порядку, у якому хочемо відображати.
    """
    log = RecommendationLog.objects.create(
        user=user,
        reasoning=reasoning,
        source=source,
    )

    # Знаходимо ВСІ події одним запитом — захист від N+1.
    # Якщо ШІ повернув ID, якого вже немає в БД (видалено) — просто пропустимо.
    event_ids = [event_id for event_id, _ in items]
    existing_events = {e.pk: e for e in Event.objects.filter(pk__in=event_ids)}

    bridge_rows = []
    for position, (event_id, reason) in enumerate(items):
        if event_id not in existing_events:
            # Не падаємо — просто логуємо, бо це може траплятись при гонці видалення
            logger.warning("AI порекомендував видалений event_id=%s; пропускаємо", event_id)
            continue
        bridge_rows.append(RecommendedEvent(
            log=log,
            event=existing_events[event_id],
            reason=reason,
            position=position,
        ))

    RecommendedEvent.objects.bulk_create(bridge_rows)
    return log


@shared_task
def generate_recommendations(user_id: int) -> int | None:
    """Точка входу для Celery: за user_id будує рекомендації і пише лог.

    Повертає pk створеного логу — корисно у тестах і для відлагодження.
    """
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        # Юзера могли видалити між викликом .delay() і запуском воркера
        logger.warning("generate_recommendations: користувача %s не знайдено", user_id)
        return None

    history = _collect_user_history(user)
    candidates = _get_candidate_events()

    # --- Гілка fallback: немає історії АБО немає кандидатів ---
    if not history or not candidates:
        logger.info("Fallback для user=%s (історія=%s, кандидатів=%s)",
                    user_id, len(history), len(candidates))
        items = _build_fallback_event_ids()
        log = _save_log(
            user=user,
            source=RecommendationLog.Source.FALLBACK,
            reasoning="Рекомендуємо топ продажів — поки що недостатньо даних про твої переваги.",
            items=items,
        )
        return log.pk

    # --- Гілка AI ---
    prompt = build_prompt(history, candidates)
    try:
        ai_result = call_openai(prompt)
    except Exception as exc:
        # ЛОВИМО ВСЕ — мережеві помилки, JSON-розпарс, авторизацію, rate-limit.
        # Не падаємо: переходимо у fallback, щоб user усе ж побачив рекомендації.
        logger.exception("OpenAI помилка для user=%s: %s", user_id, exc)
        items = _build_fallback_event_ids()
        log = _save_log(
            user=user,
            source=RecommendationLog.Source.FALLBACK,
            reasoning="Не вдалося отримати ШІ-рекомендації, показуємо топ продажів.",
            items=items,
        )
        return log.pk

    # Розбираємо AI-результат акуратно: ключі можуть бути відсутні
    reasoning = str(ai_result.get("reasoning", ""))[:5000]
    raw_recs: list[dict[str, Any]] = ai_result.get("recommendations", []) or []

    # Очищаємо: лишаємо тільки валідні пари (event_id, reason) з валідних кандидатів
    valid_candidate_ids = {c["id"] for c in candidates}
    items: list[tuple[int, str]] = []
    for rec in raw_recs[:RECOMMENDATIONS_LIMIT]:
        event_id = rec.get("event_id")
        reason = str(rec.get("reason", ""))[:500]
        if isinstance(event_id, int) and event_id in valid_candidate_ids:
            items.append((event_id, reason))

    # Якщо ШІ повернув порожній/невалідний список — fallback
    if not items:
        logger.warning("AI не повернув жодної валідної рекомендації для user=%s", user_id)
        items = _build_fallback_event_ids()
        log = _save_log(
            user=user,
            source=RecommendationLog.Source.FALLBACK,
            reasoning="ШІ не зміг підібрати релевантні події — показуємо топ продажів.",
            items=items,
        )
        return log.pk

    log = _save_log(
        user=user,
        source=RecommendationLog.Source.AI,
        reasoning=reasoning,
        items=items,
    )
    return log.pk
