"""Telegram bot update router and state machine (MAISON AURA concierge + admin suite)."""

import datetime
from typing import Any, Optional

from django.conf import settings
from django.utils import timezone

from bot.texts import t
from booking.models import (
    Booking,
    ClientProfile,
    Master,
    Review,
    Service,
    TelegramUserState,
)
from booking.services import (
    BookingError,
    cancel_booking,
    complete_booking,
    create_booking,
    get_available_slots,
    get_dashboard_stats,
    get_salon_profile,
    reschedule_booking,
)


def is_admin(chat_id: int) -> bool:
    return chat_id in getattr(settings, "TELEGRAM_ADMIN_IDS", [])


def get_user_state(chat_id: int) -> TelegramUserState:
    obj, _ = TelegramUserState.objects.get_or_create(chat_id=chat_id)
    return obj


def main_menu_keyboard(lang: str, chat_id: int) -> dict[str, Any]:
    rows = [
        [{"text": t(lang, "btn_book"), "callback_data": "menu:book"}],
        [
            {"text": t(lang, "btn_my_bookings"), "callback_data": "menu:my"},
            {"text": t(lang, "btn_loyalty"), "callback_data": "menu:loyalty"},
        ],
        [
            {"text": t(lang, "btn_services"), "callback_data": "menu:services"},
            {"text": t(lang, "btn_masters"), "callback_data": "menu:masters"},
        ],
        [
            {"text": t(lang, "btn_contacts"), "callback_data": "menu:contacts"},
            {"text": t(lang, "btn_lang"), "callback_data": "menu:lang"},
        ],
    ]
    if is_admin(chat_id):
        rows.append([{"text": t(lang, "btn_admin"), "callback_data": "admin:menu"}])
    return {"inline_keyboard": rows}


def language_keyboard() -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [
                {"text": "🇷🇺 Русский", "callback_data": "lang:ru"},
                {"text": "🇺🇿 O'zbekcha", "callback_data": "lang:uz"},
            ]
        ]
    }


def date_keyboard(prefix: str, lang: str, days: int = 8) -> dict[str, Any]:
    today = timezone.localdate()
    rows: list[list[dict[str, str]]] = []
    week_ru = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
    week_uz = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]

    current_row: list[dict[str, str]] = []
    for offset in range(days):
        d = today + datetime.timedelta(days=offset)
        day_name = (week_uz if lang == "uz" else week_ru)[d.weekday()]
        label = f"{d.strftime('%d.%m')} ({day_name})"
        current_row.append({"text": label, "callback_data": f"{prefix}:{d.isoformat()}"})
        if len(current_row) == 2:
            rows.append(current_row)
            current_row = []
    if current_row:
        rows.append(current_row)
    rows.append([{"text": t(lang, "btn_back"), "callback_data": "menu:home"}])
    return {"inline_keyboard": rows}


def send_main_menu(api: Any, chat_id: int, lang: str, message_id: Optional[int] = None) -> None:
    salon = get_salon_profile()
    subtitle = salon.subtitle_uz if lang == "uz" else salon.subtitle_ru
    text = t(lang, "welcome", salon=salon.name, subtitle=subtitle)
    markup = main_menu_keyboard(lang, chat_id)
    if message_id is not None:
        api.edit_message_text(chat_id, message_id, text, reply_markup=markup)
    else:
        api.send_message(chat_id, text, reply_markup=markup)


def _services_markup(lang: str) -> dict[str, Any]:
    salon = get_salon_profile()
    curr = salon.currency_uz if lang == "uz" else salon.currency_ru
    rows = []
    for svc in Service.objects.filter(is_active=True):
        name = svc.name_uz if lang == "uz" else svc.name_ru
        star = "✦ " if svc.is_featured else ""
        rows.append(
            [{"text": f"{star}{name} — {svc.formatted_price(curr)}", "callback_data": f"book:svc:{svc.id}"}]
        )
    rows.append([{"text": t(lang, "btn_back"), "callback_data": "menu:home"}])
    return {"inline_keyboard": rows}


