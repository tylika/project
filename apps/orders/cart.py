"""
Кошик через Django sessions.

Чому session, а не окрема модель?
- Для джуна простіше: не треба думати про FK на користувача, очищення після покупки, тощо.
- Кошик — швидкоплинний об'єкт, "вмирає" з сесією. Якщо знадобиться "збереження кошика
  на місяць" — тоді винесемо в БД.

Зберігаємо лише seat_id у списку — самі об'єкти Seat підвантажуємо при ітерації.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Iterator

from django.http import HttpRequest

from apps.events.models import Event
from apps.tickets.models import Seat


class Cart:
    """Обгортка над request.session з API add/remove/clear/__iter__."""

    # Ключ у session_dict. Винесений у константу — щоб не друкарити в трьох місцях.
    SESSION_KEY = "cart_seat_ids"

    def __init__(self, request: HttpRequest) -> None:
        self.session = request.session
        # При першому зверненні створюємо порожній список
        cart = self.session.get(self.SESSION_KEY)
        if cart is None:
            cart = []
            self.session[self.SESSION_KEY] = cart
        self.seat_ids: list[int] = cart

    # --- Мутації ---

    def add(self, seat_id: int) -> None:
        """Додає місце у кошик. Якщо вже там — нічого не робить (ідемпотентно)."""
        if seat_id not in self.seat_ids:
            self.seat_ids.append(seat_id)
            self._save()

    def remove(self, seat_id: int) -> None:
        """Прибирає місце з кошика. Не падає, якщо місця немає (зручно у формах)."""
        if seat_id in self.seat_ids:
            self.seat_ids.remove(seat_id)
            self._save()

    def clear(self) -> None:
        """Очищає кошик повністю — після успішної оплати."""
        self.seat_ids = []
        self.session[self.SESSION_KEY] = []
        self._save()

    def _save(self) -> None:
        # Django сесії не "бачать", що ми мутували вкладений список — треба явно
        # позначити сесію як змінену, інакше зміни не запишуться у бекенд.
        self.session[self.SESSION_KEY] = self.seat_ids
        self.session.modified = True

    # --- Читання ---

    def get_seats(self) -> list[Seat]:
        """Підвантажує об'єкти Seat одним SQL-запитом (захист від N+1)."""
        if not self.seat_ids:
            return []
        # select_related('event') — щоб у шаблоні мати event.title без додаткових запитів
        seats = list(
            Seat.objects.filter(id__in=self.seat_ids).select_related("event", "event__venue")
        )
        # Зберігаємо порядок додавання (БД повертає у довільному порядку)
        seat_by_id = {seat.id: seat for seat in seats}
        return [seat_by_id[sid] for sid in self.seat_ids if sid in seat_by_id]

    def __iter__(self) -> Iterator[Seat]:
        """Дозволяє писати {% for seat in cart %} у шаблоні."""
        yield from self.get_seats()

    def __len__(self) -> int:
        """{{ cart|length }} → кількість місць."""
        return len(self.seat_ids)

    def __contains__(self, seat_id: int) -> bool:
        """if seat_id in cart — швидка перевірка для UI ("обрати" / "вилучити")."""
        return seat_id in self.seat_ids

    @property
    def total(self) -> Decimal:
        """Сума замовлення. Все у Decimal — без втрат на float."""
        return sum((seat.price for seat in self.get_seats()), Decimal("0"))

    @property
    def event(self) -> Event | None:
        """Подія, на яку складено кошик (всі місця мають бути з ОДНІЄЇ події)."""
        seats = self.get_seats()
        return seats[0].event if seats else None
