"""
Views для tickets:
- SeatSelectionView — інтерактивна схема залу + додавання/вилучення з кошика
- TicketDetailView — особистий перегляд квитка з QR
- VerifyTicketView — публічна сторінка для перевірки квитка (за QR-кодом)
"""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import DetailView, TemplateView

from apps.events.models import Event
from apps.orders.cart import Cart
from apps.orders.models import Ticket

from .models import Seat


class SeatSelectionView(TemplateView):
    """Сторінка вибору місць для конкретної події.

    GET — показує сітку місць.
    POST — обробляє add/remove (action визначається через name="action").
    """

    template_name = "tickets/seat_selection.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Подію беремо з URL за slug
        event = get_object_or_404(
            Event.objects.select_related("venue"),
            slug=self.kwargs["event_slug"],
            status=Event.Status.PUBLISHED,
        )
        # Усі місця події одним SQL'ем. Сортування з Meta.ordering = (row, number).
        seats = list(event.seats.all())

        # Групуємо по рядах для рендеру у CSS Grid:
        # {'A': [seat1, seat2, ...], 'B': [...]}
        rows: dict[str, list[Seat]] = {}
        for seat in seats:
            rows.setdefault(seat.row, []).append(seat)

        cart = Cart(self.request)

        context.update({
            "event": event,
            "rows": rows,
            "cart": cart,
            # Передаємо set id-шок з кошика для O(1) перевірки у шаблоні
            "cart_seat_ids": set(cart.seat_ids),
        })
        return context

    def post(self, request, *args, **kwargs):
        """Додавання/вилучення місця з кошика.

        Тут НЕ виставляємо is_reserved — це лише сесійний кошик.
        Реальна резервація відбувається у CheckoutView при створенні Order (atomic).
        """
        cart = Cart(request)
        action = request.POST.get("action", "")
        seat_id_str = request.POST.get("seat_id", "")

        if not seat_id_str.isdigit():
            messages.error(request, "Невірний параметр місця.")
            return redirect(request.path)

        seat_id = int(seat_id_str)

        # Перевіряємо, чи місце існує, належить цій події і ще вільне
        seat = get_object_or_404(
            Seat.objects.select_related("event"),
            pk=seat_id,
            event__slug=kwargs["event_slug"],
        )

        if action == "add":
            if seat.is_reserved:
                # Місце вже забронював хтось інший між запитами — це нормальна гонка,
                # просто попереджаємо користувача.
                messages.warning(request, f"{seat.label}: місце вже зайняте.")
            else:
                # Перевірка, щоб у кошику не було місць з різних подій (Cart не вміє з мультиподією)
                if cart.event and cart.event.pk != seat.event.pk:
                    cart.clear()
                    messages.info(request, "Кошик очищено — змінено подію.")
                cart.add(seat_id)
        elif action == "remove":
            cart.remove(seat_id)

        # PRG-патерн: після POST редирект на GET — щоб refresh не повторював дію
        return redirect(request.path)


class TicketDetailView(LoginRequiredMixin, DetailView):
    """Сторінка квитка для покупця: показує QR і дані події."""

    model = Ticket
    template_name = "tickets/ticket_detail.html"
    context_object_name = "ticket"
    # Шукаємо по UUID, а не по pk — безпечніше від перебору
    slug_url_kwarg = "unique_code"
    slug_field = "unique_code"

    def get_queryset(self):
        # Захист: користувач бачить лише свої квитки. Альтернатива — 404, а не 403,
        # щоб не виказувати факт існування квитка чужому юзеру.
        return (
            Ticket.objects.filter(order__user=self.request.user)
            .select_related("order", "seat", "seat__event", "seat__event__venue")
        )


class VerifyTicketView(DetailView):
    """Публічна верифікація квитка по QR.

    Доступна без логіну (інспектор на вході сканує QR і має побачити "OK").
    Показуємо мінімум даних — лише факт валідності та подію (без PII покупця).
    """

    model = Ticket
    template_name = "tickets/verify.html"
    context_object_name = "ticket"
    slug_url_kwarg = "unique_code"
    slug_field = "unique_code"

    def get_queryset(self):
        return Ticket.objects.select_related(
            "order", "seat", "seat__event", "seat__event__venue"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Квиток валідний лише якщо замовлення оплачене
        from apps.orders.models import Order
        context["is_valid"] = self.object.order.status == Order.Status.PAID
        return context