def _send_services_list(api: Any, chat_id: int, lang: str, message_id: Optional[int] = None) -> None:
    salon = get_salon_profile()
    curr = salon.currency_uz if lang == "uz" else salon.currency_ru
    lines = [t(lang, "services_header")]
    for svc in Service.objects.filter(is_active=True):
        name = svc.name_uz if lang == "uz" else svc.name_ru
        badge = f" [{svc.badge_uz if lang == 'uz' else svc.badge_ru}]" if (svc.badge_ru or svc.badge_uz) else ""
        lines.append(f"• <b>{name}</b>{badge}\n  {svc.formatted_price(curr)} · {svc.duration_minutes} мин")
    kb = {
        "inline_keyboard": [
            [{"text": t(lang, "btn_book"), "callback_data": "menu:book"}],
            [{"text": t(lang, "btn_back"), "callback_data": "menu:home"}],
        ]
    }
    if message_id is not None:
        api.edit_message_text(chat_id, message_id, "\n".join(lines), reply_markup=kb)
    else:
        api.send_message(chat_id, "\n".join(lines), reply_markup=kb)


def _send_contacts(api: Any, chat_id: int, lang: str, message_id: Optional[int] = None) -> None:
    salon = get_salon_profile()
    text = t(
        lang,
        "contacts_text",
        salon=salon.name,
        address=salon.city_address_uz if lang == "uz" else salon.city_address_ru,
        hours=salon.work_hours_uz if lang == "uz" else salon.work_hours_ru,
        phone=salon.phone,
        email=salon.email,
        telegram=salon.telegram_url,
        instagram=salon.instagram_url,
    )
    kb = {
        "inline_keyboard": [
            [{"text": t(lang, "btn_send_map"), "callback_data": "menu:map"}],
            [{"text": t(lang, "btn_book"), "callback_data": "menu:book"}],
            [{"text": t(lang, "btn_back"), "callback_data": "menu:home"}],
        ]
    }
    if message_id is not None:
        api.edit_message_text(chat_id, message_id, text, reply_markup=kb)
    else:
        api.send_message(chat_id, text, reply_markup=kb)


def _send_my_bookings(api: Any, chat_id: int, lang: str, message_id: Optional[int] = None) -> None:
    today = timezone.localdate()
    bookings = list(
        Booking.objects.select_related("service", "master")
        .filter(telegram_chat_id=chat_id, status="confirmed", booking_date__gte=today)
        .order_by("booking_date", "booking_time")
    )
    if not bookings:
        kb = {
            "inline_keyboard": [
                [{"text": t(lang, "btn_book"), "callback_data": "menu:book"}],
                [{"text": t(lang, "btn_back"), "callback_data": "menu:home"}],
            ]
        }
        if message_id is not None:
            api.edit_message_text(chat_id, message_id, t(lang, "no_bookings"), reply_markup=kb)
        else:
            api.send_message(chat_id, t(lang, "no_bookings"), reply_markup=kb)
        return

    if message_id is not None:
        api.edit_message_text(chat_id, message_id, t(lang, "your_bookings"))
    else:
        api.send_message(chat_id, t(lang, "your_bookings"))

    for b in bookings:
        svc_name = b.service.name_uz if lang == "uz" else b.service.name_ru
        mst_name = b.master.name_uz if lang == "uz" else b.master.name_ru
        card = t(
            lang,
            "booking_card",
            code=b.booking_code or f"#{b.id}",
            date=b.booking_date.strftime("%d.%m.%Y"),
            time=b.time_label,
            service=svc_name,
            master=mst_name,
        )
        kb = {
            "inline_keyboard": [
                [
                    {"text": t(lang, "btn_reschedule"), "callback_data": f"resched:start:{b.id}"},
                    {"text": t(lang, "btn_cancel_booking"), "callback_data": f"cancel:do:{b.id}"},
                ]
            ]
        }
        api.send_message(chat_id, card, reply_markup=kb)
    api.send_message(
        chat_id,
        "—",
        reply_markup={"inline_keyboard": [[{"text": t(lang, "btn_home"), "callback_data": "menu:home"}]]},
    )


def _prompt_phone_step(api: Any, chat_id: int, lang: str, user_state: TelegramUserState, name: str) -> None:
    payload = user_state.get_payload()
    payload["name"] = name
    user_state.state = "await_phone"
    user_state.set_payload(payload)
    user_state.save()
    reply_kb = {
        "keyboard": [[{"text": t(lang, "share_phone_btn"), "request_contact": True}]],
        "resize_keyboard": True,
        "one_time_keyboard": True,
    }
    api.send_message(chat_id, t(lang, "enter_phone"), reply_markup=reply_kb)


