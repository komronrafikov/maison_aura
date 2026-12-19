"""Database models shared by the MAISON AURA website, CRM, and Telegram bot."""

import datetime
import json
import secrets
import string

from django.db import models
from django.db.models import Q


def _generate_booking_code() -> str:
    """Generate a concise luxury brand booking code like AUR-4829."""
    digits = "".join(secrets.choice(string.digits) for _ in range(4))
    suffix = secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ")
    return f"AUR-{digits}{suffix}"


class SalonProfile(models.Model):
    """Editable brand identity, salon schedule, contacts, and loyalty settings."""

    name = models.CharField("Название бренда", max_length=120, default="MAISON AURA")
    subtitle_ru = models.CharField(
        "Подзаголовок бренда (RU)",
        max_length=160,
        default="Дом стиля, груминга и эстетики",
    )
    subtitle_uz = models.CharField(
        "Подзаголовок бренда (UZ)",
        max_length=160,
        default="Uslub, parvarish va estetika uyi",
    )
    tagline_ru = models.CharField(
        "Слоган (RU)",
        max_length=220,
        default="Архитектура стрижки, авторский колоризм и камерная атмосфера",
    )
    tagline_uz = models.CharField(
        "Слоган (UZ)",
        max_length=220,
        default="Soch arxitekturasi, mualliflik koloristikasi va sokin muhit",
    )
    story_ru = models.TextField(
        "Философия бренда (RU)",
        default=(
            "MAISON AURA — пространство в центре Ташкента, где классическая школа барберинга "
            "встречается с современной эстетикой ухода. Мы работаем на премиальной косметике "
            "Davines и Balmain Hair, соблюдаем безупречную стерильность и ценим ваше время."
        ),
    )
    story_uz = models.TextField(
        "Философия бренда (UZ)",
        default=(
            "MAISON AURA — Toshkent markazidagi zamonaviy parvarish va klassik barbering maktabi "
            "uyg'unlashgan makon. Biz Davines va Balmain Hair premium kosmetikasidan foydalanamiz, "
            "tozalik va vaqtingizni qadrlaymiz."
        ),
    )
    city_address_ru = models.CharField(
        "Город и адрес (RU)",
        max_length=255,
        default="г. Ташкент, ул. Амира Темура, 45",
    )
    city_address_uz = models.CharField(
        "Город и адрес (UZ)",
        max_length=255,
        default="Toshkent sh., Amir Temur ko'chasi, 45",
    )
    phone = models.CharField("Телефон", max_length=40, default="+998 90 123 45 67")
    email = models.CharField("Email бренда", max_length=120, default="concierge@maisonaura.uz")
    work_hours_ru = models.CharField(
        "Часы работы текст (RU)",
        max_length=120,
        default="Ежедневно 09:00–21:00",
    )
    work_hours_uz = models.CharField(
        "Часы работы текст (UZ)",
        max_length=120,
        default="Har kuni 09:00–21:00",
    )
    open_time = models.TimeField("Начало работы", default=datetime.time(9, 0))
    close_time = models.TimeField("Конец работы", default=datetime.time(21, 0))
    slot_step_minutes = models.PositiveIntegerField(
        "Шаг записи (минут)",
        default=60,
        help_text="Например: 30, 45 или 60 минут",
    )
    currency_ru = models.CharField("Валюта (RU)", max_length=20, default="сум")
    currency_uz = models.CharField("Валюта (UZ)", max_length=20, default="so'm")
    telegram_url = models.CharField(
        "Ссылка на Telegram",
        max_length=255,
        default="https://t.me/maison_aura_uz",
    )
    instagram_url = models.CharField(
        "Ссылка на Instagram",
        max_length=255,
        default="https://instagram.com/maison_aura_uz",
    )
    bot_username = models.CharField(
        "Username Telegram-бота (без @)",
        max_length=100,
        blank=True,
        default="",
        help_text="Например: maison_aura_bot (используется для кнопки перехода в бот с сайта)",
    )
    map_lat = models.FloatField("Широта на карте", default=41.3111)
    map_lon = models.FloatField("Долгота на карте", default=69.2797)
    years_experience = models.PositiveSmallIntegerField("Лет на рынке", default=7)
    rating_score = models.CharField("Рейтинг салона", max_length=10, default="4.9")
    guests_count_label = models.CharField("Довольных гостей", max_length=30, default="4 800+")
    bonus_percent = models.PositiveSmallIntegerField(
        "Кэшбэк баллами (%)",
        default=5,
        help_text="Процент от стоимости услуги, начисляемый гостю после завершения визита",
    )
    is_open_today = models.BooleanField("Салон принимает записи", default=True)

    class Meta:
        verbose_name = "Настройки бренда и салона"
        verbose_name_plural = "Настройки бренда и салона"

    def __str__(self) -> str:
        return self.name


