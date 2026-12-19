"""Branded Django Admin for MAISON AURA (CRM, bookings, catalog, and lookbook)."""

from django.contrib import admin
from django.utils.html import format_html

from booking.models import (
    Booking,
    ClientProfile,
    GalleryItem,
    Master,
    MasterDayOff,
    Review,
    SalonProfile,
    Service,
    TelegramUserState,
)
from booking.services import BookingError, cancel_booking, complete_booking


@admin.register(SalonProfile)
class SalonProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "work_hours_ru", "bonus_percent", "is_open_today")
    fieldsets = (
        (
            "Бренд и позиционирование",
            {
                "fields": (
                    "name",
                    ("subtitle_ru", "subtitle_uz"),
                    ("tagline_ru", "tagline_uz"),
                    ("story_ru", "story_uz"),
                    ("years_experience", "rating_score", "guests_count_label"),
                )
            },
        ),
        (
            "Контакты и соцсети",
            {
                "fields": (
                    ("city_address_ru", "city_address_uz"),
                    ("phone", "email"),
                    ("telegram_url", "instagram_url", "bot_username"),
                    ("map_lat", "map_lon"),
                )
            },
        ),
        (
            "Расписание и программа лояльности",
            {
                "fields": (
                    ("work_hours_ru", "work_hours_uz"),
                    ("open_time", "close_time", "slot_step_minutes"),
                    ("currency_ru", "currency_uz", "bonus_percent"),
                    "is_open_today",
                )
            },
        ),
    )


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = (
        "name_ru",
        "category",
        "price",
        "duration_minutes",
        "is_featured",
        "badge_ru",
        "is_active",
        "sort_order",
    )
    list_editable = ("price", "duration_minutes", "is_featured", "is_active", "sort_order")
    list_filter = ("category", "is_featured", "is_active")
    search_fields = ("name_ru", "name_uz")


@admin.register(Master)
class MasterAdmin(admin.ModelAdmin):
    list_display = (
        "name_ru",
        "specialty_ru",
        "experience_years",
        "rating",
        "work_start",
        "work_end",
        "is_active",
        "sort_order",
    )
    list_editable = ("is_active", "sort_order")
    list_filter = ("is_active",)
    search_fields = ("name_ru", "name_uz", "specialty_ru")


@admin.register(MasterDayOff)
class MasterDayOffAdmin(admin.ModelAdmin):
    list_display = ("master", "date", "reason")
    list_filter = ("master", "date")


@admin.register(GalleryItem)
class GalleryItemAdmin(admin.ModelAdmin):
    list_display = ("title_ru", "category_ru", "static_image", "is_active", "sort_order")
    list_editable = ("is_active", "sort_order")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("author_name", "service_label", "rating", "source_label", "is_published", "created_at")
    list_editable = ("is_published",)
    list_filter = ("is_published", "rating", "source_label")
    search_fields = ("author_name", "text_ru", "service_label")


@admin.register(ClientProfile)
class ClientProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "loyalty_tier", "visits_count", "bonus_points", "language", "updated_at")
    list_filter = ("language",)
    search_fields = ("name", "phone", "telegram_username")
    readonly_fields = ("created_at", "updated_at")

    @admin.display(description="Уровень")
    def loyalty_tier(self, obj: ClientProfile) -> str:
        colors = {"Gold": "#d4af37", "Silver": "#c0c5ce", "Classic": "#8e887d"}
        tier = obj.tier
        return format_html(
            '<strong style="color:{};">{}</strong>',
            colors.get(tier, "#8e887d"),
            tier,
        )


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "booking_code",
        "booking_date",
        "booking_time",
        "master",
        "service",
        "client_name",
        "client_phone",
        "source",
        "status",
        "reminder_sent",
    )
    list_filter = ("status", "booking_date", "master", "source")
    search_fields = ("booking_code", "client_name", "client_phone")
    list_editable = ("status",)
    date_hierarchy = "booking_date"
    actions = ("mark_completed_action", "mark_cancelled_action")

    @admin.action(description="Завершить выбранные визиты и начислить бонусы")
    def mark_completed_action(self, request, queryset) -> None:
        count = 0
        for booking in queryset.filter(status="confirmed"):
            try:
                complete_booking(booking.id)
                count += 1
            except BookingError:
                pass
        self.message_user(request, f"Завершено визитов: {count}")

    @admin.action(description="Отменить выбранные записи")
    def mark_cancelled_action(self, request, queryset) -> None:
        count = 0
        for booking in queryset.filter(status="confirmed"):
            try:
                cancel_booking(booking.id)
                count += 1
            except BookingError:
                pass
        self.message_user(request, f"Отменено записей: {count}")


@admin.register(TelegramUserState)
class TelegramUserStateAdmin(admin.ModelAdmin):
    list_display = ("chat_id", "language", "state", "updated_at")
    list_filter = ("language", "state")