def _finalize_bot_booking(
    api: Any,
    chat_id: int,
    lang: str,
    user_state: TelegramUserState,
    phone: str,
    telegram_username: str = "",
) -> None:
    payload = user_state.get_payload()
    try:
        booking_date = datetime.date.fromisoformat(payload["date"])
        booking = create_booking(
            service_id=int(payload["service_id"]),
            master_id=int(payload["master_id"]),
            booking_date=booking_date,
            time_str=payload["time"],
            client_name=payload["name"],
            client_phone=phone,
            source="bot",
            telegram_chat_id=chat_id,
            telegram_username=telegram_username,
            language=lang,
        )
    except BookingError as exc:
        api.send_message(chat_id, exc.for_lang(lang), reply_markup={"remove_keyboard": True})
        if exc.code in {"slot_unavailable", "slot_taken"}:
            user_state.state = "idle"
            user_state.save()
            send_main_menu(api, chat_id, lang)
        return

    user_state.state = "idle"
    user_state.set_payload({})
    user_state.save()

    salon = get_salon_profile()
    curr = salon.currency_uz if lang == "uz" else salon.currency_ru
    svc_name = booking.service.name_uz if lang == "uz" else booking.service.name_ru
    mst_name = booking.master.name_uz if lang == "uz" else booking.master.name_ru
    addr = salon.city_address_uz if lang == "uz" else salon.city_address_ru
    price_str = f"{booking.price_snapshot:,}".replace(",", " ") + f" {curr}"

    api.send_message(
        chat_id,
        t(
            lang,
            "booking_confirmed",
            code=booking.booking_code or f"#{booking.id}",
            service=svc_name,
            master=mst_name,
            date=booking.booking_date.strftime("%d.%m.%Y"),
            time=booking.time_label,
            price=price_str,
            address=addr,
        ),
        reply_markup={"remove_keyboard": True},
    )
    send_main_menu(api, chat_id, lang)


def handle_update(api: Any, update: dict[str, Any]) -> None:
    """Dispatch a single Telegram update."""
    if "callback_query" in update:
        _handle_callback(api, update["callback_query"])
    elif "message" in update:
        _handle_message(api, update["message"])


def _handle_message(api: Any, message: dict[str, Any]) -> None:
    chat_id = message["chat"]["id"]
    username = message.get("from", {}).get("username", "") or ""
    user_state = get_user_state(chat_id)
    lang = user_state.language

    text = (message.get("text") or "").strip()
    contact = message.get("contact")

    if text.startswith("/start"):
        parts = text.split(maxsplit=1)
        deep_link = parts[1].strip().lower() if len(parts) > 1 else ""
        user_state.state = "idle"
        user_state.set_payload({})
        user_state.save()
        if deep_link == "book":
            api.send_message(chat_id, t(lang, "choose_service"), reply_markup=_services_markup(lang))
            return
        if deep_link == "services":
            _send_services_list(api, chat_id, lang)
            return
        api.send_message(chat_id, t(lang, "choose_lang"), reply_markup=language_keyboard())
        return

    if text.startswith("/menu"):
        user_state.state = "idle"
        user_state.save()
        send_main_menu(api, chat_id, lang)
        return

    if text.startswith("/book"):
        user_state.state = "idle"
        user_state.set_payload({})
        user_state.save()
        api.send_message(chat_id, t(lang, "choose_service"), reply_markup=_services_markup(lang))
        return

    if text.startswith("/my"):
        _send_my_bookings(api, chat_id, lang)
        return

    if text.startswith("/services"):
        _send_services_list(api, chat_id, lang)
        return

    if text.startswith("/contacts"):
        _send_contacts(api, chat_id, lang)
        return

    if text.startswith("/admin"):
        if not is_admin(chat_id):
            api.send_message(chat_id, t(lang, "admin_denied"))
            return
        user_state.state = "idle"
        user_state.save()
        api.send_message(chat_id, t(lang, "admin_menu"), reply_markup=_admin_menu_keyboard(lang))
        return

    if text.startswith("/cancel"):
        user_state.state = "idle"
        user_state.set_payload({})
        user_state.save()
        send_main_menu(api, chat_id, lang)
        return

    if user_state.state == "await_name":
        if len(text) < 2:
            api.send_message(chat_id, t(lang, "enter_name"))
            return
        _prompt_phone_step(api, chat_id, lang, user_state, text)
        return

    if user_state.state == "await_phone":
        phone = contact.get("phone_number", "") if isinstance(contact, dict) else text
        _finalize_bot_booking(api, chat_id, lang, user_state, phone, telegram_username=username)
        return

    if user_state.state == "admin_edit_price" and is_admin(chat_id):
        digits = "".join(ch for ch in text if ch.isdigit())
        payload = user_state.get_payload()
        service = Service.objects.filter(id=payload.get("edit_service_id")).first()
        if not digits or service is None:
            api.send_message(chat_id, "Введите цену числом, например: 150000")
            return
        service.price = int(digits)
        service.save(update_fields=["price"])
        user_state.state = "idle"
        user_state.set_payload({})
        user_state.save()
        api.send_message(
            chat_id,
            f"✅ Цена услуги «{service.name_ru}» обновлена: {service.price:,}".replace(",", " "),
            reply_markup=_admin_menu_keyboard(lang),
        )
        return

    if user_state.state == "admin_add_service" and is_admin(chat_id):
        parts = [p.strip() for p in text.split("|")]
        if len(parts) < 3 or not "".join(c for c in parts[2] if c.isdigit()):
            api.send_message(
                chat_id,
                "Формат: <code>Название RU | Название UZ | Цена</code>\n"
                "Пример: <code>Детская стрижка | Bolalar turmagi | 80000</code>",
            )
            return
        price = int("".join(c for c in parts[2] if c.isdigit()))
        svc = Service.objects.create(
            name_ru=parts[0],
            name_uz=parts[1],
            price=price,
            duration_minutes=45,
        )
        user_state.state = "idle"
        user_state.save()
        api.send_message(
            chat_id,
            f"✅ Добавлена услуга: <b>{svc.name_ru}</b> — {svc.price:,}".replace(",", " "),
            reply_markup=_admin_menu_keyboard(lang),
        )
        return

    if user_state.state == "admin_edit_hours" and is_admin(chat_id):
        if "-" not in text:
            api.send_message(chat_id, "Введите часы в формате <code>09:00-21:00</code>")
            return
        start_str, end_str = [p.strip() for p in text.split("-", 1)]
        try:
            open_t = datetime.datetime.strptime(start_str, "%H:%M").time()
            close_t = datetime.datetime.strptime(end_str, "%H:%M").time()
        except ValueError:
            api.send_message(chat_id, "Неверный формат. Пример: <code>09:00-21:00</code>")
            return
        if close_t <= open_t:
            api.send_message(chat_id, "Время закрытия должно быть позже открытия.")
            return
        salon = get_salon_profile()
        salon.open_time = open_t
        salon.close_time = close_t
        salon.work_hours_ru = f"Ежедневно {start_str}–{end_str}"
        salon.work_hours_uz = f"Har kuni {start_str}–{end_str}"
        salon.save()
        user_state.state = "idle"
        user_state.save()
        api.send_message(
            chat_id,
            f"✅ Новое расписание салона: <b>{start_str}–{end_str}</b>",
            reply_markup=_admin_menu_keyboard(lang),
        )
        return

    send_main_menu(api, chat_id, lang)


