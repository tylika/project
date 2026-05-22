"""URL-конфіг orders."""

from django.urls import path

from .views import CartView, CheckoutView, OrderDetailView, OrderListView, PaymentView

app_name = "orders"

urlpatterns = [
    path("cart/", CartView.as_view(), name="cart"),
    path("checkout/", CheckoutView.as_view(), name="checkout"),
    path("<int:order_id>/pay/", PaymentView.as_view(), name="payment"),
    path("<int:order_id>/", OrderDetailView.as_view(), name="detail"),
    path("", OrderListView.as_view(), name="list"),
]
