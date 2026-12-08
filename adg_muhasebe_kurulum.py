import sqlite3
import os

DB_PATH = r"C:\Users\Hp\claude-deneme\adg_muhasebe.db"

def veritabani_kur():
    # Eğer eski veritabanı varsa silip tertemiz sıfırdan kuralım
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Restoranlar / Müşteriler (Cari) Tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cariler (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restoran_adi TEXT NOT NULL,
            yetkili_kisi TEXT,
            telefon TEXT,
            adres TEXT,
            bakiye REAL DEFAULT 0.0
        )
    """)

    # 2. Ürün ve Stok Tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stoklar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            urun_adi TEXT NOT NULL,
            birim TEXT,
            alis_fiyati REAL DEFAULT 0.0,
            satis_fiyati REAL DEFAULT 0.0,
            stok_miktari REAL DEFAULT 0.0,
            koli_ici REAL DEFAULT 1.0
        )
    """)

    # 3. Satış / Sevkıyat Tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS satislar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cari_id INTEGER,
            urun_id INTEGER,
            tarih TEXT,
            adet REAL,
            toplam_tutar REAL,
            carpan REAL DEFAULT 1.0,
            FOREIGN KEY(cari_id) REFERENCES cariler(id),
            FOREIGN KEY(urun_id) REFERENCES stoklar(id)
        )
    """)

    # 4. Kasa (Gelir / Gider) Tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS kasa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tarih TEXT,
            islem_turu TEXT, -- 'GİRİŞ' (Tahsilat) veya 'ÇIKIŞ' (Ödeme)
            tutar REAL,
            aciklama TEXT
        )
    """)

    # 5. Banka Tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bankalar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            banka_adi TEXT NOT NULL,
            hesap_adi TEXT NOT NULL,
            iban TEXT,
            bakiye REAL DEFAULT 0.0
        )
    """)

    # 6. Banka Hareketleri Tablosu
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS banka_hareketleri (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            banka_id INTEGER,
            tarih TEXT,
            islem_turu TEXT,
            tutar REAL,
            aciklama TEXT,
            FOREIGN KEY(banka_id) REFERENCES bankalar(id)
        )
    """)

    conn.commit()
    conn.close()
    print("Bağımsız ADG Ön Muhasebe veritabanı başarıyla kuruldu!")

if __name__ == "__main__":
    veritabani_kur()