def _handle_callback(api: Any, cq: dict[str, Any]) -> None:
    cq_id = cq["id"]
    message = cq.get("message") or {}
    chat_id = message.get("chat", {}).get("id")
    message_id = message.get("message_id")
    data = cq.get("data", "")

    if chat_id is None:
        return

    api.answer_callback_query(cq_id)
    user_state = get_user_state(chat_id)
    lang = user_state.language

    if data.startswith("lang:"):
        chosen = data.split(":", 1)[1]
        user_state.language = "uz" if chosen == "uz" else "ru"
        user_state.state = "idle"
        user_state.save()
        send_main_menu(api, chat_id, user_state.language, message_id=message_id)
        return

    if data == "menu:home":
        user_state.state = "idle"
        user_state.save()
        send_main_menu(api, chat_id, lang, message_id=message_id)
        return

    if data == "menu:lang":
        api.edit_message_text(chat_id, message_id, t(lang, "choose_lang"), reply_markup=language_keyboard())
        return

    if data == "menu:services":
        _send_services_list(api, chat_id, lang, message_id=message_id)
        return

    if data == "menu:masters":
        lines = [t(lang, "masters_header")]
        rows = []
        for mst in Master.objects.filter(is_active=True):
            name = mst.name_uz if lang == "uz" else mst.name_ru
            spec = mst.specialty_uz if lang == "uz" else mst.specialty_ru
            bio = mst.bio_uz if lang == "uz" else mst.bio_ru
            lines.append(f"💈 <b>{name}</b> ★ {mst.rating}\n<i>{spec}</i>\n{bio}\n")
            rows.append([{"text": f"✦ {name}", "callback_data": f"book:pick_mst:{mst.id}"}])
        rows.append([{"text": t(lang, "btn_back"), "callback_data": "menu:home"}])
        api.edit_message_text(chat_id, message_id, "\n".join(lines), reply_markup={"inline_keyboard": rows})
        return

    if data == "menu:loyalty":
        salon = get_salon_profile()
        client = ClientProfile.objects.filter(telegram_chat_id=chat_id).first()
        if client is None:
            text = t(lang, "loyalty_empty", salon=salon.name)
        else:
            curr = salon.currency_uz if lang == "uz" else salon.currency_ru
            pts = f"{client.bonus_points:,}".replace(",", " ") + f" {curr}"
            text = t(
                lang,
                "loyalty_card",
                salon=salon.name,
                name=client.name,
                tier=client.tier,
                points=pts,
                visits=client.visits_count,
                bonus_pct=salon.bonus_percent,
            )
        kb = {
            "inline_keyboard": [
                [{"text": t(lang, "btn_book"), "callback_data": "menu:book"}],
                [{"text": t(lang, "btn_back"), "callback_data": "menu:home"}],
            ]
        }
        api.edit_message_text(chat_id, message_id, text, reply_markup=kb)
        return

    if data == "menu:contacts":
        _send_contacts(api, chat_id, lang, message_id=message_id)
        return

    if data == "menu:map":
        salon = get_salon_profile()
        api.send_location(chat_id, salon.map_lat, salon.map_lon)
        return

    # Booking flow
    if data == "menu:book":
        api.edit_message_text(
            chat_id,
            message_id,
            t(lang, "choose_service"),
            reply_markup=_services_markup(lang),
        )
        return

    if data.startswith("book:pick_mst:"):
        master_id = int(data.split(":")[2])
        payload = user_state.get_payload()
        payload["master_id"] = master_id
        user_state.set_payload(payload)
        user_state.save()
        api.edit_message_text(
            chat_id,
            message_id,
            t(lang, "choose_service"),
            reply_markup=_services_markup(lang),
        )
        return

    if data.startswith("book:svc:"):
        service_id = int(data.split(":")[2])
        payload = user_state.get_payload()
        payload["service_id"] = service_id
        user_state.set_payload(payload)
        user_state.save()

        if payload.get("master_id"):
            api.edit_message_text(
                chat_id,
                message_id,
                t(lang, "choose_date"),
                reply_markup=date_keyboard("book:date", lang),
            )
            return

        rows = []
        for mst in Master.objects.filter(is_active=True):
            name = mst.name_uz if lang == "uz" else mst.name_ru
            spec = mst.specialty_uz if lang == "uz" else mst.specialty_ru
            rows.append([{"text": f"{name} ({spec})", "callback_data": f"book:mst:{mst.id}"}])
        rows.append([{"text": t(lang, "btn_back"), "callback_data": "menu:book"}])
        api.edit_message_text(chat_id, message_id, t(lang, "choose_master"), reply_markup={"inline_keyboard": rows})
        return

    if data.startswith("book:mst:"):
        master_id = int(data.split(":")[2])
        payload = user_state.get_payload()
        payload["master_id"] = master_id
        user_state.set_payload(payload)
        user_state.save()
        api.edit_message_text(
            chat_id,
            message_id,
            t(lang, "choose_date"),
            reply_markup=date_keyboard("book:date", lang),
        )
        return

    if data.startswith("book:date:"):
        date_str = data.split(":")[2]
        target_date = datetime.date.fromisoformat(date_str)
        payload = user_state.get_payload()
        payload["date"] = date_str
        user_state.set_payload(payload)
        user_state.save()

        slots = get_available_slots(int(payload["master_id"]), target_date)
        human_date = target_date.strftime("%d.%m.%Y")
        if not slots:
            api.edit_message_text(
                chat_id,
                message_id,
                t(lang, "no_slots", date=human_date),
                reply_markup=date_keyboard("book:date", lang),
            )
            return

        rows: list[list[dict[str, str]]] = []
        row: list[dict[str, str]] = []
        for slot in slots:
            row.append({"text": slot, "callback_data": f"book:time:{slot}"})
            if len(row) == 3:
                rows.append(row)
                row = []
        if row:
            rows.append(row)
        rows.append([{"text": t(lang, "btn_back"), "callback_data": f"book:mst:{payload['master_id']}"}])
        api.edit_message_text(
            chat_id,
            message_id,
            t(lang, "choose_time", date=human_date),
            reply_markup={"inline_keyboard": rows},
        )
        return

    if data.startswith("book:time:"):
        time_str = data.split(":", 2)[2]
        payload = user_state.get_payload()
        payload["time"] = time_str
        user_state.state = "await_name"
        user_state.set_payload(payload)
        user_state.save()

        existing_client = ClientProfile.objects.filter(telegram_chat_id=chat_id).first()
        markup = None
        if existing_client and existing_client.name:
            markup = {
                "inline_keyboard": [
                    [{"text": t(lang, "use_saved_name", name=existing_client.name), "callback_data": "book:use_name"}]
                ]
            }
        api.edit_message_text(chat_id, message_id, t(lang, "enter_name"), reply_markup=markup)
        return

    if data == "book:use_name":
        existing_client = ClientProfile.objects.filter(telegram_chat_id=chat_id).first()
        if existing_client and existing_client.name:
            _prompt_phone_step(api, chat_id, lang, user_state, existing_client.name)
        else:
            api.send_message(chat_id, t(lang, "enter_name"))
        return

    # Client bookings: view, cancel, reschedule
    if data == "menu:my":
        _send_my_bookings(api, chat_id, lang, message_id=message_id)
        return

    if data.startswith("cancel:do:"):
        booking_id = int(data.split(":")[2])
        try:
            cancel_booking(booking_id, telegram_chat_id=chat_id)
            api.edit_message_text(chat_id, message_id, t(lang, "booking_cancelled"))
        except BookingError as exc:
            api.edit_message_text(chat_id, message_id, exc.for_lang(lang))
        return

    if data.startswith("resched:start:"):
        booking_id = int(data.split(":")[2])
        api.edit_message_text(
            chat_id,
            message_id,
            t(lang, "reschedule_date"),
            reply_markup=date_keyboard(f"resched:date:{booking_id}", lang),
        )
        return

    if data.startswith("resched:date:"):
        _, _, booking_id_raw, date_str = data.split(":")
        booking_id = int(booking_id_raw)
        booking = Booking.objects.filter(id=booking_id, telegram_chat_id=chat_id, status="confirmed").first()
        if booking is None:
            api.edit_message_text(chat_id, message_id, t(lang, "no_bookings"))
            return
        target_date = datetime.date.fromisoformat(date_str)
        slots = get_available_slots(booking.master_id, target_date, exclude_booking_id=booking.id)
        human_date = target_date.strftime("%d.%m.%Y")
        if not slots:
            api.edit_message_text(
                chat_id,
                message_id,
                t(lang, "no_slots", date=human_date),
                reply_markup=date_keyboard(f"resched:date:{booking_id}", lang),
            )
            return

        rows: list[list[dict[str, str]]] = []
        row: list[dict[str, str]] = []
        for slot in slots:
            row.append({"text": slot, "callback_data": f"resched:time:{booking_id}:{date_str}:{slot}"})
            if len(row) == 3:
                rows.append(row)
                row = []
        if row:
            rows.append(row)
        rows.append([{"text": t(lang, "btn_back"), "callback_data": "menu:my"}])
        api.edit_message_text(
            chat_id,
            message_id,
            t(lang, "choose_time", date=human_date),
            reply_markup={"inline_keyboard": rows},
        )
        return

    if data.startswith("resched:time:"):
        parts = data.split(":")
        booking_id = int(parts[2])
        date_str = parts[3]
        time_str = f"{parts[4]}:{parts[5]}"
        try:
            updated = reschedule_booking(
                booking_id,
                datetime.date.fromisoformat(date_str),
                time_str,
                telegram_chat_id=chat_id,
            )
            api.edit_message_text(
                chat_id,
                message_id,
                t(lang, "reschedule_done", date=updated.booking_date.strftime("%d.%m.%Y"), time=updated.time_label),
                reply_markup={"inline_keyboard": [[{"text": t(lang, "btn_home"), "callback_data": "menu:home"}]]},
            )
        except BookingError as exc:
            api.edit_message_text(chat_id, message_id, exc.for_lang(lang))
        return

    if data.startswith("admin:"):
        _handle_admin_callback(api, chat_id, message_id, data, user_state, lang)