class Service(models.Model):
    """Salon service with bilingual names, badges, and pricing."""

    CATEGORY_CHOICES = [
        ("men", "Мужской зал / Erkaklar zali"),
        ("women", "Женский зал / Ayollar zali"),
        ("color", "Окрашивание / Bo'yash"),
        ("care", "Уход и ритуалы / Parvarish"),
    ]

    name_ru = models.CharField("Название (RU)", max_length=120)
    name_uz = models.CharField("Название (UZ)", max_length=120)
    description_ru = models.CharField("Короткое описание (RU)", max_length=255, blank=True)
    description_uz = models.CharField("Короткое описание (UZ)", max_length=255, blank=True)
    badge_ru = models.CharField("Бейдж (RU)", max_length=40, blank=True, default="")
    badge_uz = models.CharField("Бейдж (UZ)", max_length=40, blank=True, default="")
    category = models.CharField("Категория", max_length=20, choices=CATEGORY_CHOICES, default="men")
    price = models.PositiveIntegerField("Цена")
    duration_minutes = models.PositiveIntegerField("Длительность (мин)", default=45)
    is_featured = models.BooleanField("Фирменная услуга", default=False)
    sort_order = models.PositiveIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Активна", default=True)

    class Meta:
        verbose_name = "Услуга"
        verbose_name_plural = "Услуги и цены"
        ordering = ["sort_order", "id"]

    def __str__(self) -> str:
        return f"{self.name_ru} — {self.price:,}".replace(",", " ")

    def formatted_price(self, currency: str = "сум") -> str:
        return f"{self.price:,}".replace(",", " ") + f" {currency}"


class Master(models.Model):
    """Salon specialist / artisan."""

    name_ru = models.CharField("Имя (RU)", max_length=120)
    name_uz = models.CharField("Имя (UZ)", max_length=120)
    specialty_ru = models.CharField("Специализация (RU)", max_length=160)
    specialty_uz = models.CharField("Специализация (UZ)", max_length=160)
    bio_ru = models.TextField("О мастере (RU)", blank=True)
    bio_uz = models.TextField("О мастере (UZ)", blank=True)
    experience_years = models.PositiveSmallIntegerField("Опыт (лет)", default=5)
    rating = models.CharField("Рейтинг", max_length=10, default="5.0")
    instagram_handle = models.CharField("Instagram", max_length=80, blank=True, default="")
    photo = models.FileField("Фото мастера", upload_to="masters/", blank=True)
    work_start = models.TimeField("Начало смены", null=True, blank=True)
    work_end = models.TimeField("Конец смены", null=True, blank=True)
    sort_order = models.PositiveIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Работает", default=True)

    class Meta:
        verbose_name = "Мастер"
        verbose_name_plural = "Мастера"
        ordering = ["sort_order", "id"]

    def __str__(self) -> str:
        return f"{self.name_ru} ({self.specialty_ru})"

    @property
    def initials(self) -> str:
        parts = [p[0].upper() for p in self.name_ru.split() if p]
        return "".join(parts[:2]) or "M"


class MasterDayOff(models.Model):
    """Specific non-working date for a master."""

    master = models.ForeignKey(Master, on_delete=models.CASCADE, related_name="days_off", verbose_name="Мастер")
    date = models.DateField("Дата выходного")
    reason = models.CharField("Причина", max_length=160, blank=True)

    class Meta:
        verbose_name = "Выходной мастера"
        verbose_name_plural = "Выходные мастеров"
        unique_together = ("master", "date")
        ordering = ["-date"]

    def __str__(self) -> str:
        return f"{self.master.name_ru} — {self.date}"


class GalleryItem(models.Model):
    """Brand lookbook item with uploaded photo or curated brand asset fallback."""

    title_ru = models.CharField("Название образа (RU)", max_length=120)
    title_uz = models.CharField("Название образа (UZ)", max_length=120)
    category_ru = models.CharField("Категория (RU)", max_length=60, default="Стрижка")
    category_uz = models.CharField("Категория (UZ)", max_length=60, default="Soch turmagi")
    description_ru = models.CharField("Описание (RU)", max_length=255, blank=True, default="")
    description_uz = models.CharField("Описание (UZ)", max_length=255, blank=True, default="")
    image = models.FileField("Фотография работы (загрузка)", upload_to="gallery/", blank=True)
    static_image = models.CharField("Встроенное фото бренда (static)", max_length=255, blank=True, default="")
    sort_order = models.PositiveIntegerField("Порядок", default=0)
    is_active = models.BooleanField("Показывать", default=True)

    class Meta:
        verbose_name = "Работа в лукбуке"
        verbose_name_plural = "Лукбук и галерея"
        ordering = ["sort_order", "id"]

    def __str__(self) -> str:
        return self.title_ru


