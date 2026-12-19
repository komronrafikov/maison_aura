"""Automated tests for MAISON AURA website, CRM database, Telegram bot, and reminders."""

import datetime
import json

from django.test import Client, TestCase, override_settings
from django.utils import timezone

from booking.models import (
    Booking,
    ClientProfile,
    Master,
    Review,
    SalonProfile,
    Service,
    TelegramUserState,
)
from booking.services import (
    BookingError,
    complete_booking,
    create_booking,
    get_available_slots,
)
from bot.handlers import handle_update
from bot.reminders import process_due_reminders


class FakeTelegramAPI:
    """In-memory stub for TelegramClient."""

    def __init__(self) -> None:
        self.sent: list[dict] = []
        self.edited: list[dict] = []
        self.answered: list[str] = []
        self.locations: list[dict] = []

    def send_message(self, chat_id: int, text: str, reply_markup=None) -> dict:
        self.sent.append({"chat_id": chat_id, "text": text, "reply_markup": reply_markup})
        return {"ok": True, "result": {"message_id": len(self.sent) + 100}}

    def edit_message_text(self, chat_id: int, message_id: int, text: str, reply_markup=None) -> dict:
        self.edited.append(
            {"chat_id": chat_id, "message_id": message_id, "text": text, "reply_markup": reply_markup}
        )
        return {"ok": True}

    def send_location(self, chat_id: int, latitude: float, longitude: float) -> dict:
        self.locations.append({"chat_id": chat_id, "lat": latitude, "lon": longitude})
        return {"ok": True}

    def answer_callback_query(self, callback_query_id: str, text: str = "") -> None:
        self.answered.append(callback_query_id)


