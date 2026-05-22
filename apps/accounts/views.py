"""
Views для accounts (CBV).

Чому CBV, а не FBV?
- Django вже надає готові класи (CreateView, LoginView, LogoutView) — менше коду писати.
- Уніфікований стиль легше підтримувати, коли у проєкті багато auth-екранів.
"""

from __future__ import annotations

import logging
from datetime import timedelta

from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import CreateView, TemplateView

from .forms import EmailAuthenticationForm, RegistrationForm

logger = logging.getLogger(__name__)


# Імпорт recommendations — лінивий усередині методу. Так уникнемо циклічних імпортів
# (recommendations використовує orders, які можуть знадобитись акаунтам пізніше).
RECOMMENDATIONS_FRESHNESS = timedelta(hours=24)


class RegisterView(CreateView):
    """Реєстрація нового користувача.

    CreateView сам викличе form.save() при валідній формі — нам не треба писати ORM-код.
    Після збереження одразу логінимо користувача, щоб він не вводив email/пароль ще раз.
    """

    form_class = RegistrationForm
    template_name = "accounts/register.html"
    # reverse_lazy — бо при імпорті модуля urlpatterns ще не зібрано;
    # reverse() впав би з NoReverseMatch.
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        # Спершу зберігаємо користувача — отримуємо інстанс
        response = super().form_valid(form)
        # Потім автоматично логінимо: для зручності UX — джун не муситиме одразу йти на /login
        login(self.request, self.object)
        return response


class EmailLoginView(LoginView):
    """Вхід за email. Використовуємо вбудовану LoginView — вона вміє все потрібне:
    редирект, повідомлення про помилки, обробку 'next' параметра.
    """

    form_class = EmailAuthenticationForm
    template_name = "accounts/login.html"
    # Якщо вже залогінений — не показуємо форму, а одразу редиректимо
    redirect_authenticated_user = True


class EmailLogoutView(LogoutView):
    """Вихід. Single Responsibility: вбудована LoginView/LogoutView вже все робить.

    З Django 5 LogoutView приймає лише POST за замовчуванням (захист від CSRF-логауту через GET).
    Тому у шаблоні нав-бару ми робитимемо <form method="post">, а не <a>.
    """

    # Куди редиректимо після виходу — береться з LOGOUT_REDIRECT_URL у settings


class ProfileView(LoginRequiredMixin, TemplateView):
    """Профіль користувача.

    LoginRequiredMixin — джерело правди: якщо не залогінений, редирект на LOGIN_URL.
    Так захищаємо приватну сторінку без зайвої логіки.
    """

    template_name = "accounts/profile.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Лінивий імпорт — щоб уникнути циклу при імпорті config/urls.py
        from apps.recommendations.models import RecommendationLog
        from apps.recommendations.tasks import generate_recommendations

        user = self.request.user

        # Беремо останній лог; .first() поверне None, якщо логів немає.
        # Сортування "-created_at" вже встановлено у Meta моделі.
        latest_log = (
            RecommendationLog.objects.filter(user=user)
            .prefetch_related("recommendedevent_set__event__category",
                              "recommendedevent_set__event__venue")
            .first()
        )

        # Чи треба тригернути перерахунок? Якщо логу немає або він старший за 24 год.
        needs_refresh = (
            latest_log is None
            or (timezone.now() - latest_log.created_at) > RECOMMENDATIONS_FRESHNESS
        )

        if needs_refresh:
            try:
                # .delay() кидає завдання у чергу Celery — не блокує рендер сторінки.
                # Юзер бачить ПОПЕРЕДНІ рекомендації; нові з'являться на наступному заході.
                generate_recommendations.delay(user.pk)
            except Exception as exc:
                # Якщо Redis недоступний — не валимо профіль. Просто логуємо.
                logger.warning("Не вдалося поставити recommendations task: %s", exc)

        context["recommendation_log"] = latest_log
        # Список через through-модель, у потрібному порядку (Meta.ordering = ('position',))
        context["recommended_items"] = (
            latest_log.recommendedevent_set.all() if latest_log else []
        )
        return context
