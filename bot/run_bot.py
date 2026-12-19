"""Entry point for running the MAISON AURA Telegram concierge and 2-hour reminder loop."""

import logging
import os
import signal
import sys
import threading
import time

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "salon_project.settings")
django.setup()

from django.conf import settings  # noqa: E402
from django.db import close_old_connections  # noqa: E402

from bot.handlers import handle_update  # noqa: E402
from bot.reminders import process_due_reminders  # noqa: E402
from bot.telegram_api import TelegramClient  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _reminder_loop(api: TelegramClient, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        try:
            close_old_connections()
            process_due_reminders(api)
        except Exception:
            logger.exception("Error while processing reminders")
        stop_event.wait(30)


def _register_commands(api: TelegramClient) -> None:
    api.set_my_commands(
        [
            {"command": "start", "description": "Главное меню и выбор языка"},
            {"command": "book", "description": "Записаться на визит"},
            {"command": "my", "description": "Мои записи и карта гостя"},
            {"command": "services", "description": "Услуги и прайс-лист"},
            {"command": "contacts", "description": "Адрес, телефон и карта"},
            {"command": "cancel", "description": "Сбросить текущий шаг"},
        ]
    )


def main() -> None:
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        logger.error("TELEGRAM_BOT_TOKEN не задан в файле .env. Заполните его и запустите бота снова.")
        sys.exit(1)

    api = TelegramClient(token)
    stop_event = threading.Event()

    def _request_stop(_signum, _frame) -> None:
        logger.info("Получен сигнал остановки. Завершаем работу бота...")
        stop_event.set()

    signal.signal(signal.SIGINT, _request_stop)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _request_stop)

    _register_commands(api)
    reminder_thread = threading.Thread(target=_reminder_loop, args=(api, stop_event), daemon=True)
    reminder_thread.start()

    logger.info("Telegram-консьерж MAISON AURA запущен. Нажмите Ctrl+C для остановки.")
    offset = 0
    backoff = 1.0
    try:
        while not stop_event.is_set():
            updates = api.get_updates(offset=offset, timeout=25)
            if updates:
                backoff = 1.0
                for upd in updates:
                    offset = upd["update_id"] + 1
                    try:
                        close_old_connections()
                        handle_update(api, upd)
                    except Exception:
                        logger.exception("Error handling update %s", upd.get("update_id"))
            else:
                time.sleep(min(backoff, 3.0))
                backoff = min(backoff * 1.2, 3.0)
    except KeyboardInterrupt:
        logger.info("Остановка бота...")
    finally:
        stop_event.set()
        logger.info("Telegram-бот остановлен.")


if __name__ == "__main__":
    main()
