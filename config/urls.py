"""
Кореневий urls.py — точка маршрутизації всього сайту.
Підключатимемо тут urls кожного app у міру їх реалізації на наступних етапах.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    # Підключаємо apps по мірі їх готовності.
    # namespace задаємо через app_name='accounts' усередині самого urls.py додатку.
    path("accounts/", include("apps.accounts.urls")),
    # events підключаємо до кореня — афіша = головна сторінка
    path("", include("apps.events.urls")),
    path("tickets/", include("apps.tickets.urls")),
    path("orders/", include("apps.orders.urls")),
]

# У DEBUG-режимі Django сам віддає media/static — на проді цим займається Nginx.
# Тому захищаємо цей блок умовою: на проді ці маршрути просто не реєструються.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
