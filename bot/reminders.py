"""Background 2-hour appointment reminder checker."""

import datetime
from typing import Any, Optional

from django.utils import timezone

from bot.texts import t
from booking.models import Booking
from booking.services import get_salon_profile


def process_due_reminders(api: Any, now_dt: Optional[datetime.datetime] = None) -> int:
    """Send reminders for confirmed bot bookings starting within 2 hours."""
    now_local = timezone.localtime(now_dt or timezone.now())
    today = now_local.date()
    tomorrow = today + datetime.timedelta(days=1)

    candidates = Booking.objects.select_related("service", "master").filter(
        status="confirmed",
        reminder_sent=False,
        telegram_chat_id__isnull=False,
        booking_date__in=[today, tomorrow],
    )

    salon = get_salon_profile()
    sent_count = 0

    for booking in candidates:
        visit_naive = datetime.datetime.combine(booking.booking_date, booking.booking_time)
        visit_dt = timezone.make_aware(visit_naive, timezone.get_current_timezone())
        delta_seconds = (visit_dt - now_local).total_seconds()
        if 0 < delta_seconds <= 7200:
            lang = booking.language if booking.language in {"ru", "uz"} else "ru"
            svc_name = booking.service.name_uz if lang == "uz" else booking.service.name_ru
            mst_name = booking.master.name_uz if lang == "uz" else booking.master.name_ru
            addr = salon.city_address_uz if lang == "uz" else salon.city_address_ru
            msg = t(
                lang,
                "reminder_msg",
                code=booking.booking_code or f"#{booking.id}",
                time=booking.time_label,
                service=svc_name,
                master=mst_name,
                address=addr,
            )
            kb = {
                "inline_keyboard": [
                    [
                        {"text": t(lang, "btn_send_map"), "callback_data": "menu:map"},
                        {"text": t(lang, "btn_my_bookings"), "callback_data": "menu:my"},
                    ]
                ]
            }
            res = api.send_message(booking.telegram_chat_id, msg, reply_markup=kb)
            if res.get("ok"):
                booking.reminder_sent = True
                booking.save(update_fields=["reminder_sent", "updated_at"])
                sent_count += 1

    return sent_count
