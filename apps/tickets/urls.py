"""URL-конфіг tickets."""

from django.urls import path

from .views import SeatSelectionView, TicketDetailView, VerifyTicketView

app_name = "tickets"

urlpatterns = [
    # Вибір місць — приймає slug події у URL
    path("select/<slug:event_slug>/", SeatSelectionView.as_view(), name="select"),
    # Деталі квитка у профілі (за UUID)
    path("ticket/<uuid:unique_code>/", TicketDetailView.as_view(), name="detail"),
    # Публічний верифікаційний endpoint — той самий URL зашитий у QR
    path("verify/<uuid:unique_code>/", VerifyTicketView.as_view(), name="verify"),
]
