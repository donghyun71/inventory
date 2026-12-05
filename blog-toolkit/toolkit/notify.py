"""텔레그램 알림 (선택)."""
from __future__ import annotations

import requests

from . import config


def enabled() -> bool:
    return bool(config.get("TELEGRAM_BOT_TOKEN") and config.get("TELEGRAM_CHAT_ID"))


def send(text: str) -> bool:
    if not enabled():
        return False
    url = f"https://api.telegram.org/bot{config.get('TELEGRAM_BOT_TOKEN')}/sendMessage"
    for i in range(0, len(text), 4000):  # 텔레그램 메시지 길이 제한
        resp = requests.post(url, json={"chat_id": config.get("TELEGRAM_CHAT_ID"),
                                        "text": text[i:i + 4000]}, timeout=15)
        resp.raise_for_status()
    return True