def _admin_menu_keyboard(lang: str) -> dict[str, Any]:
    return {
        "inline_keyboard": [
            [{"text": t(lang, "admin_stats"), "callback_data": "admin:stats"}],
            [
                {"text": t(lang, "admin_today"), "callback_data": "admin:day:0"},
                {"text": t(lang, "admin_tomorrow"), "callback_data": "admin:day:1"},
            ],
            [
                {"text": t(lang, "admin_services"), "callback_data": "admin:services"},
                {"text": t(lang, "admin_schedule"), "callback_data": "admin:schedule"},
            ],
            [{"text": t(lang, "admin_reviews"), "callback_data": "admin:reviews"}],
            [{"text": t(lang, "btn_home"), "callback_data": "menu:home"}],
        ]
    }


def _handle_admin_callback(
    api: Any,
    chat_id: int,
    message_id: int,
    data: str,
    user_state: TelegramUserState,
    lang: str,
) -> None:
    if not is_admin(chat_id):
        api.edit_message_text(chat_id, message_id, t(lang, "admin_denied"))
        return

    if data == "admin:menu":
        user_state.state = "idle"
        user_state.save()
        api.edit_message_text(chat_id, message_id, t(lang, "admin_menu"), reply_markup=_admin_menu_keyboard(lang))
        return

    if data == "admin:stats":
        stats = get_dashboard_stats()
        today_rev = f"{stats['today_revenue']:,}".replace(",", " ")
        week_rev = f"{stats['week_revenue']:,}".replace(",", " ")
        msg = (
            "📊 <b>СВОДКА MAISON AURA</b>\n"
            "───────────────\n"
            f"📅 Записей сегодня: <b>{stats['today_count']}</b>\n"
            f"💰 Ожидаемая выручка сегодня: <b>{today_rev} сум</b>\n\n"
            f"📆 Записей на 7 дней: <b>{stats['week_count']}</b>\n"
            f"💎 Выручка за 7 дней: <b>{week_rev} сум</b>\n\n"
            f"👥 Гостей в CRM-базе: <b>{stats['total_clients']}</b>\n"
            f"📌 Активных броней впереди: <b>{stats['active_bookings']}</b>"
        )
        api.edit_message_text(
            chat_id,
            message_id,
            msg,
            reply_markup={"inline_keyboard": [[{"text": t(lang, "btn_back"), "callback_data": "admin:menu"}]]},
        )
        return

    if data.startswith("admin:day:"):
        offset = int(data.split(":")[2])
        target_date = timezone.localdate() + datetime.timedelta(days=offset)
        human_date = target_date.strftime("%d.%m.%Y")
        bookings = list(
            Booking.objects.select_related("service", "master")
            .filter(booking_date=target_date, status="confirmed")
            .order_by("booking_time")
        )
        if not bookings:
            api.edit_message_text(
                chat_id,
                message_id,
                t(lang, "admin_no_bookings", date=human_date),
                reply_markup=_admin_menu_keyboard(lang),
            )
            return

        lines = [f"📅 <b>Записи на {human_date}:</b>\n"]
        rows = []
        for b in bookings:
            src = "🤖" if b.source == "bot" else "🌐"
            code = b.booking_code or f"#{b.id}"
            lines.append(
                f"{src} <b>{b.time_label}</b> [{code}] — {b.client_name} (<code>{b.client_phone}</code>)\n"
                f"   {b.service.name_ru} • {b.master.name_ru}"
            )
            rows.append(
                [
                    {"text": f"✓ Завершить {b.time_label}", "callback_data": f"admin:complete:{b.id}:{offset}"},
                    {"text": f"✕ Отменить {b.time_label}", "callback_data": f"admin:cancel:{b.id}:{offset}"},
                ]
            )
        rows.append([{"text": t(lang, "btn_back"), "callback_data": "admin:menu"}])
        api.edit_message_text(chat_id, message_id, "\n".join(lines), reply_markup={"inline_keyboard": rows})
        return

    if data.startswith("admin:complete:"):
        _, _, booking_id_raw, offset_raw = data.split(":")
        try:
            complete_booking(int(booking_id_raw))
        except BookingError:
            pass
        _handle_admin_callback(api, chat_id, message_id, f"admin:day:{offset_raw}", user_state, lang)
        return

    if data.startswith("admin:cancel:"):
        _, _, booking_id_raw, offset_raw = data.split(":")
        try:
            cancel_booking(int(booking_id_raw))
        except BookingError:
            pass
        _handle_admin_callback(api, chat_id, message_id, f"admin:day:{offset_raw}", user_state, lang)
        return

    if data == "admin:services":
        rows = []
        for svc in Service.objects.all():
            status_icon = "✅" if svc.is_active else "🚫"
            rows.append(
                [
                    {"text": f"{status_icon} {svc.name_ru} ({svc.price})", "callback_data": f"admin:svc_price:{svc.id}"},
                    {"text": "Вкл/Выкл", "callback_data": f"admin:svc_toggle:{svc.id}"},
                ]
            )
        rows.append([{"text": "➕ Добавить услугу", "callback_data": "admin:svc_add"}])
        rows.append([{"text": t(lang, "btn_back"), "callback_data": "admin:menu"}])
        api.edit_message_text(
            chat_id,
            message_id,
            "✂️ Нажмите на услугу, чтобы изменить цену, или Вкл/Выкл:",
            reply_markup={"inline_keyboard": rows},
        )
        return

    if data.startswith("admin:svc_toggle:"):
        svc = Service.objects.filter(id=int(data.split(":")[2])).first()
        if svc:
            svc.is_active = not svc.is_active
            svc.save(update_fields=["is_active"])
        _handle_admin_callback(api, chat_id, message_id, "admin:services", user_state, lang)
        return

    if data.startswith("admin:svc_price:"):
        svc_id = int(data.split(":")[2])
        user_state.state = "admin_edit_price"
        user_state.set_payload({"edit_service_id": svc_id})
        user_state.save()
        api.edit_message_text(chat_id, message_id, "Введите новую цену числом (например: <code>150000</code>):")
        return

    if data == "admin:svc_add":
        user_state.state = "admin_add_service"
        user_state.save()
        api.edit_message_text(
            chat_id,
            message_id,
            "Отправьте новую услугу в формате:\n<code>Название RU | Название UZ | Цена</code>",
        )
        return

    if data == "admin:schedule":
        salon = get_salon_profile()
        open_label = "🟢 Приём записей открыт" if salon.is_open_today else "🔴 Приём записей закрыт"
        rows = [
            [{"text": open_label, "callback_data": "admin:toggle_open"}],
            [{"text": f"🕒 Часы: {salon.open_time.strftime('%H:%M')}-{salon.close_time.strftime('%H:%M')} (изменить)", "callback_data": "admin:hours"}],
        ]
        for mst in Master.objects.all():
            icon = "✅" if mst.is_active else "🚫"
            rows.append([{"text": f"{icon} Мастер: {mst.name_ru}", "callback_data": f"admin:mst_toggle:{mst.id}"}])
        rows.append([{"text": t(lang, "btn_back"), "callback_data": "admin:menu"}])
        api.edit_message_text(chat_id, message_id, "🕒 <b>Управление расписанием:</b>", reply_markup={"inline_keyboard": rows})
        return

    if data == "admin:toggle_open":
        salon = get_salon_profile()
        salon.is_open_today = not salon.is_open_today
        salon.save(update_fields=["is_open_today"])
        _handle_admin_callback(api, chat_id, message_id, "admin:schedule", user_state, lang)
        return

    if data == "admin:hours":
        user_state.state = "admin_edit_hours"
        user_state.save()
        api.edit_message_text(chat_id, message_id, "Введите новые часы работы (пример: <code>09:00-21:00</code>):")
        return

    if data.startswith("admin:mst_toggle:"):
        mst = Master.objects.filter(id=int(data.split(":")[2])).first()
        if mst:
            mst.is_active = not mst.is_active
            mst.save(update_fields=["is_active"])
        _handle_admin_callback(api, chat_id, message_id, "admin:schedule", user_state, lang)
        return

    if data == "admin:reviews":
        reviews = list(Review.objects.order_by("-created_at")[:8])
        if not reviews:
            api.edit_message_text(
                chat_id,
                message_id,
                "Отзывов пока нет.",
                reply_markup={"inline_keyboard": [[{"text": t(lang, "btn_back"), "callback_data": "admin:menu"}]]},
            )
            return
        lines = ["💬 <b>Модерация отзывов:</b>\n"]
        rows = []
        for rv in reviews:
            icon = "🟢" if rv.is_published else "⏳"
            lines.append(f"{icon} <b>{rv.author_name}</b> ({rv.rating}★): {rv.text_ru[:70]}...")
            rows.append(
                [
                    {
                        "text": f"{'Скрыть' if rv.is_published else 'Опубликовать'}: {rv.author_name}",
                        "callback_data": f"admin:rv_toggle:{rv.id}",
                    }
                ]
            )
        rows.append([{"text": t(lang, "btn_back"), "callback_data": "admin:menu"}])
        api.edit_message_text(chat_id, message_id, "\n".join(lines), reply_markup={"inline_keyboard": rows})
        return

    if data.startswith("admin:rv_toggle:"):
        rv = Review.objects.filter(id=int(data.split(":")[2])).first()
        if rv:
            rv.is_published = not rv.is_published
            rv.save(update_fields=["is_published"])
        _handle_admin_callback(api, chat_id, message_id, "admin:reviews", user_state, lang)
