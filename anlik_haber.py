#!/usr/bin/env python3
"""Anlik haber ve KAP bildirim tarayicisi — son 20 dakikada dusen onemli haberleri Telegram'a gonderir.
GitHub Actions uzerinden her 15 dakikada bir calismak uzere tasarlanmistir.
"""

import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

sys.stdout.reconfigure(encoding="utf-8")

import requests
from email.utils import parsedate_to_datetime

# Repository root dizini
BASE = os.path.dirname(os.path.abspath(__file__))
HISSE_DOSYA = os.path.join(BASE, "hisseler.json")
# Cache dosyasini root dizinde tutuyoruz
CACHE_DOSYA = os.path.join(BASE, "gonderilen_haberler.json")
TAKIP = ["THYAO", "ASELS", "ZEDUR", "KCHOL", "TUPRS"]

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

YUKSEK = [
    "bedelli", "konkordato", "iflas", "soruşturma", "sorusturma", "ceza", "spk ceza",
    "üretim durdu", "uretim durdu", "faaliyet durdur", "gözaltı", "gozalti",
    "brüt takas", "brut takas", "vbts", "pay satışı", "pay satisi", "ortak satışı",
    "ortak satisi", "halka arz iptal", "temerrüt", "temerrut", "kottan çıkar",
    "kottan cikar", "açığa satış yasağı", "sermaye azalt", "savaş", "kriz",
]
ORTA = [
    "bedelsiz", "sermaye artırım", "sermaye artirim", "temettü", "temettu",
    "sözleşme", "sozlesme", "ihale", "yatırım", "yatirim", "kapasite art",
    "satın al", "satin al", "birleşme", "birlesme", "geri alım", "geri alim",
    "hedef fiyat", "bilanço", "bilanco", "kâr", "kar açıkla", "zarar",
    "üretim", "uretim", "ihracat", "anlaşma", "anlasma", "lisans", "teşvik", "tesvik",
    "kap", "özel durum açıklaması", "ozel durum aciklamasi", "fed", "faiz", "enflasyon"
]

def hisse_adi(kod):
    if os.path.exists(HISSE_DOSYA):
        try:
            with open(HISSE_DOSYA, encoding="utf-8") as f:
                m = json.load(f)
            if kod.upper() in m:
                return m[kod.upper()]
        except Exception:
            pass
    return kod.upper()

def rss(sorgu, saat=1):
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
                dt = dt.replace(tzinfo=timezone.utc)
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

def etiketle(baslik):
    b = baslik.lower()
    for k in YUKSEK:
        if k in b:
            return "YUKSEK", k
    for k in ORTA:
        if k in b:
            return "ORTA", k
    return "", ""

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
            json.dump(list(gonderilenler)[-500:], f) # Son 500 haberi sakla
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
    except Exception:
        return False

def main():
    kodlar = TAKIP
    if os.path.exists(HISSE_DOSYA):
        try:
            with open(HISSE_DOSYA, encoding="utf-8") as f:
                kodlar = [k for k in json.load(f) if not k.startswith("_")]
        except Exception:
            pass

    gonderilenler = cache_oku()
    yeni_haberler = []

    # Son 1 saati tara (15 dakikada bir çalıştığı için kaçak olmasın)
    for kod in kodlar:
        ad = hisse_adi(kod)
        sorgular = [
            f'"{ad}" hisse',
            f'site:kap.org.tr "{kod}"',
            f'"{kod}" KAP bildirimi'
        ]
        for sorgu in sorgular:
            for h in rss(sorgu, saat=1):
                link = h["link"]
                if link in gonderilenler:
                    continue
                sev, _ = etiketle(h["baslik"])
                if sev: # Sadece etiketli (önemli) haberleri yakala
                    yeni_haberler.append((kod, h, sev))
                    gonderilenler.add(link)

    if not yeni_haberler:
        print("Yeni kritik haber yok.")
        return

    for kod, h, sev in yeni_haberler:
        on = "🚨 *KRİTİK HABER / KAP*" if sev == "YUKSEK" else "⚠️ *ÖNEMLİ GELİŞME*"
        ts = h["tarih"].astimezone().strftime("%d.%m %H:%M")
        mesaj = (
            f"{on}\n"
            f"Hisse: `*{kod}*`\n"
            f"Zaman: `{ts}`\n"
            f"Başlık: {h['baslik']}\n"
            f"Kaynak: {h['kaynak']}\n"
            f"[Habere Git]({h['link']})"
        )
        print(f"Gönderiliyor: {kod} - {h['baslik']}")
        telegram_gonder(mesaj)

    cache_yaz(gonderilenler)

if __name__ == "__main__":
    main()
