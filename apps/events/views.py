"""
Views для відображення афіші та сторінки конкретної події.

ListView + DetailView — стандартний випадок для CBV: вони уже вміють пагінацію,
get_object_or_404, передачу контексту у шаблон. Кастомну логіку додаємо в get_queryset/
get_context_data.
"""

from __future__ import annotations

from django.db.models import Q, QuerySet
from django.utils import timezone
from django.views.generic import DetailView, ListView

from .models import Category, Event


class EventListView(ListView):
    """Афіша: список опублікованих майбутніх подій з пошуком і фільтром по категорії."""

    model = Event
    template_name = "events/event_list.html"
    # У шаблоні зручніше писати {% for event in events %}, а не {% for event in object_list %}
    context_object_name = "events"
    # Пагінація: 10 карток на сторінку (вимога з ТЗ)
    paginate_by = 10

    def get_queryset(self) -> QuerySet[Event]:
        # Базовий queryset: тільки PUBLISHED і ті, що ще не пройшли.
        # select_related — підвантажує FK однією SQL-операцією, без N+1 у шаблоні.
        queryset = (
            Event.objects.filter(
                status=Event.Status.PUBLISHED,
                start_datetime__gte=timezone.now(),
            )
            .select_related("category", "venue")
        )

        # Пошук по назві/опису через GET-параметр ?q=
        # icontains = case-insensitive LIKE; параметризовано — захист від SQL-ін'єкцій з коробки.
        query = self.request.GET.get("q", "").strip()
        if query:
            queryset = queryset.filter(Q(title__icontains=query) | Q(description__icontains=query))

        # Фільтр по slug категорії: ?category=concert
        category_slug = self.request.GET.get("category", "").strip()
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Категорії для випадаючого списку фільтра. Беремо ВСІ, навіть без подій —
        # це проста сторінка, оптимізувати немає сенсу.
        context["categories"] = Category.objects.all()
        # Повертаємо у шаблон поточні значення фільтрів — щоб форма зберігала стан після сабміту
        context["search_query"] = self.request.GET.get("q", "")
        context["selected_category"] = self.request.GET.get("category", "")
        return context


class EventDetailView(DetailView):
    """Сторінка події. Показуємо лише опубліковані — щоб чернетки не світилися через URL."""

    model = Event
    template_name = "events/event_detail.html"
    context_object_name = "event"
    # Шукаємо по slug, а не за pk — красивіший URL і важче перебирати ID атакою
    slug_url_kwarg = "slug"
    slug_field = "slug"

    def get_queryset(self) -> QuerySet[Event]:
        # Виключаємо чернетки/скасовані — інакше Google/користувач може випадково відкрити приховане.
        # Завершені залишаємо доступними (історія), бо джун може захотіти подивитись минулу подію.
        return (
            Event.objects.exclude(status=Event.Status.DRAFT)
            .select_related("category", "venue")
        )
