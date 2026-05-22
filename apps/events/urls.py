"""URL-конфіг додатку events."""

from django.urls import path

from .views import EventDetailView, EventListView

# namespace='events' — використовуватимемо у шаблонах: {% url 'events:detail' event.slug %}
app_name = "events"

urlpatterns = [
    # Головна = афіша
    path("", EventListView.as_view(), name="list"),
    # Slug у URL для красивих посилань: /event/concert-test-20260601/
    path("event/<slug:slug>/", EventDetailView.as_view(), name="detail"),
]
