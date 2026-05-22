"""
Реєстрація events-моделей в адмінці.
Кожна модель отримує власний ModelAdmin з list_display/list_filter/search_fields —
це робить життя контент-менеджера набагато простішим.
"""
from django.contrib import admin
from .models import Category, Event, Venue


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name",)
    # При вводі назви Django сам згенерує slug — менше ручної роботи
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ("name", "address", "capacity")
    search_fields = ("name", "address")


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    # Список подій: одразу видно дату, статус і базову ціну
    list_display = ("title", "category", "venue", "start_datetime", "status", "base_price")
    # Фільтри по правій панелі — швидкий перехід "Усі published" / "Усі за категорією"
    list_filter = ("status", "category", "venue")
    # Пошук по тексту — за назвою та описом
    search_fields = ("title", "description")
    # Дата у вигляді бічного дерева "сьогодні / цей місяць / цей рік"
    date_hierarchy = "start_datetime"
    prepopulated_fields = {"slug": ("title",)}
    # У формі редагування поля created_at/updated_at — лише для читання
    readonly_fields = ("created_at", "updated_at")
