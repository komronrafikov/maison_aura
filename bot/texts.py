"""Bilingual RU/UZ luxury brand strings for the MAISON AURA Telegram concierge."""

TEXTS = {
    "ru": {
        "choose_lang": (
            "✦ <b>MAISON AURA</b> ✦\n"
            "<i>Дом стиля, груминга и эстетики</i>\n\n"
            "Выберите язык общения / Muloqot tilini tanlang:"
        ),
        "welcome": (
            "✦ <b>{salon}</b> ✦\n"
            "<i>{subtitle}</i>\n"
            "───────────────\n"
            "Персональный цифровой консьерж.\n"
            "Онлайн-бронирование, перенос визита и ваша карта гостя — в одном месте."
        ),
        "btn_book": "✦ Записаться на визит",
        "btn_my_bookings": "📋 Мои записи",
        "btn_loyalty": "💎 Карта гостя",
        "btn_services": "💈 Прайс-лист",
        "btn_masters": "👥 Мастера",
        "btn_contacts": "📍 Адрес и контакты",
        "btn_send_map": "🗺 Показать точку на карте",
        "btn_lang": "🌐 RU / UZ",
        "btn_admin": "⚙️ Панель бренда (Admin)",
        "btn_back": "← Назад",
        "btn_home": "🏠 Главное меню",
        "btn_cancel_flow": "✖️ Отмена",
        "choose_service": "✦ <b>Шаг 1 из 4 • Выбор услуги</b>\nВыберите процедуру из меню дома:",
        "choose_master": "✦ <b>Шаг 2 из 4 • Выбор мастера</b>\nВыберите специалиста:",
        "choose_date": "✦ <b>Шаг 3 из 4 • Дата визита</b>\nВыберите удобный день:",
        "choose_time": "✦ <b>Шаг 4 из 4 • Свободные окна</b>\nДоступное время на <b>{date}</b>:",
        "no_slots": "На <b>{date}</b> свободных окон не осталось. Выберите другой день:",
        "enter_name": "✦ <b>Контактные данные</b>\nВведите ваше имя (как к вам обращаться):",
        "use_saved_name": "Продолжить как {name}",
        "enter_phone": (
            "Укажите контактный номер телефона (например, <code>+998 90 123 45 67</code>) "
            "или нажмите кнопку ниже:"
        ),
        "share_phone_btn": "📱 Отправить мой номер",
        "booking_confirmed": (
            "✦ <b>БРОНЬ ПОДТВЕРЖДЕНА</b> ✦\n"
            "───────────────\n"
            "🔖 Код визита: <code>{code}</code>\n"
            "✂️ Услуга: <b>{service}</b>\n"
            "💈 Мастер: <b>{master}</b>\n"
            "📅 Дата и время: <b>{date} в {time}</b>\n"
            "💎 Стоимость: {price}\n"
            "📍 Адрес: {address}\n"
            "───────────────\n"
            "За 2 часа до визита консьерж напомнит вам о записи."
        ),
        "no_bookings": "У вас пока нет активных предстоящих записей.",
        "your_bookings": "✦ <b>Ваши активные брони</b>\nВы можете перенести время или отменить визит:",
        "booking_card": (
            "🔖 <b>{code}</b>\n"
            "📅 <b>{date} в {time}</b>\n"
            "✂️ {service}\n"
            "💈 {master}"
        ),
        "btn_reschedule": "↻ Перенести",
        "btn_cancel_booking": "✕ Отменить",
        "booking_cancelled": "✕ Бронь отменена. Будем рады видеть вас в другой день.",
        "reschedule_date": "↻ <b>Перенос визита</b>\nВыберите новую дату:",
        "reschedule_done": "✅ Визит перенесён на <b>{date} в {time}</b>.",
        "services_header": "✦ <b>ПРАЙС-ЛИСТ MAISON AURA</b> ✦\n\n",
        "masters_header": "✦ <b>АРТИЗАНЫ И МАСТЕРА</b> ✦\n\n",
        "loyalty_card": (
            "💎 <b>КАРТА ГОСТЯ {salon}</b>\n"
            "───────────────\n"
            "👤 Гость: <b>{name}</b>\n"
            "🏅 Статус: <b>{tier}</b>\n"
            "✨ Бонусный баланс: <b>{points}</b>\n"
            "✂️ Завершённых визитов: <b>{visits}</b>\n"
            "───────────────\n"
            "После каждого завершённого визита начисляется <b>{bonus_pct}%</b> баллами."
        ),
        "loyalty_empty": (
            "💎 <b>КАРТА ГОСТЯ {salon}</b>\n\n"
            "Ваша карта активируется автоматически после первой записи и первого визита в салон."
        ),
        "contacts_text": (
            "✦ <b>{salon}</b> ✦\n"
            "───────────────\n"
            "📍 Адрес: {address}\n"
            "🕒 Часы работы: {hours}\n"
            "📞 Телефон: <code>{phone}</code>\n"
            "✉️ Email: {email}\n\n"
            "Telegram: {telegram}\n"
            "Instagram: {instagram}"
        ),
        "reminder_msg": (
            "⏰ <b>Напоминание о визите в MAISON AURA</b>\n"
            "───────────────\n"
            "Ждём вас сегодня в <b>{time}</b>\n"
            "🔖 Код: <code>{code}</code>\n"
            "✂️ Услуга: {service}\n"
            "💈 Мастер: {master}\n"
            "📍 Адрес: {address}"
        ),
        "admin_denied": "У вас нет прав администратора.",
        "admin_menu": "⚙️ <b>Панель управления MAISON AURA</b>\nВыберите раздел:",
        "admin_stats": "📊 Сводка и выручка",
        "admin_today": "📅 Записи сегодня",
        "admin_tomorrow": "📆 Записи завтра",
        "admin_services": "✂️ Услуги и цены",
        "admin_schedule": "🕒 График и мастера",
        "admin_reviews": "💬 Отзывы",
        "admin_no_bookings": "На {date} активных записей нет.",
    },
    "uz": {
        "choose_lang": (
            "✦ <b>MAISON AURA</b> ✦\n"
            "<i>Uslub, parvarish va estetika uyi</i>\n\n"
            "Выберите язык общения / Muloqot tilini tanlang:"
        ),
        "welcome": (
            "✦ <b>{salon}</b> ✦\n"
            "<i>{subtitle}</i>\n"
            "───────────────\n"
            "Shaxsiy raqamli konsyerj.\n"
            "Onlayn yozilish, vaqtni ko'chirish va mehmon kartangiz — bir joyda."
        ),
        "btn_book": "✦ Tashrifga yozilish",
        "btn_my_bookings": "📋 Yozuvlarim",
        "btn_loyalty": "💎 Mehmon kartasi",
        "btn_services": "💈 Xizmatlar narxi",
        "btn_masters": "👥 Ustalarimiz",
        "btn_contacts": "📍 Manzil va aloqa",
        "btn_send_map": "🗺 Xaritada ko'rsatish",
        "btn_lang": "🌐 RU / UZ",
        "btn_admin": "⚙️ Brend paneli (Admin)",
        "btn_back": "← Orqaga",
        "btn_home": "🏠 Bosh menyu",
        "btn_cancel_flow": "✖️ Bekor qilish",
        "choose_service": "✦ <b>1-qadam • Xizmatni tanlang</b>\nUslub va parvarish menyusidan tanlang:",
        "choose_master": "✦ <b>2-qadam • Ustani tanlang</b>\nMutaxassisni belgilang:",
        "choose_date": "✦ <b>3-qadam • Sana</b>\nTashrif uchun qulay kunni tanlang:",
        "choose_time": "✦ <b>4-qadam • Bo'sh vaqtlar</b>\n<b>{date}</b> sanasidagi bo'sh soatlar:",
        "no_slots": "<b>{date}</b> sanasida bo'sh vaqt qolmadi. Boshqa kunni tanlang:",
        "enter_name": "✦ <b>Aloqa ma'lumotlari</b>\nIsmingizni kiriting:",
        "use_saved_name": "{name} sifatida davom etish",
        "enter_phone": (
            "Telefon raqamingizni kiriting (masalan, <code>+998 90 123 45 67</code>) "
            "yoki quyidagi tugmani bosing:"
        ),
        "share_phone_btn": "📱 Raqamimni yuborish",
        "booking_confirmed": (
            "✦ <b>YOZUV TASDIQLANDI</b> ✦\n"
            "───────────────\n"
            "🔖 Bron kodi: <code>{code}</code>\n"
            "✂️ Xizmat: <b>{service}</b>\n"
            "💈 Usta: <b>{master}</b>\n"
            "📅 Sana va vaqt: <b>{date}, {time}</b>\n"
            "💎 Narxi: {price}\n"
            "📍 Manzil: {address}\n"
            "───────────────\n"
            "Tashrifdan 2 soat oldin sizga eslatma yuboramiz."
        ),
        "no_bookings": "Sizda hozircha faol yozuvlar yo'q.",
        "your_bookings": "✦ <b>Sizning faol yozuvlaringiz</b>\nVaqtni ko'chirishingiz yoki bekor qilishingiz mumkin:",
        "booking_card": (
            "🔖 <b>{code}</b>\n"
            "📅 <b>{date}, {time}</b>\n"
            "✂️ {service}\n"
            "💈 {master}"
        ),
        "btn_reschedule": "↻ Ko'chirish",
        "btn_cancel_booking": "✕ Bekor qilish",
        "booking_cancelled": "✕ Yozuv bekor qilindi. Boshqa kuni sizni kutib qolamiz.",
        "reschedule_date": "↻ <b>Vaqtni ko'chirish</b>\nYangi sanani tanlang:",
        "reschedule_done": "✅ Yozuv <b>{date}, {time}</b> ga ko'chirildi.",
        "services_header": "✦ <b>MAISON AURA XIZMATLAR NARXI</b> ✦\n\n",
        "masters_header": "✦ <b>JAMOAMIZ USTALARI</b> ✦\n\n",
        "loyalty_card": (
            "💎 <b>{salon} MEHMON KARTASI</b>\n"
            "───────────────\n"
            "👤 Mehmon: <b>{name}</b>\n"
            "🏅 Maqom: <b>{tier}</b>\n"
            "✨ Bonus ballar: <b>{points}</b>\n"
            "✂️ Tashriflar soni: <b>{visits}</b>\n"
            "───────────────\n"
            "Har bir yakunlangan tashrifdan <b>{bonus_pct}%</b> bonus ball sifatida qaytariladi."
        ),
        "loyalty_empty": (
            "💎 <b>{salon} MEHMON KARTASI</b>\n\n"
            "Kartangiz birinchi tashrifdan so'ng avtomatik tarzda faollashadi."
        ),
        "contacts_text": (
            "✦ <b>{salon}</b> ✦\n"
            "───────────────\n"
            "📍 Manzil: {address}\n"
            "🕒 Ish vaqti: {hours}\n"
            "📞 Telefon: <code>{phone}</code>\n"
            "✉️ Email: {email}\n\n"
            "Telegram: {telegram}\n"
            "Instagram: {instagram}"
        ),
        "reminder_msg": (
            "⏰ <b>MAISON AURA tashrif eslatmasi</b>\n"
            "───────────────\n"
            "Bugun soat <b>{time}</b> da sizni kutamiz\n"
            "🔖 Kod: <code>{code}</code>\n"
            "✂️ Xizmat: {service}\n"
            "💈 Usta: {master}\n"
            "📍 Manzil: {address}"
        ),
        "admin_denied": "Sizda administrator huquqi yo'q.",
        "admin_menu": "⚙️ <b>MAISON AURA boshqaruv paneli</b>\nBo'limni tanlang:",
        "admin_stats": "📊 Statistika va tushum",
        "admin_today": "📅 Bugungi yozuvlar",
        "admin_tomorrow": "📆 Ertangi yozuvlar",
        "admin_services": "✂️ Xizmatlar va narxlar",
        "admin_schedule": "🕒 Jadval va ustalar",
        "admin_reviews": "💬 Fikrlar",
        "admin_no_bookings": "{date} sanasida faol yozuvlar yo'q.",
    },
}


def t(lang: str, key: str, **kwargs) -> str:
    """Return localized string formatted with kwargs."""
    pack = TEXTS["uz"] if lang == "uz" else TEXTS["ru"]
    template = pack.get(key, TEXTS["ru"].get(key, key))
    return template.format(**kwargs) if kwargs else template
