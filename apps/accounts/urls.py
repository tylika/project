"""
URL-конфігурація додатку accounts.

app_name='accounts' дозволяє посилатись на маршрути як 'accounts:login' з шаблонів та
reverse_lazy() — без хардкоду шляхів.
"""

from django.urls import path

from .views import EmailLoginView, EmailLogoutView, ProfileView, RegisterView

# Namespace для include() в config/urls.py
app_name = "accounts"

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", EmailLoginView.as_view(), name="login"),
    path("logout/", EmailLogoutView.as_view(), name="logout"),
    path("profile/", ProfileView.as_view(), name="profile"),
]
