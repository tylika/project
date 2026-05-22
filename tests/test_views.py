"""
Тести доступності views для анонімних і залогінених користувачів.
"""

from __future__ import annotations

import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_event_list_accessible_to_anonymous(client, event):
    """Афіша має бути публічною — інакше відвідувач без акаунта не побачить подій."""
    response = client.get(reverse("events:list"))
    assert response.status_code == 200
    # Подія у статусі PUBLISHED — має з'явитись на сторінці
    assert event.title.encode("utf-8") in response.content


@pytest.mark.django_db
def test_profile_redirects_anonymous_to_login(client):
    """Приватний профіль має редиректити анонімного юзера на сторінку логіну."""
    response = client.get(reverse("accounts:profile"))
    # 302 = редирект; перевіряємо, що next= веде назад на профіль
    assert response.status_code == 302
    assert reverse("accounts:login") in response.url
    assert "next=" in response.url


@pytest.mark.django_db
def test_orders_list_redirects_anonymous(client):
    """Список замовлень — теж приватний; має бути захищений LoginRequiredMixin."""
    response = client.get(reverse("orders:list"))
    assert response.status_code == 302
    assert reverse("accounts:login") in response.url


@pytest.mark.django_db
def test_authenticated_user_can_access_profile(client, user):
    """Залогінений юзер бачить профіль з кодом 200, а не редирект."""
    client.force_login(user)
    response = client.get(reverse("accounts:profile"))
    assert response.status_code == 200
    assert user.email.encode("utf-8") in response.content
