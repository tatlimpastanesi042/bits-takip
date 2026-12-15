import os
import requests

def main():
    token = os.environ.get("TELEGRAM_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    print(f"Token var mi: {bool(token)}, Chat ID var mi: {bool(chat_id)}")

    if not token or not chat_id:
        print("HATA: TELEGRAM_TOKEN veya TELEGRAM_CHAT_ID tanimli degil!")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    r = requests.post(url, data={
        "chat_id": chat_id,
        "text": "✅ Test mesaji: GitHub Actions Telegram baglantisi basariyla calisiyor!",
        "parse_mode": "Markdown"
    }, timeout=25)

    print(f"Telegram Yanit Kodu: {r.status_code}")
    print(f"Telegram Yaniti: {r.text}")

if __name__ == "__main__":
    main()
