"""Shared booking, CRM, and loyalty business logic for the website and Telegram bot."""

import datetime
import json
import logging
import urllib.error
import urllib.request
from typing import Optional

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from booking.models import (
    Booking,
    ClientProfile,
    Master,
    MasterDayOff,
    SalonProfile,
    Service,
)

logger = logging.getLogger(__name__)


class BookingError(Exception):
    """Domain error with a bilingual user-facing code."""

    def __init__(self, code: str, message_ru: str, message_uz: str) -> None:
        super().__init__(message_ru)
        self.code = code
        self.message_ru = message_ru
        self.message_uz = message_uz

    def for_lang(self, lang: str) -> str:
        return self.message_uz if lang == "uz" else self.message_ru


def get_salon_profile() -> SalonProfile:
    """Return the primary salon profile, creating a default record if missing."""
    profile = SalonProfile.objects.first()
    if profile is None:
        profile = SalonProfile.objects.create()
    return profile


def normalize_phone(phone: str) -> str:
    """Extract digits from a phone number for consistent CRM matching."""
    return "".join(ch for ch in (phone or "") if ch.isdigit())


def sync_client_profile(
    *,
    name: str,
    phone: str,
    telegram_chat_id: Optional[int] = None,
    telegram_username: str = "",
    language: str = "ru",
) -> ClientProfile:
    """Find or create a ClientProfile by Telegram chat ID or phone digits."""
    clean_name = name.strip()
    clean_phone = phone.strip()
    phone_digits = normalize_phone(clean_phone)

    client: Optional[ClientProfile] = None
    if telegram_chat_id is not None:
        client = ClientProfile.objects.filter(telegram_chat_id=telegram_chat_id).first()

    if client is None and len(phone_digits) >= 7:
        tail = phone_digits[-9:]
        for candidate in ClientProfile.objects.all():
            if normalize_phone(candidate.phone).endswith(tail):
                client = candidate
                break

    if client is None:
        return ClientProfile.objects.create(
            name=clean_name,
            phone=clean_phone,
            telegram_chat_id=telegram_chat_id,
            telegram_username=telegram_username.lstrip("@"),
            language=language if language in {"ru", "uz"} else "ru",
        )

    updated_fields: list[str] = []
    if clean_name and client.name != clean_name:
        client.name = clean_name
        updated_fields.append("name")
    if clean_phone and client.phone != clean_phone:
        client.phone = clean_phone
        updated_fields.append("phone")
    if telegram_chat_id is not None and client.telegram_chat_id != telegram_chat_id:
        client.telegram_chat_id = telegram_chat_id
        updated_fields.append("telegram_chat_id")
    if telegram_username and client.telegram_username != telegram_username.lstrip("@"):
        client.telegram_username = telegram_username.lstrip("@")
        updated_fields.append("telegram_username")
    if language in {"ru", "uz"} and client.language != language:
        client.language = language
        updated_fields.append("language")
    if updated_fields:
        updated_fields.append("updated_at")
        client.save(update_fields=updated_fields)
    return client


