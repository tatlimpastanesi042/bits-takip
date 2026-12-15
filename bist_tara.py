import os
import sys
import pandas as pd
import yfinance as yf
from datetime import datetime
import requests

sys.stdout.reconfigure(encoding="utf-8")

BIST100_KODLAR = [
    "THYAO", "ASELS", "GARAN", "AKBNK", "ISCTR", "YKBNK", "VAKBN", "HALKB",
    "KCHOL", "SAHOL", "EREGL", "KRDMD", "TUPRS", "PETKM", "SASA", "HEKTAS",
    "BIMAS", "MGROS", "SOKM", "FROTO", "TOASO", "ARCLK", "ENKAI", "PGSUS",
    "TAVHL", "ODAS", "AGHOL", "ALARK", "ANACM", "ARASE", "ASELS", "AYDEM",
    "BRYAT", "BUCIM", "CCOLA", "CIMSA", "CWENE", "DOAS", "DOHOL", "ECILC",
    "EGEEN", "EKGYO", "ENJSA", "EUPWR", "EUREN", "GESAN", "GUBRF", "GWIND",
    "IPEKE", "KONTR", "KONYA", "KOZAA", "KOZAL", "MAVI", "OYAKC",
    "PENTA", "QUAGR", "REEDR", "SAYAS", "SDTTR", "SISE", "SKBNK",
    "SMRTG", "TCELL", "TKFEN", "TSKB", "TTKOM", "TTRAK", "TURSG", "ULKER",
    "VESBE", "VESTL", "YYLGD", "ZOREN"
]

def sembol(kod):
    kod = kod.strip().upper()
    return kod if kod.endswith(".IS") else kod + ".IS"

def analiz_et(kod):
    sym = sembol(kod)
    try:
        t = yf.Ticker(sym)
        qf = t.quarterly_financials
        qb = t.quarterly_balance_sheet
        hist = t.history(period="1y")

        if qf is None or qf.empty or qb is None or qb.empty or hist is None or hist.empty:
            return None

        net_income_row = None
        for idx in qf.index:
            if "net income" in str(idx).lower():
                net_income_row = idx
                break
        if net_income_row is None:
            return None

        ni_series = qf.loc[net_income_row].dropna().sort_index()
        ni_vals = ni_series.values
        if len(ni_vals) >= 3:
            chronological = ni_vals[::-1]
            c_prev2 = chronological[-3]
            c_prev1 = chronological[-2]
            c_curr = chronological[-1]
            kar_buyuyor = (c_curr > c_prev1) and (c_prev1 > c_prev2)
        else:
            return None

        debt_row = None
        for idx in qb.index:
            if "total debt" in str(idx).lower() or "total liabilities" in str(idx).lower():
                debt_row = idx
                break

        borc_azaliyor = True
        if debt_row is not None:
            d_series = qb.loc[debt_row].dropna().sort_index()
            d_vals = d_series.values[::-1]
            if len(d_vals) >= 3:
                d_curr = d_vals[-1]
                d_prev1 = d_vals[-2]
                d_prev2 = d_vals[-3]
                borc_azaliyor = (d_curr <= d_prev1) and (d_prev1 <= d_prev2)

        if not (kar_buyuyor and borc_azaliyor):
            return None

        closes = hist["Close"].dropna()
        volumes = hist["Volume"].dropna()
        last_price = float(closes.iloc[-1])

        ma20 = float(closes.rolling(20).mean().iloc[-1]) if len(closes) >= 20 else last_price
        ma50 = float(closes.rolling(50).mean().iloc[-1]) if len(closes) >= 50 else last_price
        ma200 = float(closes.rolling(200).mean().iloc[-1]) if len(closes) >= 200 else last_price

        support_level = float(hist["Low"].tail(60).min())

        vol_ratio = (float(volumes.tail(20).mean()) / float(volumes.tail(60).mean())) if len(volumes) >= 60 else 1.0

        # Basit ve anlaşılır durum tespiti
        if last_price > ma50 and last_price > ma200 and vol_ratio > 1.1:
            durum = "🟢 Güçlü Yükseliş Trendinde ve Hacimli"
        elif last_price <= support_level * 1.03:
            durum = "🟡 Destek Bölgesinde (Tepki Arayabilir)"
        elif last_price < ma50 and last_price < ma200:
            durum = "🔴 Zayıf / Düşüş Trendinde (Dikkat)"
        else:
            durum = "⚪ Yatay / Kararsız Seyir"

        return {
            "hisse": kod.upper(),
            "son_fiyat": last_price,
            "net_kar_son3": [float(c_prev2), float(c_prev1), float(c_curr)],
            "destek_seviyesi": support_level,
            "durum": durum,
        }
    except Exception:
        return None

def telegram_gonder(mesaj):
    token = os.environ.get("TELEGRAM_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram token veya chat_id eksik, mesaj gönderilemedi.")
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        r = requests.post(url, data={
            "chat_id": chat_id,
            "text": mesaj,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }, timeout=25)
        if r.status_code == 200:
            print("Telegram mesajı başarıyla gönderildi.")
            return True
        else:
            print(f"Telegram hata: {r.status_code} - {r.text}")
            return False
    except Exception as e:
        print(f"Telegram gönderim hatası: {e}")
        return False

def main():
    print("BIST 100 şirketleri taranıyor...")
    sonuclar = []
    gorulen = set()

    for kod in BIST100_KODLAR:
        if kod in gorulen:
            continue
        gorulen.add(kod)
        res = analiz_et(kod)
        if res:
            sonuclar.append(res)

    def buyume_orani(item):
        karlar = item["net_kar_son3"]
        if karlar[0] == 0:
            return 0
        return (karlar[2] - karlar[0]) / abs(karlar[0])

    sonuclar.sort(key=buyume_orani, reverse=True)
    top5 = sonuclar[:5]

    rapor_metni = []
    rapor_metni.append("*Sabaha Hazır BIST 5'li Seçki*")
    rapor_metni.append(f"Tarih: {datetime.now():%d.%m.%Y %H:%M}")
    rapor_metni.append("_Kârı 3 çeyrektir büyüyen & borcu azalanlar_\n")

    for i, item in enumerate(top5, 1):
        karlar_milyon = [f"{k/1e6:,.1f}M" for k in item["net_kar_son3"]]
        rapor_metni.append(
            f"{i}. *{item['hisse']}* | Fiyat: `{item['son_fiyat']:,.2f} TL`\n"
            f"   Durum: {item['durum']}\n"
            f"   Destek: `{item['destek_seviyesi']:,.2f} TL`\n"
            f"   Net Kâr (3ç): `{' -> '.join(karlar_milyon)}`\n"
        )

    mesaj = "\n".join(rapor_metni)

    os.makedirs("reports", exist_ok=True)
    rapor_yolu = f"reports/bist_sabah_listesi_{datetime.now():%Y%m%d_%H%M%S}.md"
    with open(rapor_yolu, "w", encoding="utf-8") as f:
        f.write(mesaj)

    print(mesaj)
    telegram_gonder(mesaj)

if __name__ == "__main__":
    main()
