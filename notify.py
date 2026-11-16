import requests
from config import req


def send(text):
    r = requests.post(
        f"https://api.telegram.org/bot{req('TELEGRAM_TOKEN')}/sendMessage",
        json={"chat_id": req("TELEGRAM_CHAT_ID"), "text": text[:4000]},
        timeout=30,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Telegram error {r.status_code}")
