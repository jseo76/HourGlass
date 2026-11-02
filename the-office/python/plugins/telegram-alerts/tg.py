"""Notifier adapter: owner alerts via a Telegram bot (works in DRY_RUN — it only messages you)."""
import json
import os
import urllib.request


class TelegramNotifier:
    def __init__(self):
        self.token = os.environ["TELEGRAM_BOT_TOKEN"]
        self.chat = os.environ["TELEGRAM_CHAT_ID"]

    def notify(self, text):
        data = json.dumps({"chat_id": self.chat, "text": text[:4000]}).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{self.token}/sendMessage", data=data,
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=10).read()
