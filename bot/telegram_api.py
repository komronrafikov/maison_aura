"""Minimal, dependency-free Telegram Bot API client."""

import json
import logging
import urllib.error
import urllib.request
from typing import Any, Optional

logger = logging.getLogger(__name__)


class TelegramClient:
    """Lightweight wrapper around Telegram Bot HTTP API."""

    def __init__(self, token: str) -> None:
        self.token = token
        self.base_url = f"https://api.telegram.org/bot{token}"

    def call(self, method: str, payload: Optional[dict[str, Any]] = None, timeout: int = 35) -> dict[str, Any]:
        url = f"{self.base_url}/{method}"
        data = json.dumps(payload or {}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            logger.warning("Telegram API %s error: %s", method, exc)
            return {"ok": False, "result": []}

    def get_updates(self, offset: int = 0, timeout: int = 25) -> list[dict[str, Any]]:
        res = self.call("getUpdates", {"offset": offset, "timeout": timeout}, timeout=timeout + 5)
        return res.get("result", []) if res.get("ok") else []

    def send_message(
        self,
        chat_id: int,
        text: str,
        reply_markup: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        return self.call("sendMessage", payload, timeout=10)

    def edit_message_text(
        self,
        chat_id: int,
        message_id: int,
        text: str,
        reply_markup: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
        if reply_markup is not None:
            payload["reply_markup"] = reply_markup
        return self.call("editMessageText", payload, timeout=10)

    def send_location(self, chat_id: int, latitude: float, longitude: float) -> dict[str, Any]:
        return self.call(
            "sendLocation",
            {"chat_id": chat_id, "latitude": latitude, "longitude": longitude},
            timeout=10,
        )

    def set_my_commands(self, commands: list[dict[str, str]]) -> dict[str, Any]:
        return self.call("setMyCommands", {"commands": commands}, timeout=10)

    def answer_callback_query(self, callback_query_id: str, text: str = "") -> None:
        payload: dict[str, Any] = {"callback_query_id": callback_query_id}
        if text:
            payload["text"] = text
        self.call("answerCallbackQuery", payload, timeout=10)
