from flask import Flask, render_template_string, request, redirect, url_for
import sqlite3
from datetime import datetime

app = Flask(__name__)
DB_PATH = r"C:\Users\Hp\claude-deneme\adg_muhasebe.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Veritabanına yeni fatura ve ödeme sütunlarını ekleyelim (Eğer yoksa)
def tablo_guncelle():
    conn = get_db()
    try:
        conn.execute("ALTER TABLE satislar ADD COLUMN odeme_tipi TEXT DEFAULT 'Açık Hesap'")
    except:
        pass
    try:
        conn.execute("ALTER TABLE satislar ADD COLUMN fatura_turu TEXT DEFAULT 'Satış Faturası'")
    except:
        pass

    # Banka tabloları
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bankalar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                banka_adi TEXT NOT NULL,
                hesap_adi TEXT NOT NULL,
                iban TEXT,
                bakiye REAL DEFAULT 0.0
            )
        """)
    except:
        pass

    try:
        conn.execute("""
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
    except:
        pass

    conn.commit()
    conn.close()

tablo_guncelle()

# 1. Ana Sayfa / Dashboard
@app.route('/')
def index():
    conn = get_db()
    cari_sayisi = conn.execute("SELECT COUNT(*) FROM cariler").fetchone()[0]
    stok_sayisi = conn.execute("SELECT COUNT(*) FROM stoklar").fetchone()[0]
    toplam_satis = conn.execute("SELECT SUM(toplam_tutar) FROM satislar WHERE fatura_turu = 'Satış Faturası'").fetchone()[0] or 0.0
    toplam_tahsilat = conn.execute("SELECT SUM(tutar) FROM kasa WHERE islem_turu = 'GİRİŞ (Tahsilat)'").fetchone()[0] or 0.0
    conn.close()

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>ADG ERP - Profesyonel Ön Muhasebe</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; margin: 0; padding: 0; }
            .sidebar { width: 260px; background: #1e293b; color: white; position: fixed; height: 100%; padding: 20px; box-sizing: border-box; }
            .sidebar h2 { color: #f59e0b; text-align: center; font-size: 26px; margin-bottom: 5px; }
            .sidebar p { text-align: center; color: #94a3b8; font-size: 14px; margin-top: 0; }
            .sidebar a { display: block; color: #cbd5e1; padding: 12px 15px; text-decoration: none; border-radius: 6px; margin-bottom: 8px; font-weight: 600; transition: 0.2s; }
            .sidebar a:hover { background: #334155; color: white; }
            .main { margin-left: 260px; padding: 40px; box-sizing: border-box; }
            .cards { display: flex; gap: 20px; margin-bottom: 30px; }
            .card { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); flex: 1; border-left: 5px solid #f59e0b; }
            .card h3 { margin: 0; color: #64748b; font-size: 14px; text-transform: uppercase; }
            .card p { font-size: 28px; font-weight: bold; color: #1e293b; margin: 10px 0 0 0; }
            .box { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px; }
            .btn { display: inline-block; background: #f59e0b; color: white; padding: 10px 20px; text-decoration: none; border-radius: 6px; font-weight: bold; margin-right: 10px; }
            .btn:hover { background: #d97706; }
        </style>
    </head>
    <body>
        <div class="sidebar">
            <h2>ADG ERP</h2>
            <p>Hidayet Adıgüzel</p>
            <hr style="border-color: #334155; margin: 20px 0;">
            <a href="/">🏠 Kontrol Paneli</a>
            <a href="/cariler">👥 Cari Yönetimi</a>
            <a href="/stoklar">📦 Stok & Ürünler</a>
            <a href="/faturalar">🧾 Fatura Yönetimi</a>
            <a href="/kasa">💰 Kasa & Tahsilat</a>
            <a href="/bankalar">🏛️ Banka Hesapları</a>
            <a href="/raporlar">📊 Raporlar</a>
        </div>
        <div class="main">
            <h1>Genel İş Özeti</h1>
            <div class="cards">
                <div class="card">
                    <h3>Kayıtlı Restoran</h3>
                    <p>{{ cari_sayisi }}</p>
                </div>
                <div class="card" style="border-left-color: #3b82f6;">
                    <h3>Ürün Çeşidi</h3>
                    <p>{{ stok_sayisi }}</p>
                </div>
                <div class="card" style="border-left-color: #10b981;">
                    <h3>Toplam Satış</h3>
                    <p>{{ "%.2f"|format(toplam_satis) }} TL</p>
                </div>
                <div class="card" style="border-left-color: #8b5cf6;">
                    <h3>Toplam Tahsilat</h3>
                    <p>{{ "%.2f"|format(toplam_tahsilat) }} TL</p>
                </div>
            </div>
            <div class="box">
                <h2>Hızlı İşlemler</h2>
                <a href="/faturalar" class="btn">🧾 Fatura Kes (Alış/Satış)</a>
                <a href="/kasa" class="btn" style="background: #10b981;">💵 Tahsilat Al</a>
                <a href="/raporlar" class="btn" style="background: #3b82f6;">📊 Raporları İncele</a>
            </div>
        </div>
    </body>
    </html>
    ''', cari_sayisi=cari_sayisi, stok_sayisi=stok_sayisi, toplam_satis=toplam_satis, toplam_tahsilat=toplam_tahsilat)

# 2. Cari (Restoran) Yönetimi
@app.route('/cariler', methods=['GET', 'POST'])
def cariler():
    conn = get_db()
    if request.method == 'POST':
        restoran_adi = request.form['restoran_adi']
        yetkili_kisi = request.form['yetkili_kisi']
        telefon = request.form['telefon']
        adres = request.form['adres']
        conn.execute("INSERT INTO cariler (restoran_adi, yetkili_kisi, telefon, adres) VALUES (?, ?, ?, ?)",
                     (restoran_adi, yetkili_kisi, telefon, adres))
        conn.commit()
        return redirect(url_for('cariler'))

    cariler_listesi = conn.execute("SELECT * FROM cariler").fetchall()
    conn.close()

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Restoranlar - ADG ERP</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; margin: 0; padding: 0; }
            .sidebar { width: 260px; background: #1e293b; color: white; position: fixed; height: 100%; padding: 20px; box-sizing: border-box; }
            .sidebar h2 { color: #f59e0b; text-align: center; font-size: 26px; margin-bottom: 5px; }
            .sidebar p { text-align: center; color: #94a3b8; font-size: 14px; margin-top: 0; }
            .sidebar a { display: block; color: #cbd5e1; padding: 12px 15px; text-decoration: none; border-radius: 6px; margin-bottom: 8px; font-weight: 600; }
            .sidebar a:hover { background: #334155; color: white; }
            .main { margin-left: 260px; padding: 40px; box-sizing: border-box; }
            .box { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 25px; }
            input, textarea { width: 100%; padding: 10px; margin: 6px 0 15px 0; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; }
            button { background: #10b981; color: white; padding: 10px 20px; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
            button:hover { background: #059669; }
            table { width: 100%; border-collapse: collapse; margin-top: 15px; }
            th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
            th { background: #f8fafc; color: #475569; }
            .btn-detay { background: #3b82f6; color: white; padding: 6px 12px; border-radius: 4px; text-decoration: none; font-size: 12px; }
        </style>
    </head>
    <body>
        <div class="sidebar">
            <h2>ADG ERP</h2>
            <p>Hidayet Adıgüzel</p>
            <hr style="border-color: #334155; margin: 20px 0;">
            <a href="/">🏠 Kontrol Paneli</a>
            <a href="/cariler" style="background: #334155; color: white;">👥 Cari Yönetimi</a>
            <a href="/stoklar">📦 Stok & Ürünler</a>
            <a href="/faturalar">🧾 Fatura Yönetimi</a>
            <a href="/kasa">💰 Kasa & Tahsilat</a>
            <a href="/bankalar">🏛️ Banka Hesapları</a>
            <a href="/raporlar">📊 Raporlar</a>
        </div>
        <div class="main">
            <h1>Cari Hesap ve Müşteri Yönetimi</h1>
            <div class="box">
                <h3>Yeni Cari Ekle</h3>
                <form method="POST">
                    <label>Cari / Firma Adı:</label>
                    <input type="text" name="restoran_adi" required placeholder="Örn: ABC Gıda Ltd. Şti.">
                    <label>Yetkili Kişi:</label>
                    <input type="text" name="yetkili_kisi" placeholder="Örn: Ahmet Bey">
                    <label>Telefon:</label>
                    <input type="text" name="telefon" placeholder="Örn: 0531 ...">
                    <label>Adres:</label>
                    <textarea name="adres" placeholder="İl / İlçe"></textarea>
                    <button type="submit">Cari Kartı Kaydet</button>
                </form>
            </div>
            <div class="box">
                <h3>Kayıtlı Cariler Listesi</h3>
                <table>
                    <tr><th>ID</th><th>Cari / Firma Adı</th><th>Yetkili</th><th>Telefon</th><th>Güncel Bakiye (Borç)</th><th>İşlem</th></tr>
                    {% for c in cariler %}
                    <tr>
                        <td>{{ c.id }}</td>
                        <td>{{ c.restoran_adi }}</td>
                        <td>{{ c.yetkili_kisi }}</td>
                        <td>{{ c.telefon }}</td>
                        <td style="font-weight: bold; color: {% if c.bakiye > 0 %}#dc2626{% else %}#10b981{% endif %};">{{ "%.2f"|format(c.bakiye) }} TL</td>
                        <td><a href="/cari_ekstre/{{ c.id }}" class="btn-detay">Hesap Ekstresi</a></td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
        </div>
    </body>
    </html>
    ''', cariler=cariler_listesi)

# Cari Ekstresi
@app.route('/cari_ekstre/<int:cari_id>')
def cari_ekstre(cari_id):
    conn = get_db()
    cari = conn.execute("SELECT * FROM cariler WHERE id = ?", (cari_id,)).fetchone()

    baslangic = request.args.get('baslangic', '')
    bitis = request.args.get('bitis', '')

    query = "SELECT * FROM satislar WHERE cari_id = ?"
    params = [cari_id]

    if baslangic:
        query += " AND date(tarih) >= date(?)"
        params.append(baslangic)
    if bitis:
        query += " AND date(tarih) <= date(?)"
        params.append(bitis)

    query += " ORDER BY id DESC"
    satislar = conn.execute(query, params).fetchall()
    conn.close()

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>{{ cari.restoran_adi }} - Hesap Ekstresi</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; margin: 0; padding: 40px; }
            .box { background: white; padding: 30px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 20px; }
            table { width: 100%; border-collapse: collapse; margin-top: 15px; }
            th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
            th { background: #f8fafc; color: #475569; }
            .btn { display: inline-block; background: #64748b; color: white; padding: 8px 15px; text-decoration: none; border-radius: 6px; font-weight: bold; margin-bottom: 20px; }
            .filter-form { display: flex; gap: 15px; align-items: flex-end; margin-top: 15px; background: #f8fafc; padding: 15px; border-radius: 8px; border: 1px solid #e2e8f0; }
            .filter-form div { flex: 1; }
            .filter-form label { display: block; font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 5px; }
            .filter-form input { width: 100%; padding: 8px; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; }
            .filter-form button { background: #f59e0b; color: white; padding: 9px 20px; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; height: 38px; }
            .filter-form button:hover { background: #d97706; }
        </style>
    </head>
    <body>
        <a href="/cariler" class="btn">⬅ Restoranlara Geri Dön</a>
        <div class="box">
            <h1>{{ cari.restoran_adi }} - Cari Hesap Ekstresi</h1>
            <p><b>Yetkili:</b> {{ cari.yetkili_kisi }} | <b>Telefon:</b> {{ cari.telefon }} | <b>Adres:</b> {{ cari.adres }}</p>
            <h2 style="color: {% if cari.bakiye > 0 %}#dc2626{% else %}#10b981{% endif %};">Güncel Bakiye (Borç): {{ "%.2f"|format(cari.bakiye) }} TL</h2>

            <form method="GET" class="filter-form">
                <div>
                    <label>Başlangıç Tarihi:</label>
                    <input type="date" name="baslangic" value="{{ request.args.get('baslangic', '') }}">
                </div>
                <div>
                    <label>Bitiş Tarihi:</label>
                    <input type="date" name="bitis" value="{{ request.args.get('bitis', '') }}">
                </div>
                <div>
                    <button type="submit">Filtrele</button>
                    <a href="/cari_ekstre/{{ cari.id }}" style="margin-left: 10px; font-size: 13px; color: #64748b; text-decoration: none;">Sıfırla</a>
                </div>
            </form>
        </div>
        <div class="box">
            <h3>Yapılan İşlemler / Faturalar</h3>
            <table>
                <tr><th>Tarih</th><th>Tür</th><th>Ödeme Tipi</th><th>Adet</th><th>Toplam Tutar</th></tr>
                {% for s in satislar %}
                <tr>
                    <td>{{ s.tarih }}</td>
                    <td><b>{{ s.fatura_turu }}</b></td>
                    <td>{{ s.odeme_tipi }}</td>
                    <td>{{ s.adet }}</td>
                    <td>{{ "%.2f"|format(s.toplam_tutar) }} TL</td>
                </tr>
                {% else %}
                <tr><td colspan="5" style="text-align: center; color: #94a3b8;">Seçilen tarih aralığında işlem bulunamadı.</td></tr>
                {% endfor %}
            </table>
        </div>
    </body>
    </html>
    ''', cari=cari, satislar=satislar)

# 3. Stok Yönetimi
@app.route('/stoklar', methods=['GET', 'POST'])
def stoklar():
    conn = get_db()
    if request.method == 'POST':
        urun_adi = request.form['urun_adi']
        birim = request.form['birim']
        alis_fiyati = float(request.form['alis_fiyati'] or 0)
        satis_fiyati = float(request.form['satis_fiyati'] or 0)
        stok_miktari = float(request.form['stok_miktari'] or 0)
        conn.execute("INSERT INTO stoklar (urun_adi, birim, alis_fiyati, satis_fiyati, stok_miktari) VALUES (?, ?, ?, ?, ?)",
                     (urun_adi, birim, alis_fiyati, satis_fiyati, stok_miktari))
        conn.commit()
        return redirect(url_for('stoklar'))

    stoklar_listesi = conn.execute("SELECT * FROM stoklar").fetchall()
    conn.close()

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Stok Yönetimi - ADG ERP</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; margin: 0; padding: 0; }
            .sidebar { width: 260px; background: #1e293b; color: white; position: fixed; height: 100%; padding: 20px; box-sizing: border-box; }
            .sidebar h2 { color: #f59e0b; text-align: center; font-size: 26px; margin-bottom: 5px; }
            .sidebar p { text-align: center; color: #94a3b8; font-size: 14px; margin-top: 0; }
            .sidebar a { display: block; color: #cbd5e1; padding: 12px 15px; text-decoration: none; border-radius: 6px; margin-bottom: 8px; font-weight: 600; }
            .sidebar a:hover { background: #334155; color: white; }
            .main { margin-left: 260px; padding: 40px; box-sizing: border-box; }
            .box { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 25px; }
            input { width: 100%; padding: 10px; margin: 6px 0 15px 0; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; }
            button { background: #3b82f6; color: white; padding: 10px 20px; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
            button:hover { background: #2563eb; }
            table { width: 100%; border-collapse: collapse; margin-top: 15px; }
            th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
            th { background: #f8fafc; color: #475569; }
        </style>
    </head>
    <body>
        <div class="sidebar">
            <h2>ADG ERP</h2>
            <p>Hidayet Adıgüzel</p>
            <hr style="border-color: #334155; margin: 20px 0;">
            <a href="/">🏠 Kontrol Paneli</a>
            <a href="/cariler">👥 Restoranlar (Cariler)</a>
            <a href="/stoklar" style="background: #334155; color: white;">📦 Stok & Ürünler</a>
            <a href="/faturalar">🧾 Fatura Yönetimi</a>
            <a href="/kasa">💰 Kasa & Tahsilat</a>
            <a href="/raporlar">📊 Raporlar</a>
        </div>
        <div class="main">
            <h1>Ürün & Stok Yönetimi</h1>
            <div class="box">
                <h3>Yeni Ürün Ekle</h3>
                <form method="POST">
                    <label>Ürün Adı:</label>
                    <input type="text" name="urun_adi" required placeholder="Örn: Saç Arası (Tepsi)">
                    <label>Birim:</label>
                    <input type="text" name="birim" placeholder="Örn: Adet / Tepsi">
                    <label>Alış Fiyatı (TL):</label>
                    <input type="number" step="0.01" name="alis_fiyati" placeholder="0.00">
                    <label>Satış Fiyatı (TL):</label>
                    <input type="number" step="0.01" name="satis_fiyati" placeholder="0.00">
                    <label>Stok Miktarı:</label>
                    <input type="number" step="0.01" name="stok_miktari" placeholder="0">
                    <button type="submit">Ürünü Kaydet</button>
                </form>
            </div>
            <div class="box">
                <h3>Mevcut Stok Listesi</h3>
                <table>
                    <tr><th>ID</th><th>Ürün Adı</th><th>Birim</th><th>Alış Fiyatı</th><th>Satış Fiyatı</th><th>Stok Miktarı</th></tr>
                    {% for s in stoklar %}
                    <tr>
                        <td>{{ s.id }}</td>
                        <td>{{ s.urun_adi }}</td>
                        <td>{{ s.birim }}</td>
                        <td>{{ s.alis_fiyati }} TL</td>
                        <td>{{ s.satis_fiyati }} TL</td>
                        <td>{{ s.stok_miktari }}</td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
        </div>
    </body>
    </html>
    ''', stoklar=stoklar_listesi)

# 4. Fatura Yönetimi (Alış Faturası, Satış Faturası ve Düzeltme/Silme)
@app.route('/faturalar', methods=['GET', 'POST'])
def faturalar():
    conn = get_db()
    if request.method == 'POST':
        fatura_turu = request.form['fatura_turu'] # Satış Faturası veya Alış Faturası
        cari_id = int(request.form['cari_id'])
        urun_id = int(request.form['urun_id'])
        adet = float(request.form['adet'])
        odeme_tipi = request.form['odeme_tipi'] # Nakit, Kredi Kartı, Havale, Açık Hesap
        tarih = datetime.now().strftime("%Y-%m-%d %H:%M")

        urun = conn.execute("SELECT satis_fiyati, alis_fiyati, stok_miktari FROM stoklar WHERE id = ?", (urun_id,)).fetchone()

        if fatura_turu == 'Satış Faturası':
            tutar = adet * urun['satis_fiyati']
            # Stoğu düş
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari - ? WHERE id = ?", (adet, urun_id))
            # Cari bakiyesini artır (Açık hesap ise)
            if odeme_tipi == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye + ? WHERE id = ?", (tutar, cari_id))
            else:
                # Nakit / Kart / Havale ise doğrudan kasaya işle
                conn.execute("INSERT INTO kasa (tarih, islem_turu, tutar, aciklama) VALUES (?, ?, ?, ?)",
                             (tarih, 'GİRİŞ (Tahsilat)', tutar, f"Satış ({odeme_tipi}) - Cari ID: {cari_id}"))
        else: # Alış Faturası
            tutar = adet * urun['alis_fiyati']
            # Stoğu artır
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari + ? WHERE id = ?", (adet, urun_id))

        conn.execute("INSERT INTO satislar (cari_id, urun_id, tarih, adet, toplam_tutar, odeme_tipi, fatura_turu) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (cari_id, urun_id, tarih, adet, tutar, odeme_tipi, fatura_turu))
        conn.commit()
        return redirect(url_for('faturalar'))

    cariler = conn.execute("SELECT * FROM cariler").fetchall()
    stoklar = conn.execute("SELECT * FROM stoklar").fetchall()
    faturalar_listesi = conn.execute("""
        SELECT satislar.id, cariler.restoran_adi, stoklar.urun_adi, satislar.tarih, satislar.adet, satislar.toplam_tutar, satislar.odeme_tipi, satislar.fatura_turu
        FROM satislar
        JOIN cariler ON satislar.cari_id = cariler.id
        JOIN stoklar ON satislar.urun_id = stoklar.id
        ORDER BY satislar.id DESC
    """).fetchall()
    conn.close()

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Fatura Yönetimi - ADG ERP</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; margin: 0; padding: 0; }
            .sidebar { width: 260px; background: #1e293b; color: white; position: fixed; height: 100%; padding: 20px; box-sizing: border-box; }
            .sidebar h2 { color: #f59e0b; text-align: center; font-size: 26px; margin-bottom: 5px; }
            .sidebar p { text-align: center; color: #94a3b8; font-size: 14px; margin-top: 0; }
            .sidebar a { display: block; color: #cbd5e1; padding: 12px 15px; text-decoration: none; border-radius: 6px; margin-bottom: 8px; font-weight: 600; }
            .sidebar a:hover { background: #334155; color: white; }
            .main { margin-left: 260px; padding: 40px; box-sizing: border-box; }
            .box { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 25px; }
            select, input { width: 100%; padding: 10px; margin: 6px 0 15px 0; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; }
            button { background: #f59e0b; color: white; padding: 10px 20px; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
            button:hover { background: #d97706; }
            table { width: 100%; border-collapse: collapse; margin-top: 15px; }
            th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
            th { background: #f8fafc; color: #475569; }
            .btn-sil { background: #dc2626; color: white; padding: 6px 12px; border-radius: 4px; text-decoration: none; font-size: 12px; }
        </style>
    </head>
    <body>
        <div class="sidebar">
            <h2>ADG ERP</h2>
            <p>Hidayet Adıgüzel</p>
            <hr style="border-color: #334155; margin: 20px 0;">
            <a href="/">🏠 Kontrol Paneli</a>
            <a href="/cariler">👥 Restoranlar (Cariler)</a>
            <a href="/stoklar">📦 Stok & Ürünler</a>
            <a href="/faturalar" style="background: #334155; color: white;">🧾 Fatura Yönetimi</a>
            <a href="/kasa">💰 Kasa & Tahsilat</a>
            <a href="/raporlar">📊 Raporlar</a>
        </div>
        <div class="main">
            <h1>Fatura İşlemleri (Alış / Satış)</h1>
            <div class="box">
                <h3>Yeni Fatura Düzenle</h3>
                <form method="POST">
                    <label>Fatura Türü:</label>
                    <select name="fatura_turu" required>
                        <option value="Satış Faturası">Satış Faturası (Restorana Mal Satışı)</option>
                        <option value="Alış Faturası">Alış Faturası (Tedarikçiden Mal Alımı)</option>
                    </select>
                    <label>İlgili Restoran / Cari:</label>
                    <select name="cari_id" required>
                        <option value="">-- Cari Seçin --</option>
                        {% for c in cariler %}
                        <option value="{{ c.id }}">{{ c.restoran_adi }}</option>
                        {% endfor %}
                    </select>
                    <label>Ürün Seç:</label>
                    <select name="urun_id" required>
                        <option value="">-- Ürün Seçin --</option>
                        {% for s in stoklar %}
                        <option value="{{ s.id }}">{{ s.urun_adi }} (Stok: {{ s.stok_miktari }})</option>
                        {% endfor %}
                    </select>
                    <label>Adet / Miktar:</label>
                    <input type="number" step="0.01" name="adet" required placeholder="Örn: 10">
                    <label>Ödeme Türü:</label>
                    <select name="odeme_tipi" required>
                        <option value="Açık Hesap">Açık Hesap (Borçlandır)</option>
                        <option value="Nakit">Nakit</option>
                        <option value="Kredi Kartı">Kredi Kartı</option>
                        <option value="Havale / EFT">Havale / EFT</option>
                    </select>
                    <button type="submit">Faturayı Kaydet ve İşle</button>
                </form>
            </div>
            <div class="box">
                <h3>Kesilen Faturalar Geçmişi (Düzenleme / İptal)</h3>
                <table>
                    <tr><th>ID</th><th>Tür</th><th>Cari</th><th>Ürün</th><th>Tarih</th><th>Ödeme</th><th>Tutar</th><th>İşlem</th></tr>
                    {% for f in faturalar %}
                    <tr>
                        <td>{{ f.id }}</td>
                        <td><b>{{ f.fatura_turu }}</b></td>
                        <td>{{ f.restoran_adi }}</td>
                        <td>{{ f.urun_adi }}</td>
                        <td>{{ f.tarih }}</td>
                        <td>{{ f.odeme_tipi }}</td>
                        <td>{{ "%.2f"|format(f.toplam_tutar) }} TL</td>
                        <td><a href="/fatura_sil/{{ f.id }}" class="btn-sil" onclick="return confirm('Bu faturayı silmek istediğinize emin misiniz?');">İptal Et / Sil</a></td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
        </div>
    </body>
    </html>
    ''', cariler=cariler, stoklar=stoklar, faturalar=faturalar_listesi)

# Fatura İptal / Silme
@app.route('/fatura_sil/<int:fatura_id>')
def fatura_sil(fatura_id):
    conn = get_db()
    fatura = conn.execute("SELECT * FROM satislar WHERE id = ?", (fatura_id,)).fetchone()
    if fatura:
        # Stoğu ve cari bakiyeyi geri alalım (İptal işlemi)
        if fatura['fatura_turu'] == 'Satış Faturası':
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari + ? WHERE id = ?", (fatura['adet'], fatura['urun_id']))
            if fatura['odeme_tipi'] == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye - ? WHERE id = ?", (fatura['toplam_tutar'], fatura['cari_id']))
        else:
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari - ? WHERE id = ?", (fatura['adet'], fatura['urun_id']))

        conn.execute("DELETE FROM satislar WHERE id = ?", (fatura_id,))
        conn.commit()
    conn.close()
    return redirect(url_for('faturalar'))

# 5. Kasa & Tahsilat Modülü
@app.route('/kasa', methods=['GET', 'POST'])
def kasa():
    conn = get_db()
    if request.method == 'POST':
        islem_turu = request.form['islem_turu']
        cari_id = request.form.get('cari_id')
        odeme_tipi = request.form['odeme_tipi']
        tutar = float(request.form['tutar'])
        aciklama = request.form['aciklama']
        tarih = datetime.now().strftime("%Y-%m-%d %H:%M")

        aciklama_detay = f"[{odeme_tipi}] {aciklama}"
        if islem_turu == 'GİRİŞ (Tahsilat)' and cari_id and cari_id != "":
            cari_id = int(cari_id)
            conn.execute("UPDATE cariler SET bakiye = bakiye - ? WHERE id = ?", (tutar, cari_id))
            restoran = conn.execute("SELECT restoran_adi FROM cariler WHERE id = ?", (cari_id,)).fetchone()
            aciklama_detay = f"Tahsilat ({odeme_tipi}): {restoran['restoran_adi']} - {aciklama}"

        conn.execute("INSERT INTO kasa (tarih, islem_turu, tutar, aciklama) VALUES (?, ?, ?, ?)",
                     (tarih, islem_turu, tutar, aciklama_detay))
        conn.commit()
        return redirect(url_for('kasa'))

    cariler = conn.execute("SELECT * FROM cariler").fetchall()
    kasa_listesi = conn.execute("SELECT * FROM kasa ORDER BY id DESC").fetchall()
    toplam_giren = conn.execute("SELECT SUM(tutar) FROM kasa WHERE islem_turu = 'GİRİŞ (Tahsilat)'").fetchone()[0] or 0.0
    toplam_cikan = conn.execute("SELECT SUM(tutar) FROM kasa WHERE islem_turu = 'ÇIKIŞ (Ödeme)'").fetchone()[0] or 0.0
    net_kasa = toplam_giren - toplam_cikan
    conn.close()

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Kasa & Tahsilat - ADG ERP</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; margin: 0; padding: 0; }
            .sidebar { width: 260px; background: #1e293b; color: white; position: fixed; height: 100%; padding: 20px; box-sizing: border-box; }
            .sidebar h2 { color: #f59e0b; text-align: center; font-size: 26px; margin-bottom: 5px; }
            .sidebar p { text-align: center; color: #94a3b8; font-size: 14px; margin-top: 0; }
            .sidebar a { display: block; color: #cbd5e1; padding: 12px 15px; text-decoration: none; border-radius: 6px; margin-bottom: 8px; font-weight: 600; }
            .sidebar a:hover { background: #334155; color: white; }
            .main { margin-left: 260px; padding: 40px; box-sizing: border-box; }
            .box { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 25px; }
            select, input { width: 100%; padding: 10px; margin: 6px 0 15px 0; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; }
            button { background: #10b981; color: white; padding: 10px 20px; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
            button:hover { background: #059669; }
            table { width: 100%; border-collapse: collapse; margin-top: 15px; }
            th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
            th { background: #f8fafc; color: #475569; }
        </style>
    </head>
    <body>
        <div class="sidebar">
            <h2>ADG ERP</h2>
            <p>Hidayet Adıgüzel</p>
            <hr style="border-color: #334155; margin: 20px 0;">
            <a href="/">🏠 Kontrol Paneli</a>
            <a href="/cariler">👥 Restoranlar (Cariler)</a>
            <a href="/stoklar">📦 Stok & Ürünler</a>
            <a href="/faturalar">🧾 Fatura Yönetimi</a>
            <a href="/kasa" style="background: #334155; color: white;">💰 Kasa & Tahsilat</a>
            <a href="/raporlar">📊 Raporlar</a>
        </div>
        <div class="main">
            <h1>Kasa ve Tahsilat Yönetimi (Net Kasa: {{ "%.2f"|format(net_kasa) }} TL)</h1>
            <div class="box">
                <h3>Tahsilat Al / Kasa İşlemi Gir</h3>
                <form method="POST">
                    <label>İşlem Türü:</label>
                    <select name="islem_turu" required>
                        <option value="GİRİŞ (Tahsilat)">GİRİŞ (Restorandan Tahsilat Al)</option>
                        <option value="ÇIKIŞ (Ödeme)">ÇIKIŞ (Gider / Ödeme Yap)</option>
                    </select>
                    <label>Ödeme Türü:</label>
                    <select name="odeme_tipi" required>
                        <option value="Nakit">Nakit</option>
                        <option value="Kredi Kartı">Kredi Kartı</option>
                        <option value="Havale / EFT">Havale / EFT</option>
                    </select>
                    <label>İlgili Restoran (Tahsilat ise seçin):</label>
                    <select name="cari_id">
                        <option value="">-- Restoran Seçiniz (Opsiyonel) --</option>
                        {% for c in cariler %}
                        <option value="{{ c.id }}">{{ c.restoran_adi }} (Borç: {{ "%.2f"|format(c.bakiye) }} TL)</option>
                        {% endfor %}
                    </select>
                    <label>Tutar (TL):</label>
                    <input type="number" step="0.01" name="tutar" required placeholder="0.00">
                    <label>Açıklama:</label>
                    <input type="text" name="aciklama" placeholder="Örn: Elden nakit tahsilat">
                    <button type="submit">İşlemi Kaydet</button>
                </form>
            </div>
            <div class="box">
                <h3>Kasa Hareketleri Geçmişi</h3>
                <table>
                    <tr><th>ID</th><th>Tarih</th><th>İşlem Türü</th><th>Tutar</th><th>Açıklama</th></tr>
                    {% for k in kasa %}
                    <tr>
                        <td>{{ k.id }}</td>
                        <td>{{ k.tarih }}</td>
                        <td style="font-weight: bold; color: {% if 'GİRİŞ' in k.islem_turu %}#10b981{% else %}#dc2626{% endif %};">{{ k.islem_turu }}</td>
                        <td>{{ k.tutar }} TL</td>
                        <td>{{ k.aciklama }}</td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
        </div>
    </body>
    </html>
    ''', cariler=cariler, kasa=kasa_listesi, net_kasa=net_kasa)

# 6. Raporlar Modülü
@app.route('/raporlar')
def raporlar():
    conn = get_db()
    toplam_alacak = conn.execute("SELECT SUM(bakiye) FROM cariler").fetchone()[0] or 0.0
    toplam_stok_maliyeti = conn.execute("SELECT SUM(stok_miktari * alis_fiyati) FROM stoklar").fetchone()[0] or 0.0
    en_cok_satanlar = conn.execute("""
        SELECT stoklar.urun_adi, SUM(satislar.adet) as toplam_adet
        FROM satislar
        JOIN stoklar ON satislar.urun_id = stoklar.id
        WHERE satislar.fatura_turu = 'Satış Faturası'
        GROUP BY stoklar.urun_adi
        ORDER BY toplam_adet DESC
    """).fetchall()
    conn.close()

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Raporlar - ADG ERP</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; margin: 0; padding: 0; }
            .sidebar { width: 260px; background: #1e293b; color: white; position: fixed; height: 100%; padding: 20px; box-sizing: border-box; }
            .sidebar h2 { color: #f59e0b; text-align: center; font-size: 26px; margin-bottom: 5px; }
            .sidebar p { text-align: center; color: #94a3b8; font-size: 14px; margin-top: 0; }
            .sidebar a { display: block; color: #cbd5e1; padding: 12px 15px; text-decoration: none; border-radius: 6px; margin-bottom: 8px; font-weight: 600; }
            .sidebar a:hover { background: #334155; color: white; }
            .main { margin-left: 260px; padding: 40px; box-sizing: border-box; }
            .box { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 25px; }
            table { width: 100%; border-collapse: collapse; margin-top: 15px; }
            th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
            th { background: #f8fafc; color: #475569; }
        </style>
    </head>
    <body>
        <div class="sidebar">
            <h2>ADG ERP</h2>
            <p>Hidayet Adıgüzel</p>
            <hr style="border-color: #334155; margin: 20px 0;">
            <a href="/">🏠 Kontrol Paneli</a>
            <a href="/cariler">👥 Cari Yönetimi</a>
            <a href="/stoklar">📦 Stok & Ürünler</a>
            <a href="/faturalar">🧾 Fatura Yönetimi</a>
            <a href="/kasa">💰 Kasa & Tahsilat</a>
            <a href="/bankalar">🏛️ Banka Hesapları</a>
            <a href="/raporlar" style="background: #334155; color: white;">📊 Raporlar</a>
        </div>
        <div class="main">
            <h1>Finansal ve İş Raporları</h1>
            <div class="box">
                <h3>Genel Durum Özeti</h3>
                <p><b>Toplam Alacak (Restoranlardan Beklenen):</b> <span style="color: #dc2626; font-size: 18px; font-weight: bold;">{{ "%.2f"|format(toplam_alacak) }} TL</span></p>
                <p><b>Depodaki Ürünlerin Maliyet Değeri:</b> <span style="color: #3b82f6; font-size: 18px; font-weight: bold;">{{ "%.2f"|format(toplam_stok_maliyeti) }} TL</span></p>
            </div>
            <div class="box">
                <h3>Ürün Satış Raporu (En Çok Satanlar)</h3>
                <table>
                    <tr><th>Ürün Adı</th><th>Toplam Satılan Adet</th></tr>
                    {% for e in en_cok_satanlar %}
                    <tr><td>{{ e.urun_adi }}</td><td>{{ e.toplam_adet }}</td></tr>
                    {% endfor %}
                </table>
            </div>
        </div>
    </body>
    </html>
    ''', toplam_alacak=toplam_alacak, toplam_stok_maliyeti=toplam_stok_maliyeti, en_cok_satanlar=en_cok_satanlar)

# 7. Banka Modülü
@app.route('/bankalar', methods=['GET', 'POST'])
def bankalar():
    conn = get_db()
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'yeni_banka':
            banka_adi = request.form['banka_adi']
            hesap_adi = request.form['hesap_adi']
            iban = request.form['iban']
            bakiye = float(request.form['bakiye'] or 0.0)
            conn.execute("INSERT INTO bankalar (banka_adi, hesap_adi, iban, bakiye) VALUES (?, ?, ?, ?)",
                         (banka_adi, hesap_adi, iban, bakiye))
            conn.commit()
        elif action == 'para_islem':
            banka_id = int(request.form['banka_id'])
            islem_turu = request.form['islem_turu']
            tutar = float(request.form['tutar'])
            aciklama = request.form['aciklama']
            tarih = datetime.now().strftime("%Y-%m-%d %H:%M")

            if islem_turu == 'GİRİŞ (Para Yatırma)':
                conn.execute("UPDATE bankalar SET bakiye = bakiye + ? WHERE id = ?", (tutar, banka_id))
            else:
                conn.execute("UPDATE bankalar SET bakiye = bakiye - ? WHERE id = ?", (tutar, banka_id))

            conn.execute("INSERT INTO banka_hareketleri (banka_id, tarih, islem_turu, tutar, aciklama) VALUES (?, ?, ?, ?, ?)",
                         (banka_id, tarih, islem_turu, tutar, aciklama))
            conn.commit()

        return redirect(url_for('bankalar'))

    bankalar_listesi = conn.execute("SELECT * FROM bankalar").fetchall()
    hareketler_listesi = conn.execute("""
        SELECT bh.*, b.banka_adi, b.hesap_adi
        FROM banka_hareketleri bh
        JOIN bankalar b ON bh.banka_id = b.id
        ORDER BY bh.id DESC
    """).fetchall()
    toplam_banka_bakiye = conn.execute("SELECT SUM(bakiye) FROM bankalar").fetchone()[0] or 0.0
    conn.close()

    return render_template_string('''
    <!DOCTYPE html>
    <html lang="tr">
    <head>
        <meta charset="UTF-8">
        <title>Banka Hesapları - ADG ERP</title>
        <style>
            body { font-family: 'Segoe UI', Tahoma, sans-serif; background: #f0f2f5; margin: 0; padding: 0; }
            .sidebar { width: 260px; background: #1e293b; color: white; position: fixed; height: 100%; padding: 20px; box-sizing: border-box; }
            .sidebar h2 { color: #f59e0b; text-align: center; font-size: 26px; margin-bottom: 5px; }
            .sidebar p { text-align: center; color: #94a3b8; font-size: 14px; margin-top: 0; }
            .sidebar a { display: block; color: #cbd5e1; padding: 12px 15px; text-decoration: none; border-radius: 6px; margin-bottom: 8px; font-weight: 600; }
            .sidebar a:hover { background: #334155; color: white; }
            .main { margin-left: 260px; padding: 40px; box-sizing: border-box; }
            .box { background: white; padding: 25px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 25px; }
            select, input { width: 100%; padding: 10px; margin: 6px 0 15px 0; border: 1px solid #cbd5e1; border-radius: 6px; box-sizing: border-box; }
            button { background: #3b82f6; color: white; padding: 10px 20px; border: none; border-radius: 6px; cursor: pointer; font-weight: bold; }
            button:hover { background: #2563eb; }
            table { width: 100%; border-collapse: collapse; margin-top: 15px; }
            th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
            th { background: #f8fafc; color: #475569; }
        </style>
    </head>
    <body>
        <div class="sidebar">
            <h2>ADG ERP</h2>
            <p>Hidayet Adıgüzel</p>
            <hr style="border-color: #334155; margin: 20px 0;">
            <a href="/">🏠 Kontrol Paneli</a>
            <a href="/cariler">👥 Cari Yönetimi</a>
            <a href="/stoklar">📦 Stok & Ürünler</a>
            <a href="/faturalar">🧾 Fatura Yönetimi</a>
            <a href="/kasa">💰 Kasa & Tahsilat</a>
            <a href="/bankalar" style="background: #334155; color: white;">🏛️ Banka Hesapları</a>
            <a href="/raporlar">📊 Raporlar</a>
        </div>
        <div class="main">
            <h1>Banka Hesapları ve İşlemleri (Toplam Banka Bakiyesi: {{ "%.2f"|format(toplam_banka_bakiye) }} TL)</h1>

            <div class="box">
                <h3>Yeni Banka Hesabı Ekle</h3>
                <form method="POST">
                    <input type="hidden" name="action" value="yeni_banka">
                    <label>Banka Adı:</label>
                    <input type="text" name="banka_adi" required placeholder="Örn: Garanti BBVA">
                    <label>Hesap / Şube Adı:</label>
                    <input type="text" name="hesap_adi" required placeholder="Örn: Merkez Şube Ticari Hesap">
                    <label>IBAN:</label>
                    <input type="text" name="iban" placeholder="TR...">
                    <label>Açılış Bakiyesi:</label>
                    <input type="number" step="0.01" name="bakiye" value="0.0">
                    <button type="submit">Bankayı Kaydet</button>
                </form>
            </div>

            <div class="box">
                <h3>Banka Para Yatırma / Çekme İşlemi</h3>
                <form method="POST">
                    <input type="hidden" name="action" value="para_islem">
                    <label>Banka Hesabı Seç:</label>
                    <select name="banka_id" required>
                        <option value="">-- Banka Seçin --</option>
                        {% for b in bankalar_listesi %}
                        <option value="{{ b.id }}">{{ b.banka_adi }} - {{ b.hesap_adi }} (Bakiye: {{ "%.2f"|format(b.bakiye) }} TL)</option>
                        {% endfor %}
                    </select>
                    <label>İşlem Türü:</label>
                    <select name="islem_turu" required>
                        <option value="GİRİŞ (Para Yatırma)">GİRİŞ (Para Yatırma / Tahsilat Gelen)</option>
                        <option value="ÇIKIŞ (Para Çekme/Ödeme)">ÇIKIŞ (Para Çekme / Ödeme Gönderilen)</option>
                    </select>
                    <label>Tutar (TL):</label>
                    <input type="number" step="0.01" name="tutar" required placeholder="0.00">
                    <label>Açıklama:</label>
                    <input type="text" name="aciklama" required placeholder="Örn: Havale tahsilat">
                    <button type="submit" style="background: #10b981;">İşlemi Kaydet</button>
                </form>
            </div>

            <div class="box">
                <h3>Kayıtlı Banka Hesapları</h3>
                <table>
                    <tr><th>Banka Adı</th><th>Hesap Adı</th><th>IBAN</th><th>Güncel Bakiye</th></tr>
                    {% for b in bankalar_listesi %}
                    <tr>
                        <td><b>{{ b.banka_adi }}</b></td>
                        <td>{{ b.hesap_adi }}</td>
                        <td>{{ b.iban }}</td>
                        <td style="color: #2563eb; font-weight: bold;">{{ "%.2f"|format(b.bakiye) }} TL</td>
                    </tr>
                    {% endfor %}
                </table>
            </div>

            <div class="box">
                <h3>Banka Hesap Hareketleri</h3>
                <table>
                    <tr><th>Tarih</th><th>Banka</th><th>İşlem Türü</th><th>Tutar</th><th>Açıklama</th></tr>
                    {% for h in hareketler_listesi %}
                    <tr>
                        <td>{{ h.tarih }}</td>
                        <td>{{ h.banka_adi }} ({{ h.hesap_adi }})</td>
                        <td style="color: {% if 'GİRİŞ' in h.islem_turu %}#10b981{% else %}#dc2626{% endif %}; font-weight: bold;">{{ h.islem_turu }}</td>
                        <td>{{ "%.2f"|format(h.tutar) }} TL</td>
                        <td>{{ h.aciklama }}</td>
                    </tr>
                    {% endfor %}
                </table>
            </div>
        </div>
    </body>
    </html>
    ''', bankalar_listesi=bankalar_listesi, hareketler_listesi=hareketler_listesi, toplam_banka_bakiye=toplam_banka_bakiye)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
