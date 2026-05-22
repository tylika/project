"""
Views для замовлень:
- CartView — перегляд кошика з можливістю видаляти місця
- CheckoutView — створює Order + Ticket'и у transaction.atomic, бронює місця
- PaymentView — імітація оплати (форма "Оплатити" → status=paid + QR)
- OrderDetailView — деталі замовлення з усіма квитками
- OrderListView — історія замовлень у профілі
"""

from __future__ import annotations

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import DetailView, ListView, View

from apps.tickets.models import Seat

from .cart import Cart
from .models import Order, Ticket
from .qr import build_verify_url, generate_qr_for_ticket


class CartView(LoginRequiredMixin, View):
    """Перегляд кошика. GET — рендер; POST з action=remove — прибрати місце; clear — очистити."""

    template_name = "orders/cart.html"

    def get(self, request, *args, **kwargs):
        cart = Cart(request)
        return render(request, self.template_name, {"cart": cart})

    def post(self, request, *args, **kwargs):
        cart = Cart(request)
        action = request.POST.get("action")

        if action == "remove":
            seat_id = request.POST.get("seat_id", "")
            if seat_id.isdigit():
                cart.remove(int(seat_id))
        elif action == "clear":
            cart.clear()

        return redirect("orders:cart")


class CheckoutView(LoginRequiredMixin, View):
    """Створює Order і Ticket-и для всіх місць у кошику. Все у transaction.atomic.

    Якщо хоч одне місце встигли забронювати інші — відкатуємо ВСЕ і просимо переобрати.
    Це класична задача "узгодженості при гонках" — транзакція + select_for_update.
    """

    def post(self, request, *args, **kwargs):
        cart = Cart(request)
        seats = cart.get_seats()

        if not seats:
            messages.error(request, "Кошик порожній.")
            return redirect("orders:cart")

        try:
            # atomic — або вся бронь, або нічого. Без цього при помилці посеред циклу
            # частина місць залишилася б у статусі is_reserved=True без Order'а.
            with transaction.atomic():
                # select_for_update блокує рядки в БД до кінця транзакції — гарантія,
                # що паралельний запит не "проскочить" і не забронює ті ж місця.
                # У SQLite не працює; у Postgres — то що нам треба.
                locked_seats = list(
                    Seat.objects.select_for_update().filter(pk__in=[s.pk for s in seats])
                )

                # Перевіряємо, що жодне з місць не встигли зарезервувати
                for seat in locked_seats:
                    if seat.is_reserved:
                        # Виняток відкотить транзакцію автоматично
                        raise ValueError(f"{seat.label} вже зайняте")

                # Створюємо замовлення. Decimal('0') — стартове значення, щоб уникнути
                # неявного приведення int→Decimal у sum().
                total = sum((s.price for s in locked_seats), Decimal("0"))
                order = Order.objects.create(
                    user=request.user,
                    total_price=total,
                    status=Order.Status.PENDING,
                )

                # Створюємо квитки + помічаємо місця як заброньовані
                tickets = [Ticket(order=order, seat=seat) for seat in locked_seats]
                Ticket.objects.bulk_create(tickets)
                Seat.objects.filter(pk__in=[s.pk for s in locked_seats]).update(is_reserved=True)

        except ValueError as exc:
            messages.error(request, f"Не вдалося оформити: {exc}. Виберіть інші місця.")
            cart.clear()
            return redirect("orders:cart")

        # Кошик не очищаємо до оплати — раптом юзер передумає і скасує
        return redirect("orders:payment", order_id=order.pk)


class PaymentView(LoginRequiredMixin, View):
    """Імітація оплати. GET — показує форму "Оплатити", POST — змінює status і генерує QR-коди."""

    template_name = "orders/payment.html"

    def get_order(self, request, order_id):
        # Тільки своє замовлення у статусі PENDING
        return get_object_or_404(
            Order.objects.select_related("user").prefetch_related("tickets__seat__event"),
            pk=order_id,
            user=request.user,
        )

    def get(self, request, order_id, *args, **kwargs):
        order = self.get_order(request, order_id)
        return render(request, self.template_name, {"order": order})

    def post(self, request, order_id, *args, **kwargs):
        order = self.get_order(request, order_id)

        if order.status != Order.Status.PENDING:
            messages.info(request, "Замовлення вже оброблене.")
            return redirect("orders:detail", order_id=order.pk)

        # У реальному платіжному інтегруванні тут був би редирект на провайдера +
        # webhook повертав би статус. Тут — миттєвий "успіх".
        with transaction.atomic():
            order.status = Order.Status.PAID
            order.save(update_fields=("status", "updated_at"))

            # Генерація QR — у тому ж request'і, бо для джуна простіше за Celery.
            # Якщо ж потрібно прискорити відповідь — винести у generate_qr_for_ticket.delay().
            for ticket in order.tickets.select_related("seat", "seat__event").all():
                verify_url = build_verify_url(request, ticket.unique_code)
                generate_qr_for_ticket(ticket, verify_url)

        # Кошик тепер можна очистити — місця стали "продані"
        Cart(request).clear()

        messages.success(request, "Оплата успішна! Квитки у твоєму профілі.")
        return redirect("orders:detail", order_id=order.pk)


class OrderDetailView(LoginRequiredMixin, DetailView):
    """Деталі замовлення з усіма квитками + посиланнями на TicketDetailView."""

    model = Order
    template_name = "orders/order_detail.html"
    context_object_name = "order"
    pk_url_kwarg = "order_id"

    def get_queryset(self):
        # Тільки свої замовлення
        return (
            Order.objects.filter(user=self.request.user)
            .prefetch_related("tickets__seat__event__venue")
        )


class OrderListView(LoginRequiredMixin, ListView):
    """Список замовлень користувача — використовується у профілі."""

    model = Order
    template_name = "orders/order_list.html"
    context_object_name = "orders"
    paginate_by = 20

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .prefetch_related("tickets")
        )
