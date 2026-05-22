from django.contrib import admin

from .models import Seat


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ("event", "row", "number", "price", "is_reserved")
    list_filter = ("is_reserved", "event__category")
    search_fields = ("event__title", "row")
    # Великі схеми залів — потрібен autocomplete по event
    autocomplete_fields = ("event",)
    # Дозволяємо швидко зняти бронь з декількох місць
    actions = ("mark_as_free",)

    @admin.action(description="Зняти бронь (зробити вільними)")
    def mark_as_free(self, request, queryset):
        # update() — один SQL, не дьоргає save() для кожного об'єкта
        updated = queryset.update(is_reserved=False)
        self.message_user(request, f"Звільнено {updated} місць")
