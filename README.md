# MAISON AURA — Брендовый сайт, CRM-база и Telegram-консьерж

Коммерческая платформа для салона и барбер-ателье **MAISON AURA** на **Python + Django + SQLite (WAL-режим)**:
- **Флагманский сайт** в стиле luxury editorial (тёмный обсидиан + матовое золото, *mobile-first*, **RU / UZ**, живой лукбук с лайтбоксом, проверка/отмена брони по коду `AUR-XXXX`, форма отзывов).
- **Telegram-консьерж** с выбором языка, пошаговой записью, картой гостя и бонусными баллами, геолокацией, напоминанием за 2 часа и встроенной админ-панелью (`📊 Сводка`, завершение визитов, цены, график, модерация отзывов).
- **Единая база данных (`db.sqlite3`)** в режиме `WAL` (Write-Ahead Logging): сайт, CRM гостей (`ClientProfile`), админка и Telegram-бот безопасно работают с одними данными одновременно.

---

## 1. Быстрый запуск (Windows)

### Вариант А — через готовые файлы
- Запустить **и сайт, и бота сразу**: дважды кликните `start_all.bat`
- Выключить **и сайт, и бота**: дважды кликните `stop_all.bat`

### Вариант Б — через терминал (вручную)
1. При первом запуске примените миграции и заполните брендовую базу:
```powershell
python manage.py migrate
python manage.py init_salon --refresh-brand
```
2. Запустите **сайт** (1-й терминал):
```powershell
python manage.py runserver
```
3. Запустите **Telegram-бота** (2-й терминал):
```powershell
python -m bot.run_bot
```

Ссылки после запуска:
- **Сайт бренда:** http://127.0.0.1:8000/
- **CRM / Админ-панель:** http://127.0.0.1:8000/admin/ (логин и пароль из `.env`)

---

## 2. Как выключить сайт и Telegram-бота

1. **Если запущено в окнах терминала:**
   - Нажмите внутри окна сайта и нажмите `Ctrl + C` (подождите 1–2 секунды) или закройте окно.
   - Нажмите внутри окна бота и нажмите `Ctrl + C` (или закройте окно).
2. **Если хотите выключить принудительно из любого терминала (Windows PowerShell):**
   - Запустите `stop_all.bat` или выполните:
   ```powershell
   Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and ($_.CommandLine -match 'manage\.py\s+runserver' -or $_.CommandLine -match 'bot\.run_bot') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
   ```
   - Чтобы выключить **только бота**:
   ```powershell
   Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'bot\.run_bot' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
   ```
   - Чтобы выключить **только сайт**:
   ```powershell
   Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match 'manage\.py\s+runserver' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
   ```
3. **Если сайт и бот работают на сервере (Linux / VPS через `systemd`):**
   - Выключить оба: `sudo systemctl stop salon-web salon-bot`
   - Выключить только бота: `sudo systemctl stop salon-bot`
   - Выключить только сайт: `sudo systemctl stop salon-web`
   - Включить обратно: `sudo systemctl start salon-web salon-bot`

---

## 3. Настройка `.env`

Скопируйте `.env.example` в `.env` и заполните:
```env
DEBUG=True
SECRET_KEY=длинная_случайная_строка
ALLOWED_HOSTS=127.0.0.1,localhost
TIME_ZONE=Asia/Tashkent
ADMIN_USERNAME=admin
ADMIN_PASSWORD=ваш_надежный_пароль
TELEGRAM_BOT_TOKEN=токен_от_BotFather
TELEGRAM_BOT_USERNAME=имя_бота_без_собаки
TELEGRAM_ADMIN_IDS=ваш_telegram_id
```

---

## 4. Что хранится в базе данных (`db.sqlite3`)

- `SalonProfile` — название бренда, философия, слоган, адрес, контакты, часы работы, процент кэшбэка.
- `Service` — услуги, цены, длительность, категории, бейджи (`Signature`, `Top Choice`).
- `Master` и `MasterDayOff` — мастера, опыт, рейтинг, фото, смены и выходные дни.
- `ClientProfile` — CRM-база гостей: телефон, Telegram ID, количество визитов, статус (`Classic` / `Silver` / `Gold`), бонусные баллы.
- `Booking` — онлайн-бронирования с уникальным кодом (`AUR-XXXX`), пожеланиями к визиту, защитой от двойной записи и отметкой 2-часового напоминания.
- `GalleryItem` — лукбук работ (использует загруженные фото из админки или встроенные брендовые фото).
- `Review` — отзывы гостей с модерацией (`is_published`).
- `TelegramUserState` — состояние диалога и выбранный язык пользователя в боте.