class SalonPlatformTests(TestCase):
    def setUp(self) -> None:
        self.profile = SalonProfile.objects.create(
            name="MAISON AURA",
            open_time=datetime.time(9, 0),
            close_time=datetime.time(21, 0),
            slot_step_minutes=60,
            bonus_percent=5,
        )
        self.service = Service.objects.create(
            name_ru="Мужская стрижка",
            name_uz="Erkaklar soch turmagi",
            price=150000,
            duration_minutes=45,
            is_featured=True,
        )
        self.master = Master.objects.create(
            name_ru="Азиз Каримов",
            name_uz="Aziz Karimov",
            specialty_ru="Art-барбер",
            specialty_uz="Art-barber",
        )
        self.tomorrow = timezone.localdate() + datetime.timedelta(days=1)
        self.client = Client()

    def test_website_renders_bilingual_and_admin_requires_login(self) -> None:
        resp_ru = self.client.get("/?lang=ru")
        self.assertEqual(resp_ru.status_code, 200)
        self.assertContains(resp_ru, "MAISON AURA")
        self.assertContains(resp_ru, "Мужская стрижка")
        self.assertEqual(Review.objects.filter(is_published=True).count(), 0)

        resp_uz = self.client.get("/?lang=uz")
        self.assertEqual(resp_uz.status_code, 200)
        self.assertContains(resp_uz, "Erkaklar soch turmagi")

        admin_resp = self.client.get("/admin/")
        self.assertEqual(admin_resp.status_code, 302)
        self.assertIn("/admin/login/", admin_resp.url)

    def test_double_booking_prevented_and_lookup_cancel_works(self) -> None:
        # 1. Book via web API with comment
        resp = self.client.post(
            "/api/book/",
            data=json.dumps(
                {
                    "service_id": self.service.id,
                    "master_id": self.master.id,
                    "date": self.tomorrow.isoformat(),
                    "time": "12:00",
                    "name": "Сардор",
                    "phone": "+998 90 111 22 33",
                    "comment": "Тихий визит",
                    "language": "ru",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 201)
        data = resp.json()["booking"]
        self.assertTrue(data["code"].startswith("AUR-"))

        # ClientProfile CRM created automatically
        crm = ClientProfile.objects.get(phone="+998 90 111 22 33")
        self.assertEqual(crm.name, "Сардор")

        # Lookup by booking code + phone tail
        lookup_resp = self.client.get(f"/api/booking-status/?code={data['code']}&phone=2233")
        self.assertEqual(lookup_resp.status_code, 200)
        self.assertEqual(lookup_resp.json()["booking"]["status"], "confirmed")

        # Slot 12:00 is removed from available slots
        slots_resp = self.client.get(
            f"/api/slots/?master_id={self.master.id}&date={self.tomorrow.isoformat()}"
        )
        self.assertEqual(slots_resp.status_code, 200)
        self.assertNotIn("12:00", slots_resp.json()["slots"])

        # 2. Second booking on exact same slot via web fails with 409
        dup_resp = self.client.post(
            "/api/book/",
            data=json.dumps(
                {
                    "service_id": self.service.id,
                    "master_id": self.master.id,
                    "date": self.tomorrow.isoformat(),
                    "time": "12:00",
                    "name": "Олим",
                    "phone": "+998 90 999 88 77",
                    "language": "uz",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(dup_resp.status_code, 409)

        # 3. Same slot via shared bot service also raises BookingError
        with self.assertRaises(BookingError):
            create_booking(
                service_id=self.service.id,
                master_id=self.master.id,
                booking_date=self.tomorrow,
                time_str="12:00",
                client_name="Али",
                client_phone="+998901234567",
                source="bot",
                telegram_chat_id=555,
            )

        # 4. Cancel via website lookup API
        cancel_resp = self.client.post(
            "/api/booking-cancel/",
            data=json.dumps({"code": data["code"], "phone": "2233", "language": "ru"}),
            content_type="application/json",
        )
        self.assertEqual(cancel_resp.status_code, 200)
        self.assertEqual(Booking.objects.get(id=data["id"]).status, "cancelled")

    def test_loyalty_points_awarded_on_complete_and_review_submission(self) -> None:
        booking = create_booking(
            service_id=self.service.id,
            master_id=self.master.id,
            booking_date=self.tomorrow,
            time_str="15:00",
            client_name="Тимур",
            client_phone="+998 90 555 66 77",
            source="web",
        )
        completed = complete_booking(booking.id)
        self.assertEqual(completed.status, "completed")
        self.assertTrue(completed.bonus_awarded)
        completed.client.refresh_from_db()
        self.assertEqual(completed.client.visits_count, 1)
        self.assertEqual(completed.client.bonus_points, 7500)  # 5% of 150,000

        # Review submission creates unpublished review for moderation
        rev_resp = self.client.post(
            "/api/review/",
            data=json.dumps(
                {
                    "author_name": "Тимур",
                    "rating": 5,
                    "service_label": "Мужская стрижка",
                    "text": "Безупречный сервис и атмосфера!",
                    "language": "ru",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(rev_resp.status_code, 201)
        review = Review.objects.get(author_name="Тимур")
        self.assertFalse(review.is_published)

    def test_bot_client_booking_reschedule_cancel_and_loyalty(self) -> None:
        api = FakeTelegramAPI()
        chat_id = 10001

        # /start -> language selection -> choose Uzbek
        handle_update(api, {"message": {"chat": {"id": chat_id}, "text": "/start"}})
        handle_update(
            api,
            {
                "callback_query": {
                    "id": "q1",
                    "data": "lang:uz",
                    "message": {"chat": {"id": chat_id}, "message_id": 10},
                }
            },
        )
        self.assertEqual(TelegramUserState.objects.get(chat_id=chat_id).language, "uz")

        # Booking steps: service -> master -> date -> time -> name -> phone
        for idx, cb in enumerate(
            [
                "menu:book",
                f"book:svc:{self.service.id}",
                f"book:mst:{self.master.id}",
                f"book:date:{self.tomorrow.isoformat()}",
                "book:time:14:00",
            ],
            start=2,
        ):
            handle_update(
                api,
                {
                    "callback_query": {
                        "id": f"q{idx}",
                        "data": cb,
                        "message": {"chat": {"id": chat_id}, "message_id": 10},
                    }
                },
            )

        handle_update(api, {"message": {"chat": {"id": chat_id}, "text": "Dilshod"}})
        handle_update(api, {"message": {"chat": {"id": chat_id}, "text": "+998 91 555 44 33"}})

        booking = Booking.objects.get(telegram_chat_id=chat_id)
        self.assertEqual(booking.source, "bot")
        self.assertEqual(booking.language, "uz")
        self.assertEqual(booking.time_label, "14:00")
        self.assertEqual(booking.status, "confirmed")
        self.assertTrue(booking.booking_code.startswith("AUR-"))

        # Check loyalty card & map location in bot
        handle_update(
            api,
            {"callback_query": {"id": "q_loy", "data": "menu:loyalty", "message": {"chat": {"id": chat_id}, "message_id": 10}}},
        )
        self.assertIn("Dilshod", api.edited[-1]["text"])

        handle_update(
            api,
            {"callback_query": {"id": "q_map", "data": "menu:map", "message": {"chat": {"id": chat_id}, "message_id": 10}}},
        )
        self.assertEqual(len(api.locations), 1)

        # Reschedule to 16:00
        handle_update(
            api,
            {
                "callback_query": {
                    "id": "q_res",
                    "data": f"resched:time:{booking.id}:{self.tomorrow.isoformat()}:16:00",
                    "message": {"chat": {"id": chat_id}, "message_id": 11},
                }
            },
        )
        booking.refresh_from_db()
        self.assertEqual(booking.time_label, "16:00")
        self.assertIn("14:00", get_available_slots(self.master.id, self.tomorrow))

        # Cancel booking
        handle_update(
            api,
            {
                "callback_query": {
                    "id": "q_can",
                    "data": f"cancel:do:{booking.id}",
                    "message": {"chat": {"id": chat_id}, "message_id": 12},
                }
            },
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, "cancelled")

    @override_settings(TELEGRAM_ADMIN_IDS=[999001])
    def test_bot_admin_permissions_stats_and_price_edit(self) -> None:
        api = FakeTelegramAPI()

        # Non-admin denied
        handle_update(api, {"message": {"chat": {"id": 12345}, "text": "/admin"}})
        self.assertIn("нет прав", api.sent[-1]["text"])

        # Admin stats dashboard
        handle_update(
            api,
            {
                "callback_query": {
                    "id": "qa_stats",
                    "data": "admin:stats",
                    "message": {"chat": {"id": 999001}, "message_id": 19},
                }
            },
        )
        self.assertIn("СВОДКА MAISON AURA", api.edited[-1]["text"])

        # Admin edits service price
        handle_update(
            api,
            {
                "callback_query": {
                    "id": "qa1",
                    "data": f"admin:svc_price:{self.service.id}",
                    "message": {"chat": {"id": 999001}, "message_id": 20},
                }
            },
        )
        handle_update(api, {"message": {"chat": {"id": 999001}, "text": "140000"}})
        self.service.refresh_from_db()
        self.assertEqual(self.service.price, 140000)

    def test_two_hour_reminder_sent_once(self) -> None:
        api = FakeTelegramAPI()
        tz = timezone.get_current_timezone()
        now_dt = timezone.make_aware(datetime.datetime.combine(self.tomorrow, datetime.time(10, 0)), tz)

        soon_booking = Booking.objects.create(
            service=self.service,
            master=self.master,
            booking_date=self.tomorrow,
            booking_time=datetime.time(11, 30),
            client_name="Азиза",
            client_phone="+998901234567",
            source="bot",
            telegram_chat_id=777001,
            language="ru",
            status="confirmed",
            price_snapshot=self.service.price,
        )
        later_booking = Booking.objects.create(
            service=self.service,
            master=self.master,
            booking_date=self.tomorrow,
            booking_time=datetime.time(15, 0),
            client_name="Малика",
            client_phone="+998907654321",
            source="bot",
            telegram_chat_id=777002,
            language="uz",
            status="confirmed",
            price_snapshot=self.service.price,
        )

        sent_first = process_due_reminders(api, now_dt=now_dt)
        self.assertEqual(sent_first, 1)
        soon_booking.refresh_from_db()
        later_booking.refresh_from_db()
        self.assertTrue(soon_booking.reminder_sent)
        self.assertFalse(later_booking.reminder_sent)

        sent_second = process_due_reminders(api, now_dt=now_dt)
        self.assertEqual(sent_second, 0)
