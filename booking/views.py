"""Website views and JSON API endpoints for MAISON AURA online concierge."""

import datetime
import json

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from booking.models import GalleryItem, Master, Review, Service
from booking.services import (
    BookingError,
    cancel_booking,
    create_booking,
    get_available_slots,
    get_salon_profile,
    lookup_booking,
    notify_admins,
)


def index(request):
    """Render the editorial luxury brand experience."""
    lang = request.GET.get("lang") or request.session.get("site_lang", "ru")
    if lang not in {"ru", "uz"}:
        lang = "ru"
    request.session["site_lang"] = lang

    salon = get_salon_profile()
    services = Service.objects.filter(is_active=True)
    masters = Master.objects.filter(is_active=True)
    gallery_items = GalleryItem.objects.filter(is_active=True)
    reviews = Review.objects.filter(is_published=True)

    today = timezone.localdate()
    date_options = [today + datetime.timedelta(days=offset) for offset in range(14)]
    bot_username = (salon.bot_username or getattr(settings, "TELEGRAM_BOT_USERNAME", "")).strip().lstrip("@")

    return render(
        request,
        "index.html",
        {
            "lang": lang,
            "salon": salon,
            "bot_username": bot_username,
            "services": services,
            "masters": masters,
            "gallery_items": gallery_items,
            "reviews": reviews,
            "min_date": today.isoformat(),
            "max_date": date_options[-1].isoformat(),
            "date_options": date_options,
        },
    )


@require_GET
def api_slots(request):
    """Return available booking slots for a master and date."""
    master_raw = request.GET.get("master_id", "")
    date_raw = request.GET.get("date", "")
    if not master_raw.isdigit():
        return JsonResponse({"error": "Invalid master_id", "slots": []}, status=400)

    try:
        target_date = datetime.date.fromisoformat(date_raw)
    except ValueError:
        return JsonResponse({"error": "Invalid date", "slots": []}, status=400)

    slots = get_available_slots(int(master_raw), target_date)
    return JsonResponse({"slots": slots})


@require_POST
def api_book(request):
    """Create a booking from the website concierge modal in the shared database."""
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)

    lang = data.get("language", "ru")
    if lang not in {"ru", "uz"}:
        lang = "ru"

    try:
        service_id = int(data.get("service_id"))
        master_id = int(data.get("master_id"))
        booking_date = datetime.date.fromisoformat(str(data.get("date", "")))
    except (TypeError, ValueError):
        msg = "Проверьте услугу, мастера и дату." if lang == "ru" else "Xizmat, usta va sanani tekshiring."
        return JsonResponse({"ok": False, "error": msg}, status=400)

    try:
        booking = create_booking(
            service_id=service_id,
            master_id=master_id,
            booking_date=booking_date,
            time_str=str(data.get("time", "")),
            client_name=str(data.get("name", "")),
            client_phone=str(data.get("phone", "")),
            comment=str(data.get("comment", "")),
            source="web",
            language=lang,
        )
    except BookingError as exc:
        status_code = 409 if exc.code in {"slot_unavailable", "slot_taken"} else 400
        return JsonResponse({"ok": False, "error": exc.for_lang(lang)}, status=status_code)

    return JsonResponse(
        {
            "ok": True,
            "booking": {
                "id": booking.id,
                "code": booking.booking_code,
                "date": booking.booking_date.strftime("%d.%m.%Y"),
                "time": booking.time_label,
                "price": booking.price_snapshot,
                "master_ru": booking.master.name_ru,
                "master_uz": booking.master.name_uz,
                "service_ru": booking.service.name_ru,
                "service_uz": booking.service.name_uz,
                "client_tier": booking.client.tier if booking.client else "Classic",
                "bonus_points": booking.client.bonus_points if booking.client else 0,
            },
        },
        status=201,
    )


@require_GET
def api_booking_status(request):
    """Look up an appointment by booking code and phone tail."""
    code = request.GET.get("code", "")
    phone = request.GET.get("phone", "")
    lang = request.GET.get("lang", "ru")
    if lang not in {"ru", "uz"}:
        lang = "ru"

    booking = lookup_booking(code, phone)
    if booking is None:
        msg = (
            "Запись не найдена. Проверьте код брони и последние цифры телефона."
            if lang == "ru"
            else "Yozuv topilmadi. Bron kodi va telefon raqami oxirgi raqamlarini tekshiring."
        )
        return JsonResponse({"ok": False, "error": msg}, status=404)

    return JsonResponse(
        {
            "ok": True,
            "booking": {
                "code": booking.booking_code,
                "status": booking.status,
                "date": booking.booking_date.strftime("%d.%m.%Y"),
                "time": booking.time_label,
                "master_ru": booking.master.name_ru,
                "master_uz": booking.master.name_uz,
                "service_ru": booking.service.name_ru,
                "service_uz": booking.service.name_uz,
                "price": booking.price_snapshot,
                "client_name": booking.client_name,
            },
        }
    )


@require_POST
def api_booking_cancel(request):
    """Cancel an appointment from the website after verifying booking code and phone."""
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)

    lang = data.get("language", "ru")
    if lang not in {"ru", "uz"}:
        lang = "ru"

    booking = lookup_booking(str(data.get("code", "")), str(data.get("phone", "")))
    if booking is None:
        msg = "Запись не найдена." if lang == "ru" else "Yozuv topilmadi."
        return JsonResponse({"ok": False, "error": msg}, status=404)

    try:
        cancel_booking(booking.id)
    except BookingError as exc:
        return JsonResponse({"ok": False, "error": exc.for_lang(lang)}, status=400)

    return JsonResponse({"ok": True})


@require_POST
def api_review(request):
    """Submit a guest review for admin moderation."""
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False, "error": "Invalid JSON"}, status=400)

    lang = data.get("language", "ru")
    if lang not in {"ru", "uz"}:
        lang = "ru"

    author = str(data.get("author_name", "")).strip()
    service_label = str(data.get("service_label", "")).strip()[:120]
    text = str(data.get("text", "")).strip()
    try:
        rating = max(1, min(5, int(data.get("rating", 5))))
    except (TypeError, ValueError):
        rating = 5

    if len(author) < 2 or len(text) < 8:
        msg = (
            "Укажите ваше имя и короткий отзыв (от 8 символов)."
            if lang == "ru"
            else "Ismingizni va qisqa fikringizni kiriting (kamida 8 ta belgi)."
        )
        return JsonResponse({"ok": False, "error": msg}, status=400)

    review = Review.objects.create(
        author_name=author[:100],
        service_label=service_label,
        text_ru=text if lang == "ru" else text,
        text_uz=text if lang == "uz" else "",
        rating=rating,
        source_label="Сайт",
        is_published=False,
    )
    notify_admins(
        f"💬 <b>Новый отзыв на модерации</b>\n\n"
        f"👤 {review.author_name} ({'★' * review.rating})\n"
        f"✂️ {review.service_label or 'Общий отзыв'}\n"
        f"📝 {text[:240]}\n\n"
        f"Опубликуйте в админ-панели сайта или в боте."
    )
    return JsonResponse({"ok": True}, status=201)


@require_POST
def api_set_lang(request):
    """Save preferred language in session."""
    try:
        data = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"ok": False}, status=400)

    lang = data.get("lang", "ru")
    if lang in {"ru", "uz"}:
        request.session["site_lang"] = lang
        return JsonResponse({"ok": True, "lang": lang})
    return JsonResponse({"ok": False}, status=400)