class Review(models.Model):
    """Client review with moderation toggle."""

    author_name = models.CharField("Имя клиента", max_length=100)
    service_label = models.CharField("Услуга / Мастер", max_length=120, blank=True, default="")
    text_ru = models.TextField("Отзыв (RU)")
    text_uz = models.TextField("Отзыв (UZ)", blank=True)
    rating = models.PositiveSmallIntegerField("Оценка (1–5)", default=5)
    source_label = models.CharField("Источник", max_length=40, default="Сайт")
    is_published = models.BooleanField("Опубликован на сайте", default=False)
    created_at = models.DateTimeField("Дата", auto_now_add=True)

    class Meta:
        verbose_name = "Отзыв"
        verbose_name_plural = "Отзывы клиентов"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.author_name} ({self.rating}/5)"


class ClientProfile(models.Model):
    """Brand CRM & loyalty card shared across website and Telegram bot."""

    name = models.CharField("Имя гостя", max_length=120)
    phone = models.CharField("Телефон", max_length=40, db_index=True)
    telegram_chat_id = models.BigIntegerField("Telegram Chat ID", null=True, blank=True, unique=True)
    telegram_username = models.CharField("Telegram @username", max_length=80, blank=True, default="")
    language = models.CharField("Язык", max_length=2, default="ru")
    visits_count = models.PositiveIntegerField("Завершённых визитов", default=0)
    bonus_points = models.PositiveIntegerField("Бонусные баллы", default=0)
    notes = models.TextField("Заметки мастера / предпочтения", blank=True, default="")
    created_at = models.DateTimeField("Первый визит", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        verbose_name = "Гость (CRM)"
        verbose_name_plural = "База гостей (CRM)"
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.phone}) — {self.tier}"

    @property
    def tier(self) -> str:
        if self.visits_count >= 10:
            return "Gold"
        if self.visits_count >= 3:
            return "Silver"
        return "Classic"


class Booking(models.Model):
    """Client appointment shared across website and Telegram bot."""

    SOURCE_CHOICES = [
        ("web", "Сайт"),
        ("bot", "Telegram-бот"),
    ]
    STATUS_CHOICES = [
        ("confirmed", "Подтверждена"),
        ("cancelled", "Отменена"),
        ("completed", "Завершена"),
    ]

    booking_code = models.CharField(
        "Код записи",
        max_length=16,
        unique=True,
        db_index=True,
        null=True,
        blank=True,
    )
    client = models.ForeignKey(
        ClientProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="bookings",
        verbose_name="Профиль гостя",
    )
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="bookings", verbose_name="Услуга")
    master = models.ForeignKey(Master, on_delete=models.PROTECT, related_name="bookings", verbose_name="Мастер")
    booking_date = models.DateField("Дата визита")
    booking_time = models.TimeField("Время визита")
    client_name = models.CharField("Имя клиента", max_length=120)
    client_phone = models.CharField("Телефон клиента", max_length=40)
    comment = models.CharField("Пожелание к визиту", max_length=300, blank=True, default="")
    source = models.CharField("Источник", max_length=10, choices=SOURCE_CHOICES, default="web")
    telegram_chat_id = models.BigIntegerField("Telegram Chat ID", null=True, blank=True, db_index=True)
    language = models.CharField("Язык", max_length=2, default="ru")
    status = models.CharField("Статус", max_length=16, choices=STATUS_CHOICES, default="confirmed", db_index=True)
    reminder_sent = models.BooleanField("Напоминание отправлено", default=False)
    bonus_awarded = models.BooleanField("Баллы начислены", default=False)
    price_snapshot = models.PositiveIntegerField("Цена на момент записи", default=0)
    created_at = models.DateTimeField("Создана", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлена", auto_now=True)

    class Meta:
        verbose_name = "Запись"
        verbose_name_plural = "Записи клиентов"
        ordering = ["booking_date", "booking_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["master", "booking_date", "booking_time"],
                condition=Q(status="confirmed"),
                name="unique_confirmed_master_slot",
            )
        ]

    def save(self, *args, **kwargs) -> None:
        if not self.booking_code:
            for _ in range(8):
                candidate = _generate_booking_code()
                if not Booking.objects.filter(booking_code=candidate).exists():
                    self.booking_code = candidate
                    break
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        code = f"[{self.booking_code}] " if self.booking_code else ""
        return f"{code}{self.booking_date} {self.booking_time.strftime('%H:%M')} — {self.client_name}"

    @property
    def time_label(self) -> str:
        return self.booking_time.strftime("%H:%M")


class TelegramUserState(models.Model):
    """Persists Telegram bot language and multi-step booking state."""

    chat_id = models.BigIntegerField("Telegram Chat ID", unique=True)
    language = models.CharField("Язык", max_length=2, default="ru")
    state = models.CharField("Текущий шаг", max_length=64, default="idle")
    payload_json = models.TextField("Данные шага", default="{}")
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        verbose_name = "Состояние пользователя бота"
        verbose_name_plural = "Пользователи бота"

    def __str__(self) -> str:
        return f"{self.chat_id} ({self.language}, {self.state})"

    def get_payload(self) -> dict:
        try:
            data = json.loads(self.payload_json or "{}")
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            return {}

    def set_payload(self, data: dict) -> None:
        self.payload_json = json.dumps(data, ensure_ascii=False)
