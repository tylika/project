"""
Реєстрація User в адмінці.

Стандартний UserAdmin розрахований на дефолтну модель з username — ми переписуємо fieldsets,
щоб адмінка коректно відображала наші поля (email/phone/date_of_birth).
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    # Список у таблиці — щоб одразу бачити, кого додано і чи активний
    list_display = ("email", "first_name", "last_name", "is_staff", "is_active", "date_joined")
    list_filter = ("is_staff", "is_active", "is_superuser")
    search_fields = ("email", "first_name", "last_name", "phone")
    ordering = ("-date_joined",)

    # fieldsets — компонування форми редагування користувача в адмінці.
    # Замість username використовуємо email; додаємо нашу секцію 'Контакти'.
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Особисті дані", {"fields": ("first_name", "last_name", "date_of_birth")}),
        ("Контакти", {"fields": ("phone",)}),
        ("Права", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Системні дати", {"fields": ("last_login", "date_joined")}),
    )

    # add_fieldsets — окрема форма для створення (без password hash, з полями password1/password2)
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "password1", "password2", "first_name", "last_name"),
        }),
    )
