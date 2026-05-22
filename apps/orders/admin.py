from django.contrib import admin

from .models import Order, Ticket


class TicketInline(admin.TabularInline):
    """Inline-таблиця квитків усередині сторінки Order — зручно бачити склад замовлення одразу."""
    model = Ticket
    extra = 0
    readonly_fields = ("unique_code", "qr_code", "created_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("pk", "user", "total_price", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("user__email", "pk")
    date_hierarchy = "created_at"
    inlines = (TicketInline,)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("unique_code", "order", "seat", "created_at")
    search_fields = ("unique_code", "order__user__email")
    autocomplete_fields = ("order", "seat")
    readonly_fields = ("unique_code", "qr_code", "created_at")
