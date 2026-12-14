import re
from security.llm_guard import sanitize_input, is_safe_prompt

# Basit regex tabanlı komut işleyici
# Desen: [İşlem] [Cari] [Miktar] [Ürün] [Tutar]
# Örn: "Ahmet Müşterisine 5 adet ekmek satışı 100 TL"

def parse_smart_command(text: str):
    # Güvenlik kontrolü
    if not is_safe_prompt(text):
        return {"status": "error", "message": "Güvensiz girdi tespit edildi."}

    clean_text = sanitize_input(text)

    # 1. Cari Ekleme Komutu
    # Örn: "Yeni cari [Cari Adı]"
    if "yeni cari" in clean_text.lower():
        match = re.search(r"yeni cari (.+)", clean_text, re.IGNORECASE)
        if match:
            return {"action": "create_cari", "cari_adi": match.group(1).strip()}

    # 2. Satış Faturası Komutu
    # Örn: "[Cari] müşterisine [Miktar] [Ürün] satışı [Tutar] TL"
    if "satışı" in clean_text.lower() or "satış" in clean_text.lower():
        # Basit regex ile parçaları yakala
        match = re.search(r"(.+) müşterisine (\d+) adet (.+) satışı (\d+) tl", clean_text, re.IGNORECASE)
        if match:
            return {
                "action": "create_fatura",
                "cari_adi": match.group(1).strip(),
                "miktar": match.group(2),
                "urun": match.group(3).strip(),
                "tutar": match.group(4)
            }

    return {"status": "error", "message": "Komut anlaşılamadı."}
