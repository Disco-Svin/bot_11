from __future__ import annotations

import time

import requests

from . import config

API = "https://api.telegram.org"


def send_message(text: str) -> None:
    if not config.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")
    if not config.TELEGRAM_CHAT_ID:
        raise RuntimeError("TELEGRAM_CHAT_ID is not set")
    url = f"{API}/bot{config.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": config.TELEGRAM_CHAT_ID,
        "text": text,
        "disable_web_page_preview": False,
        "parse_mode": "HTML",
    }
    response = requests.post(url, json=payload, timeout=30)
    if response.status_code >= 400:
        payload.pop("parse_mode", None)
        response = requests.post(url, json=payload, timeout=30)
    response.raise_for_status()
    time.sleep(0.35)
