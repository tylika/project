from django.contrib import admin

from .models import RecommendationLog, RecommendedEvent


class RecommendedEventInline(admin.TabularInline):
    """Показуємо у формі лога одразу всі рекомендовані події з їх reason."""
    model = RecommendedEvent
    extra = 0
    autocomplete_fields = ("event",)


@admin.register(RecommendationLog)
class RecommendationLogAdmin(admin.ModelAdmin):
    list_display = ("user", "source", "created_at")
    list_filter = ("source", "created_at")
    search_fields = ("user__email",)
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
    inlines = (RecommendedEventInline,)
