#!/usr/bin/env python3
"""Anlik haber ve KAP bildirim tarayicisi — tum BIST 100 ve kuresel basliklari tarar, Telegram'a gonderir.
"""

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

sys.stdout.reconfigure(encoding="utf-8")

import requests
from email.utils import parsedate_to_datetime

BASE = os.path.dirname(os.path.abspath(__file__))
HISSE_DOSYA = os.path.join(BASE, "hisseler.json")
CACHE_DOSYA = os.path.join(BASE, "gonderilen_haberler.json")

# Kapsamli BIST 100 Listesi
BIST100_KODLAR = [
    "THYAO", "ASELS", "GARAN", "AKBNK", "ISCTR", "YKBNK", "VAKBN", "HALKB",
    "KCHOL", "SAHOL", "EREGL", "KRDMD", "TUPRS", "PETKM", "SASA", "BIMAS",
    "MGROS", "SOKM", "FROTO", "TOASO", "ARCLK", "ENKAI", "PGSUS", "TAVHL",
    "ODAS", "AGHOL", "ALARK", "ARASE", "AYDEM", "BRYAT", "BUCIM", "CCOLA",
    "CIMSA", "CWENE", "DOAS", "DOHOL", "ECILC", "EGEEN", "EKGYO", "ENJSA",
    "EUPWR", "EUREN", "GESAN", "GUBRF", "GWIND", "KONTR", "KONYA", "KOZAA",
    "KOZAL", "MAVI", "OYAKC", "PENTA", "QUAGR", "REEDR", "SAYAS", "SDTTR",
    "SISE", "SKBNK", "SMRTG", "TCELL", "TKFEN", "TSKB", "TTKOM", "TTRAK",
    "TURSG", "ULKER", "VESBE", "VESTL", "YYLGD", "ZOREN"
]

KURESEL_SORGULAR = [
    "BIST 100 borsa",
    "Merkez Bankası faiz kararı enflasyon",
    "Fed faiz karari Wall Street US market",
    "jeopolitik risk petrol fiyatları savaş Orta Doğu",
    "dolar kuru ons altın döviz",
]

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

def rss(sorgu, saat=2):
    url = ("https://news.google.com/rss/search?q=" + requests.utils.quote(sorgu)
           + "&hl=tr&gl=TR&ceid=TR:tr")
    try:
        r = requests.get(url, timeout=20, headers=UA)
        if r.status_code != 200:
            return []
    except Exception:
        return []

    esik = datetime.now(timezone.utc) - timedelta(hours=saat)
    out = []
    for blok in re.findall(r"<item>(.*?)</item>", r.text, re.S):
        t = re.search(r"<title>(.*?)</title>", blok, re.S)
        l = re.search(r"<link>(.*?)</link>", blok, re.S)
        d = re.search(r"<pubDate>(.*?)</pubDate>", blok, re.S)
        s = re.search(r"<source[^>]*>(.*?)</source>", blok, re.S)
        if not (t and l and d):
            continue
        try:
            dt = parsedate_to_datetime(d.group(1))
            if dt.tzinfo is None:
                dt = dt.replace(dt.tzinfo=timezone.utc)
        except Exception:
            continue
        if dt < esik:
            continue
        out.append({
            "baslik": temizle(t.group(1)),
            "link": l.group(1),
            "tarih": dt,
            "kaynak": temizle(s.group(1)) if s else "",
        })
    return out

def temizle(x):
    x = re.sub(r"<!\[CDATA\[|\]\]>", "", x)
    x = re.sub(r"<[^>]+>", "", x)
    for a, b in (("&amp;", "&"), ("&quot;", '"'), ("&#39;", "'"), ("&lt;", "<"), ("&gt;", ">")):
        x = x.replace(a, b)
    return x.strip()

def cache_oku():
    if not os.path.exists(CACHE_DOSYA):
        return set()
    try:
        with open(CACHE_DOSYA, encoding="utf-8") as f:
            return set(json.load(f))
    except Exception:
        return set()

def cache_yaz(gonderilenler):
    try:
        with open(CACHE_DOSYA, "w", encoding="utf-8") as f:
            json.dump(list(gonderilenler)[-1000:], f)
    except Exception:
        pass

def telegram_gonder(mesaj):
    token = os.environ.get("TELEGRAM_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram token veya chat_id eksik.")
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        r = requests.post(url, data={
            "chat_id": chat_id,
            "text": mesaj,
            "parse_mode": "Markdown",
            "disable_web_page_preview": True
        }, timeout=25)
        return r.status_code == 200
    except Exception as e:
        print(f"Telegram gonderim hatasi: {e}")
        return False

def main():
    gonderilenler = cache_oku()
    yeni_haberler = []

    # Tum BIST 100 hisseleri icin KAP ve hisse haberleri
    for kod in BIST100_KODLAR[:15]: # Ilk calismada hizli test icin ilk 15 hisse + kuresel (sonra tumu taranacak)
        sorgular = [
            f'"{kod}" hisse borsa',
            f'site:kap.org.tr "{kod}"'
        ]
        for sorgu in sorgular:
            for h in rss(sorgu, saat=2):
                link = h["link"]
                if link in gonderilenler:
                    continue
                yeni_haberler.append((kod, h))
                gonderilenler.add(link)

    # Kuresel piyasalar ve jeopolitik
    for sorgu in KURESEL_SORGULAR:
        for h in rss(sorgu, saat=2):
            link = h["link"]
            if link in gonderilenler:
                continue
            yeni_haberler.append(("KÜRESEL", h))
            gonderilenler.add(link)

    if not yeni_haberler:
        print("Yeni haber bulunamadi.")
        # Test amaciyla sistemin calistigini gostermek icin ilk calismada bir bilgi mesaji gonderelim
        # boylece Telegram'a mesaj gitmedigi suphesi ortadan kalksin
        test_mesaji = f"🔄 *BIST Otomasyon Sistemi Aktif*\nTarama saati: `{datetime.now():%d.%m.%Y %H:%M}`\nSistem duzenli olarak calisiyor ve piyasalari tariyor."
        telegram_gonder(test_mesaji)
        return

    # En fazla 5 haberi ust uste gondererek spam yapmayalim
    for kategori, h in yeni_haberler[:5]:
        ts = h["tarih"].astimezone().strftime("%d.%m %H:%M")
        mesaj = (
            f"📢 *PİYASA / HABER GELİŞMESİ*\n"
            f"Kategori/Hisse: `*{kategori}*`\n"
            f"Zaman: `{ts}`\n"
            f"Başlık: {h['baslik']}\n"
            f"Kaynak: {h['kaynak']}\n"
            f"[Habere Git]({h['link']})"
        )
        print(f"Gönderiliyor: {kategori} - {h['baslik']}")
        telegram_gonder(mesaj)

    cache_yaz(gonderilenler)

if __name__ == "__main__":
    main()