def send_telegram_text(chat_id: int, text: str) -> bool:
    """Send a plain/HTML Telegram message without raising on network issues."""
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "")
    if not token:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps(
        {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        logger.warning("Failed to send Telegram message to %s: %s", chat_id, exc)
        return False


def notify_admins(text: str) -> None:
    """Send a notification message to every configured admin Telegram ID."""
    for admin_id in getattr(settings, "TELEGRAM_ADMIN_IDS", []):
        send_telegram_text(admin_id, text)


def format_booking_admin_notice(booking: Booking, event: str) -> str:
    """Format an admin notification message for booking lifecycle events."""
    titles = {
        "created": "✦ <b>Новая бронь</b>",
        "cancelled": "✕ <b>Бронь отменена</b>",
        "rescheduled": "↻ <b>Бронь перенесена</b>",
        "completed": "✓ <b>Визит завершён</b>",
    }
    source_label = "Telegram-консьерж" if booking.source == "bot" else "Сайт бренда"
    price_str = f"{booking.price_snapshot:,}".replace(",", " ")
    code_line = f"\n🔖 Код: <code>{booking.booking_code}</code>" if booking.booking_code else ""
    comment_line = f"\n💬 Пожелание: <i>{booking.comment}</i>" if booking.comment else ""
    return (
        f"{titles.get(event, '📌 <b>Обновление брони</b>')}{code_line}\n\n"
        f"👤 Гость: <b>{booking.client_name}</b>\n"
        f"📞 Телефон: <code>{booking.client_phone}</code>\n"
        f"✂️ Услуга: {booking.service.name_ru} ({price_str} сум)\n"
        f"💈 Мастер: {booking.master.name_ru}\n"
        f"📅 Визит: <b>{booking.booking_date.strftime('%d.%m.%Y')} в {booking.time_label}</b>\n"
        f"📍 Канал: {source_label}"
        f"{comment_line}"
    )


def get_available_slots(
    master_id: int,
    target_date: datetime.date,
    exclude_booking_id: Optional[int] = None,
    now_dt: Optional[datetime.datetime] = None,
) -> list[str]:
    """Return available HH:MM time strings for a master on a given date."""
    profile = get_salon_profile()
    if not profile.is_open_today:
        return []

    master = Master.objects.filter(id=master_id, is_active=True).first()
    if master is None:
        return []

    if MasterDayOff.objects.filter(master=master, date=target_date).exists():
        return []

    now_local = timezone.localtime(now_dt or timezone.now())
    today = now_local.date()
    if target_date < today:
        return []

    start_time = master.work_start or profile.open_time
    end_time = master.work_end or profile.close_time
    step_minutes = max(15, profile.slot_step_minutes or 60)

    occupied_qs = Booking.objects.filter(
        master=master,
        booking_date=target_date,
        status="confirmed",
    )
    if exclude_booking_id is not None:
        occupied_qs = occupied_qs.exclude(id=exclude_booking_id)

    occupied_times = {b.booking_time.strftime("%H:%M") for b in occupied_qs}

    cursor = datetime.datetime.combine(target_date, start_time)
    end_dt = datetime.datetime.combine(target_date, end_time)
    min_allowed_dt = now_local.replace(tzinfo=None) + datetime.timedelta(minutes=15)

    slots: list[str] = []
    while cursor + datetime.timedelta(minutes=step_minutes) <= end_dt:
        label = cursor.strftime("%H:%M")
        is_future_enough = target_date > today or cursor >= min_allowed_dt
        if is_future_enough and label not in occupied_times:
            slots.append(label)
        cursor += datetime.timedelta(minutes=step_minutes)

    return slots


def parse_time_str(time_str: str) -> datetime.time:
    """Parse HH:MM string into datetime.time or raise BookingError."""
    try:
        return datetime.datetime.strptime(time_str.strip(), "%H:%M").time()
    except ValueError as exc:
        raise BookingError(
            "invalid_time",
            "Неверный формат времени.",
            "Vaqt formati noto'g'ri.",
        ) from exc


def create_booking(
    *,
    service_id: int,
    master_id: int,
    booking_date: datetime.date,
    time_str: str,
    client_name: str,
    client_phone: str,
    source: str = "web",
    telegram_chat_id: Optional[int] = None,
    telegram_username: str = "",
    comment: str = "",
    language: str = "ru",
    now_dt: Optional[datetime.datetime] = None,
) -> Booking:
    """Create a confirmed booking with strict double-booking protection and CRM sync."""
    clean_name = client_name.strip()
    clean_phone = client_phone.strip()
    clean_comment = (comment or "").strip()[:300]
    if len(clean_name) < 2:
        raise BookingError("invalid_name", "Укажите ваше имя.", "Ismingizni kiriting.")
    if sum(ch.isdigit() for ch in clean_phone) < 7:
        raise BookingError(
            "invalid_phone",
            "Укажите корректный номер телефона.",
            "To'g'ri telefon raqamini kiriting.",
        )

    service = Service.objects.filter(id=service_id, is_active=True).first()
    if service is None:
        raise BookingError("invalid_service", "Услуга не найдена.", "Xizmat topilmadi.")

    master = Master.objects.filter(id=master_id, is_active=True).first()
    if master is None:
        raise BookingError("invalid_master", "Мастер не найден.", "Usta topilmadi.")

    booking_time = parse_time_str(time_str)
    slot_label = booking_time.strftime("%H:%M")

    available = get_available_slots(master.id, booking_date, now_dt=now_dt)
    if slot_label not in available:
        raise BookingError(
            "slot_unavailable",
            "Это время уже занято или недоступно. Пожалуйста, выберите другое.",
            "Bu vaqt band qilingan yoki mavjud emas. Boshqa vaqtni tanlang.",
        )

    norm_lang = language if language in {"ru", "uz"} else "ru"

    try:
        with transaction.atomic():
            client = sync_client_profile(
                name=clean_name,
                phone=clean_phone,
                telegram_chat_id=telegram_chat_id,
                telegram_username=telegram_username,
                language=norm_lang,
            )
            booking = Booking.objects.create(
                client=client,
                service=service,
                master=master,
                booking_date=booking_date,
                booking_time=booking_time,
                client_name=clean_name,
                client_phone=clean_phone,
                comment=clean_comment,
                source=source,
                telegram_chat_id=telegram_chat_id,
                language=norm_lang,
                status="confirmed",
                price_snapshot=service.price,
            )
    except IntegrityError as exc:
        raise BookingError(
            "slot_taken",
            "Это время только что заняли. Выберите, пожалуйста, другой слот.",
            "Bu vaqt hozirgina band qilindi. Boshqa vaqtni tanlang.",
        ) from exc

    notify_admins(format_booking_admin_notice(booking, "created"))
    return booking


def reschedule_booking(
    booking_id: int,
    new_date: datetime.date,
    new_time_str: str,
    telegram_chat_id: Optional[int] = None,
    now_dt: Optional[datetime.datetime] = None,
) -> Booking:
    """Move an existing confirmed booking to a new date/time safely."""
    qs = Booking.objects.select_related("service", "master").filter(id=booking_id, status="confirmed")
    if telegram_chat_id is not None:
        qs = qs.filter(telegram_chat_id=telegram_chat_id)
    booking = qs.first()
    if booking is None:
        raise BookingError("not_found", "Запись не найдена.", "Yozuv topilmadi.")

    new_time = parse_time_str(new_time_str)
    slot_label = new_time.strftime("%H:%M")

    available = get_available_slots(
        booking.master_id,
        new_date,
        exclude_booking_id=booking.id,
        now_dt=now_dt,
    )
    if slot_label not in available:
        raise BookingError(
            "slot_unavailable",
            "Выбранное время уже занято.",
            "Tanlangan vaqt allaqachon band.",
        )

    try:
        with transaction.atomic():
            booking.booking_date = new_date
            booking.booking_time = new_time
            booking.reminder_sent = False
            booking.save(update_fields=["booking_date", "booking_time", "reminder_sent", "updated_at"])
    except IntegrityError as exc:
        raise BookingError(
            "slot_taken",
            "Это время только что заняли.",
            "Bu vaqt hozirgina band qilindi.",
        ) from exc

    notify_admins(format_booking_admin_notice(booking, "rescheduled"))
    return booking


def cancel_booking(booking_id: int, telegram_chat_id: Optional[int] = None) -> Booking:
    """Cancel an existing confirmed booking."""
    qs = Booking.objects.select_related("service", "master").filter(id=booking_id, status="confirmed")
    if telegram_chat_id is not None:
        qs = qs.filter(telegram_chat_id=telegram_chat_id)
    booking = qs.first()
    if booking is None:
        raise BookingError("not_found", "Активная запись не найдена.", "Faol yozuv topilmadi.")

    booking.status = "cancelled"
    booking.save(update_fields=["status", "updated_at"])
    notify_admins(format_booking_admin_notice(booking, "cancelled"))
    return booking


def complete_booking(booking_id: int) -> Booking:
    """Mark a confirmed booking as completed and award loyalty bonus points."""
    with transaction.atomic():
        booking = (
            Booking.objects.select_related("service", "master", "client")
            .filter(id=booking_id, status="confirmed")
            .first()
        )
        if booking is None:
            raise BookingError("not_found", "Активная запись не найдена.", "Faol yozuv topilmadi.")

        booking.status = "completed"
        if not booking.bonus_awarded and booking.client is not None:
            profile = get_salon_profile()
            pct = max(0, profile.bonus_percent)
            earned = int(round((booking.price_snapshot or booking.service.price) * pct / 100))
            booking.client.visits_count += 1
            booking.client.bonus_points += earned
            booking.client.save(update_fields=["visits_count", "bonus_points", "updated_at"])
            booking.bonus_awarded = True
        booking.save(update_fields=["status", "bonus_awarded", "updated_at"])

    notify_admins(format_booking_admin_notice(booking, "completed"))
    return booking


def lookup_booking(code: str, phone: str) -> Optional[Booking]:
    """Find a booking by brand booking code and matching phone tail."""
    clean_code = (code or "").strip().upper()
    digits = normalize_phone(phone)
    if not clean_code or len(digits) < 4:
        return None
    booking = Booking.objects.select_related("service", "master").filter(booking_code__iexact=clean_code).first()
    if booking is None:
        return None
    stored_digits = normalize_phone(booking.client_phone)
    if stored_digits.endswith(digits[-4:]):
        return booking
    return None


def get_dashboard_stats() -> dict[str, int]:
    """Return aggregate salon KPIs for admin dashboards."""
    today = timezone.localdate()
    week_end = today + datetime.timedelta(days=7)

    today_qs = Booking.objects.filter(booking_date=today).exclude(status="cancelled")
    week_qs = Booking.objects.filter(booking_date__range=(today, week_end)).exclude(status="cancelled")

    today_revenue = today_qs.aggregate(total=Sum("price_snapshot")).get("total") or 0
    week_revenue = week_qs.aggregate(total=Sum("price_snapshot")).get("total") or 0

    return {
        "today_count": today_qs.count(),
        "today_revenue": int(today_revenue),
        "week_count": week_qs.count(),
        "week_revenue": int(week_revenue),
        "total_clients": ClientProfile.objects.count(),
        "active_bookings": Booking.objects.filter(status="confirmed", booking_date__gte=today).count(),
    }
