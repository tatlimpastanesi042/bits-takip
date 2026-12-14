from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
import re
from datetime import datetime
from security.assistant import parse_smart_command

app = Flask(__name__)
app.secret_key = 'adg_erp_secret_key'
DB_PATH = r"C:\Users\Hp\claude-deneme\adg_muhasebe.db"

# Güvenlik Başlıkları Middleware
@app.after_request
def add_security_headers(response):
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    return response

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.template_filter('trpara')
def trpara_filter(value):
    try:
        val = float(value)
    except:
        val = 0.0
    s = f"{val:,.2f}"
    s = s.replace(',', 'X').replace('.', ',').replace('X', '.')
    return s

def tablo_guncelle():
    conn = get_db()
    try:
        conn.execute("ALTER TABLE cariler ADD COLUMN grup TEXT DEFAULT 'MÜŞTERİ'")
    except:
        pass
    try:
        conn.execute("ALTER TABLE cariler ADD COLUMN vergi_no TEXT DEFAULT ''")
    except:
        pass
    try:
        conn.execute("ALTER TABLE satislar ADD COLUMN odeme_tipi TEXT DEFAULT 'Açık Hesap'")
    except:
        pass
    try:
        conn.execute("ALTER TABLE satislar ADD COLUMN fatura_turu TEXT DEFAULT 'Satış Faturası'")
    except:
        pass
    try:
        conn.execute("ALTER TABLE satislar ADD COLUMN bakiye_etkiledi INTEGER DEFAULT 0")
    except:
        pass
    try:
        conn.execute("ALTER TABLE kasa ADD COLUMN cari_id INTEGER")
    except:
        pass
    try:
        conn.execute("ALTER TABLE kasa ADD COLUMN fatura_id INTEGER")
    except:
        pass
    try:
        conn.execute("ALTER TABLE stoklar ADD COLUMN koli_ici REAL DEFAULT 1.0")
    except:
        pass
    try:
        conn.execute("ALTER TABLE satislar ADD COLUMN carpan REAL DEFAULT 1.0")
    except:
        pass
    try:
        conn.execute("ALTER TABLE satislar ADD COLUMN banka_id INTEGER")
    except:
        pass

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
            CREATE TABLE IF NOT EXISTS gider_kalemleri (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kalem_adi TEXT NOT NULL UNIQUE
            )
        """)
        # Varsayılan masraf kalemlerini ekle
        varsayilanlar = [
            'İşçilik Gideri', 'Araç Bakım / Akaryakıt', 'Elektrik Gideri',
            'Su Gideri', 'Doğalgaz Gideri', 'Kira Gideri',
            'Hammadde Alımı (Un/Yağ/Ceviz vb.)', 'Diğer Genel Giderler'
        ]
        for v in varsayilanlar:
            try:
                conn.execute("INSERT INTO gider_kalemleri (kalem_adi) VALUES (?)", (v,))
            except:
                pass
    except:
        pass

    # Eski kasa kayıtları için tek seferlik eşleştirme (cari_id IS NULL VE açıklama "Tahsilat" ile başlayanlar)
    kasa_kayitlari = conn.execute("SELECT id, aciklama FROM kasa WHERE cari_id IS NULL AND aciklama LIKE 'Tahsilat%'").fetchall()
    tum_cariler = conn.execute("SELECT id, restoran_adi FROM cariler").fetchall()
    eslesen = 0
    eslesmeyen = 0
    for k in kasa_kayitlari:
        match = re.search(r"Cari ID:\s*(\d+)", k['aciklama'])
        if match:
            c_id = int(match.group(1))
            conn.execute("UPDATE kasa SET cari_id = ? WHERE id = ?", (c_id, k['id']))
            eslesen += 1
        else:
            bulundu = False
            for c in tum_cariler:
                if f": {c['restoran_adi']} -" in k['aciklama']:
                    conn.execute("UPDATE kasa SET cari_id = ? WHERE id = ?", (c['id'], k['id']))
                    eslesen += 1
                    bulundu = True
                    break
            if not bulundu:
                eslesmeyen += 1

    # Çek/Senet Tablosu
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cek_senet (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cari_id INTEGER,
            evrak_turu TEXT,
            islem_turu TEXT,
            vade_tarihi DATE,
            tutar REAL,
            asil_borclu TEXT,
            durum TEXT,
            FOREIGN KEY(cari_id) REFERENCES cariler(id)
        )
    """)
    # Üretim Reçete Tablosu
    conn.execute("""
        CREATE TABLE IF NOT EXISTS uretim_recete (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            urun_adi TEXT,
            malzeme_listesi TEXT,
            maliyet REAL
        )
    """)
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
    toplam_alacak = conn.execute("SELECT SUM(bakiye) FROM cariler WHERE bakiye > 0").fetchone()[0] or 0.0
    toplam_borc = conn.execute("SELECT SUM(bakiye) FROM cariler WHERE bakiye < 0").fetchone()[0] or 0.0
    conn.close()
    return render_template('index.html', cari_sayisi=cari_sayisi, stok_sayisi=stok_sayisi, toplam_satis=toplam_satis, toplam_tahsilat=toplam_tahsilat, toplam_alacak=toplam_alacak, toplam_borc=toplam_borc)

# 2. Cari Yönetimi
@app.route('/cariler', methods=['GET', 'POST'])
def cariler():
    conn = get_db()
    if request.method == 'POST':
        grup = request.form.get('grup', 'MÜŞTERİ')
        restoran_adi = request.form['restoran_adi']
        yetkili_kisi = request.form['yetkili_kisi']
        telefon = request.form['telefon']
        vergi_no = request.form.get('vergi_no', '')
        adres = request.form['adres']
        conn.execute("INSERT INTO cariler (restoran_adi, yetkili_kisi, telefon, adres, grup, vergi_no) VALUES (?, ?, ?, ?, ?, ?)",
                     (restoran_adi, yetkili_kisi, telefon, adres, grup, vergi_no))
        conn.commit()
        return redirect(url_for('cariler'))

    cariler_listesi = conn.execute("SELECT * FROM cariler").fetchall()
    conn.close()
    return render_template('cariler.html', cariler=cariler_listesi)

@app.route('/smart_assistant', methods=['POST'])
def smart_assistant():
    command = request.form.get('command', '')
    result = parse_smart_command(command)

    if result.get("status") == "error":
        flash(result.get("message", "Komut işlenemedi."), "error")
    else:
        conn = get_db()
        if result["action"] == "create_cari":
            conn.execute("INSERT INTO cariler (restoran_adi) VALUES (?)", (result["cari_adi"],))
            conn.commit()
            flash(f"Cari '{result['cari_adi']}' başarıyla oluşturuldu.", "success")
        elif result["action"] == "create_fatura":
            # Basit bir satış işlemi (stok, fatura vb. karmaşık olabilir, basitleştiriyoruz)
            # cari adından id bul
            cari = conn.execute("SELECT id FROM cariler WHERE restoran_adi = ?", (result["cari_adi"],)).fetchone()
            if cari:
                conn.execute("INSERT INTO satislar (cari_id, aciklama, toplam_tutar) VALUES (?, ?, ?)",
                             (cari['id'], f"{result['miktar']} adet {result['urun']}", float(result['tutar'])))
                conn.commit()
                flash(f"Fatura başarıyla oluşturuldu.", "success")
            else:
                flash(f"Cari '{result['cari_adi']}' bulunamadı.", "error")
        conn.close()
    return redirect(url_for('index'))

@app.route('/cari_duzenle/<int:cari_id>', methods=['POST'])
def cari_duzenle(cari_id):
    conn = get_db()
    grup = request.form.get('grup', 'MÜŞTERİ')
    restoran_adi = request.form.get('restoran_adi', '').strip()
    yetkili_kisi = request.form.get('yetkili_kisi', '')
    telefon = request.form.get('telefon', '')
    vergi_no = request.form.get('vergi_no', '')
    adres = request.form.get('adres', '')

    if restoran_adi:
        conn.execute("UPDATE cariler SET grup = ?, restoran_adi = ?, yetkili_kisi = ?, telefon = ?, vergi_no = ?, adres = ? WHERE id = ?",
                     (grup, restoran_adi, yetkili_kisi, telefon, vergi_no, adres, cari_id))
        conn.commit()
    conn.close()
    return redirect(url_for('cariler'))

def cari_duzenle(cari_id):
    conn = get_db()
    grup = request.form.get('grup', 'MÜŞTERİ')
    restoran_adi = request.form.get('restoran_adi', '').strip()
    yetkili_kisi = request.form.get('yetkili_kisi', '')
    telefon = request.form.get('telefon', '')
    vergi_no = request.form.get('vergi_no', '')
    adres = request.form.get('adres', '')

    if restoran_adi:
        conn.execute("UPDATE cariler SET grup = ?, restoran_adi = ?, yetkili_kisi = ?, telefon = ?, vergi_no = ?, adres = ? WHERE id = ?",
                     (grup, restoran_adi, yetkili_kisi, telefon, vergi_no, adres, cari_id))
        conn.commit()
    conn.close()
    return redirect(url_for('cariler'))

@app.route('/cari_sil/<int:cari_id>', methods=['POST'])
def cari_sil(cari_id):
    conn = get_db()
    # satislar, kasa tablolarında hareket var mı VEYA bakiye sıfırdan farklı mı kontrol et
    satis_sayisi = conn.execute("SELECT COUNT(*) FROM satislar WHERE cari_id = ?", (cari_id,)).fetchone()[0]
    kasa_sayisi = conn.execute("SELECT COUNT(*) FROM kasa WHERE cari_id = ?", (cari_id,)).fetchone()[0]
    bakiye = conn.execute("SELECT bakiye FROM cariler WHERE id = ?", (cari_id,)).fetchone()[0] or 0.0

    if satis_sayisi > 0 or kasa_sayisi > 0 or bakiye != 0:
        conn.close()
        return "Bu carinin hareketleri var, silinemez", 400

    conn.execute("DELETE FROM cariler WHERE id = ?", (cari_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('cariler'))

@app.route('/api/cari/<int:cari_id>')
def api_cari_detay(cari_id):
    conn = get_db()
    cari = conn.execute("SELECT * FROM cariler WHERE id = ?", (cari_id,)).fetchone()
    conn.close()
    if cari:
        return dict(cari)
    return {}, 404

# Cari Hareketleri API Endpoint
@app.route('/api/cari_hareketleri/<int:cari_id>')
def api_cari_hareketleri(cari_id):
    conn = get_db()
    # Doğrudan cari_id ile sorgula (satislar ve kasa)
    satislar = conn.execute("""
        SELECT s.tarih, 'FAT-' || s.id as evrak_no,
               CASE WHEN s.odeme_tipi = 'Açık Hesap' AND s.fatura_turu = 'Satış Faturası' THEN s.tarih ELSE '' END as vade,
               s.odeme_tipi,
               st.urun_adi || ' (' || s.adet || ' ' || COALESCE(st.birim,'Adet') || ')' as aciklama,
               CASE WHEN s.fatura_turu = 'Satış Faturası' THEN s.toplam_tutar ELSE 0 END as borc,
               CASE WHEN s.fatura_turu = 'Alış Faturası' THEN s.toplam_tutar ELSE 0 END as alacak
        FROM satislar s
        JOIN stoklar st ON s.urun_id = st.id
        WHERE s.cari_id = ?
    """, (cari_id,)).fetchall()

    kasa_hareketleri = conn.execute("""
        SELECT tarih, 'KASA-' || id as evrak_no, '' as vade, islem_turu as odeme_tipi,
               aciklama,
               CASE WHEN islem_turu LIKE 'ÇIKIŞ%' THEN tutar ELSE 0 END as borc,
               CASE WHEN islem_turu LIKE 'GİRİŞ%' THEN tutar ELSE 0 END as alacak
        FROM kasa
        WHERE cari_id = ?
    """, (cari_id,)).fetchall()

    conn.close()

    hareketler = []
    for s in satislar:
        hareketler.append({
            'tarih': s['tarih'],
            'evrak_no': s['evrak_no'],
            'vade': s['vade'],
            'odeme_sekli': s['odeme_tipi'],
            'aciklama': s['aciklama'],
            'borc': s['borc'],
            'alacak': s['alacak']
        })

    for k in kasa_hareketleri:
        hareketler.append({
            'tarih': k['tarih'],
            'evrak_no': k['evrak_no'],
            'vade': k['vade'],
            'odeme_sekli': k['odeme_tipi'],
            'aciklama': k['aciklama'],
            'borc': k['borc'],
            'alacak': k['alacak']
        })

    hareketler.sort(key=lambda x: x['tarih'], reverse=True)
    return {'hareketler': hareketler}

# Cari Ekstresi (Eski sayfa uyumluluğu)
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
    return render_template('cari_ekstre.html', cari=cari, satislar=satislar)

# 3. Stok Yönetimi
@app.route('/stoklar', methods=['GET', 'POST'])
def stoklar():
    conn = get_db()
    if request.method == 'POST':
        urun_adi = request.form['urun_adi'].strip()
        birim = request.form['birim']
        alis_fiyati = float(request.form['alis_fiyati'] or 0)
        satis_fiyati = float(request.form['satis_fiyati'] or 0)
        stok_miktari = float(request.form['stok_miktari'] or 0)

        koli_ici_str = request.form.get('koli_ici', '').strip()
        if koli_ici_str == '':
            koli_ici = 1.0
        else:
            try:
                koli_ici = float(koli_ici_str)
            except ValueError:
                conn.close()
                flash("Çuval / Koli içi miktar geçersiz.")
                return redirect(url_for('stoklar'))

        if koli_ici <= 0:
            conn.close()
            flash("Çuval / Koli içi miktar 0'dan büyük olmalıdır.")
            return redirect(url_for('stoklar'))

        # Aynı ürün adıyla kayıt var mı kontrol et (büyük/küçük harf duyarsız)
        mevcut = conn.execute("SELECT COUNT(*) FROM stoklar WHERE LOWER(urun_adi) = LOWER(?)", (urun_adi,)).fetchone()[0]
        if mevcut > 0:
            conn.close()
            flash("Bu ürün zaten var, listeden stok girişi yapın.")
            return redirect(url_for('stoklar'))

        conn.execute("INSERT INTO stoklar (urun_adi, birim, alis_fiyati, satis_fiyati, stok_miktari, koli_ici) VALUES (?, ?, ?, ?, ?, ?)",
                     (urun_adi, birim, alis_fiyati, satis_fiyati, stok_miktari, koli_ici))
        conn.commit()
        flash("Stok kartı başarıyla eklendi.")
        return redirect(url_for('stoklar'))

    stoklar_listesi = conn.execute("SELECT * FROM stoklar").fetchall()
    conn.close()
    return render_template('stoklar.html', stoklar=stoklar_listesi)

@app.route('/stok_sil/<int:stok_id>', methods=['POST'])
def stok_sil(stok_id):
    conn = get_db()
    # Satış veya alış faturasında kullanılmış mı kontrol et
    satis_sayisi = conn.execute("SELECT COUNT(*) FROM satislar WHERE urun_id = ?", (stok_id,)).fetchone()[0]
    if satis_sayisi > 0:
        conn.close()
        flash("Bu stok kartının fatura hareketleri var, silinemez!")
        return redirect(url_for('stoklar'))

    conn.execute("DELETE FROM stoklar WHERE id = ?", (stok_id,))
    conn.commit()
    conn.close()
    flash("Stok kartı başarıyla silindi.")
    return redirect(url_for('stoklar'))
def stok_hareket(stok_id):
    conn = get_db()
    try:
        miktar = float(request.form.get('miktar', 0))
    except ValueError:
        conn.close()
        flash("Geçersiz miktar değeri.")
        return redirect(url_for('stoklar'))

    if miktar == 0:
        conn.close()
        flash("Miktar 0 olamaz.")
        return redirect(url_for('stoklar'))

    stok = conn.execute("SELECT * FROM stoklar WHERE id = ?", (stok_id,)).fetchone()
    if not stok:
        conn.close()
        flash("Stok kartı bulunamadı.")
        return redirect(url_for('stoklar'))

    conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari + ? WHERE id = ?", (miktar, stok_id))
    conn.commit()
    conn.close()
    flash("Stok miktarı güncellendi.")
    return redirect(url_for('stoklar'))

@app.route('/stok_duzenle/<int:stok_id>', methods=['POST'])
def stok_duzenle(stok_id):
    conn = get_db()
    stok = conn.execute("SELECT * FROM stoklar WHERE id = ?", (stok_id,)).fetchone()
    if not stok:
        conn.close()
        flash("Stok kartı bulunamadı.")
        return redirect(url_for('stoklar'))

    urun_adi = request.form.get('urun_adi', '').strip()
    if not urun_adi:
        conn.close()
        flash("Ürün adı boş olamaz.")
        return redirect(url_for('stoklar'))

    # Aynı isimde başka kart var mı (kendisi hariç, büyük/küçük harf duyarsız)
    mevcut = conn.execute("SELECT COUNT(*) FROM stoklar WHERE LOWER(urun_adi) = LOWER(?) AND id != ?", (urun_adi, stok_id)).fetchone()[0]
    if mevcut > 0:
        conn.close()
        flash("Bu isimde başka bir stok kartı zaten var.")
        return redirect(url_for('stoklar'))

    birim = request.form.get('birim', '')

    try:
        alis_fiyati = float(request.form.get('alis_fiyati', 0) or 0)
        satis_fiyati = float(request.form.get('satis_fiyati', 0) or 0)
    except ValueError:
        conn.close()
        flash("Fiyatlar geçerli bir sayı olmalıdır.")
        return redirect(url_for('stoklar'))

    if alis_fiyati < 0 or satis_fiyati < 0:
        conn.close()
        flash("Fiyatlar negatif olamaz.")
        return redirect(url_for('stoklar'))

    koli_ici_str = request.form.get('koli_ici', '').strip()
    if koli_ici_str == '':
        koli_ici = 1.0
    else:
        try:
            koli_ici = float(koli_ici_str)
        except ValueError:
            conn.close()
            flash("Çuval / Koli içi miktar geçersiz.")
            return redirect(url_for('stoklar'))

    if koli_ici <= 0:
        conn.close()
        flash("Çuval / Koli içi miktar 0'dan büyük olmalıdır.")
        return redirect(url_for('stoklar'))

    conn.execute("""
        UPDATE stoklar
        SET urun_adi = ?, birim = ?, alis_fiyati = ?, satis_fiyati = ?, koli_ici = ?
        WHERE id = ?
    """, (urun_adi, birim, alis_fiyati, satis_fiyati, koli_ici, stok_id))
    conn.commit()
    conn.close()
    flash("Stok kartı güncellendi.")
    return redirect(url_for('stoklar'))

# 4. Fatura Yönetimi
@app.route('/faturalar', methods=['GET', 'POST'])
def faturalar():
    conn = get_db()
    if request.method == 'POST':
        cari_id = int(request.form['cari_id'])
        urun_id = int(request.form['urun_id'])
        adet = float(request.form['adet'])
        odeme_tipi = request.form['odeme_tipi']
        fatura_turu = request.form['fatura_turu']
        banka_id_val = request.form.get('banka_id')
        banka_id = int(banka_id_val) if banka_id_val and banka_id_val != '' else None
        tarih = datetime.now().strftime("%Y-%m-%d %H:%M")

        urun = conn.execute("SELECT * FROM stoklar WHERE id = ?", (urun_id,)).fetchone()
        if not urun:
            conn.close()
            return "Ürün bulunamadı", 400

        koli_ici = urun['koli_ici'] if urun['koli_ici'] and urun['koli_ici'] > 0 else 1.0
        gercek_miktar = adet * koli_ici

        if fatura_turu == 'Satış Faturası':
            tutar = adet * urun['satis_fiyati']
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari - ? WHERE id = ?", (gercek_miktar, urun_id))

            conn.execute("INSERT INTO satislar (cari_id, urun_id, tarih, adet, toplam_tutar, odeme_tipi, fatura_turu, bakiye_etkiledi, banka_id) VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?)",
                         (cari_id, urun_id, tarih, adet, tutar, odeme_tipi, fatura_turu, banka_id))
            yeni_fatura_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

            if odeme_tipi == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye + ? WHERE id = ?", (tutar, cari_id))
            elif odeme_tipi in ['Kredi Kartı', 'Havale / EFT'] and banka_id:
                conn.execute("UPDATE bankalar SET bakiye = bakiye + ? WHERE id = ?", (tutar, banka_id))
                conn.execute("INSERT INTO banka_hareketleri (banka_id, tarih, islem_turu, tutar, aciklama) VALUES (?, ?, ?, ?, ?)",
                             (banka_id, tarih, 'GİRİŞ (Para Yatırma)', tutar, f"Satış Faturası ({odeme_tipi}) - Fatura ID: {yeni_fatura_id}"))
            else:
                conn.execute("INSERT INTO kasa (tarih, islem_turu, tutar, aciklama, cari_id, fatura_id) VALUES (?, ?, ?, ?, ?, ?)",
                             (tarih, 'GİRİŞ (Tahsilat)', tutar, f"Satış ({odeme_tipi}) - Cari ID: {cari_id}", cari_id, yeni_fatura_id))
        else:
            tutar = adet * urun['alis_fiyati']
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari + ? WHERE id = ?", (gercek_miktar, urun_id))
            bakiye_etkiledi = 0
            if odeme_tipi == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye - ? WHERE id = ?", (tutar, cari_id))
                bakiye_etkiledi = 1

            conn.execute("INSERT INTO satislar (cari_id, urun_id, tarih, adet, toplam_tutar, odeme_tipi, fatura_turu, bakiye_etkiledi, banka_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (cari_id, urun_id, tarih, adet, tutar, odeme_tipi, fatura_turu, bakiye_etkiledi, banka_id))
            yeni_fatura_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

            if odeme_tipi in ['Kredi Kartı', 'Havale / EFT'] and banka_id:
                conn.execute("UPDATE bankalar SET bakiye = bakiye - ? WHERE id = ?", (tutar, banka_id))
                conn.execute("INSERT INTO banka_hareketleri (banka_id, tarih, islem_turu, tutar, aciklama) VALUES (?, ?, ?, ?, ?)",
                             (banka_id, tarih, 'ÇIKIŞ (Para Çekme)', tutar, f"Alış Faturası ({odeme_tipi}) - Fatura ID: {yeni_fatura_id}"))

        conn.commit()
        return redirect(url_for('faturalar'))

    cariler = conn.execute("SELECT * FROM cariler").fetchall()
    stoklar = conn.execute("SELECT * FROM stoklar").fetchall()
    bankalar = conn.execute("SELECT * FROM bankalar").fetchall()
    faturalar_listesi = conn.execute("""
        SELECT satislar.id, cariler.restoran_adi, stoklar.urun_adi, satislar.tarih, satislar.adet, satislar.toplam_tutar, satislar.odeme_tipi, satislar.fatura_turu, satislar.cari_id, satislar.urun_id, satislar.banka_id
        FROM satislar
        JOIN cariler ON satislar.cari_id = cariler.id
        JOIN stoklar ON satislar.urun_id = stoklar.id
        ORDER BY satislar.id DESC
    """).fetchall()
    conn.close()
    return render_template('faturalar.html', cariler=cariler, stoklar=stoklar, bankalar=bankalar, faturalar=faturalar_listesi)

@app.route('/api/hizli_cari_ekle', methods=['POST'])
def api_hizli_cari_ekle():
    conn = get_db()
    restoran_adi = request.form.get('restoran_adi', '').strip()
    telefon = request.form.get('telefon', '')
    grup = request.form.get('grup', 'MÜŞTERİ')
    if restoran_adi:
        cursor = conn.execute("INSERT INTO cariler (restoran_adi, telefon, grup) VALUES (?, ?, ?)", (restoran_adi, telefon, grup))
        conn.commit()
        yeni_id = cursor.lastrowid
        conn.close()
        return {'success': True, 'id': yeni_id, 'restoran_adi': restoran_adi}
    conn.close()
    return {'success': False}, 400

@app.route('/api/hizli_stok_ekle', methods=['POST'])
def api_hizli_stok_ekle():
    conn = get_db()
    urun_adi = request.form.get('urun_adi', '').strip()
    birim = request.form.get('birim', 'Adet')
    alis_fiyati = float(request.form.get('alis_fiyati') or 0)
    satis_fiyati = float(request.form.get('satis_fiyati') or 0)
    if urun_adi:
        cursor = conn.execute("INSERT INTO stoklar (urun_adi, birim, alis_fiyati, satis_fiyati, stok_miktari) VALUES (?, ?, ?, ?, 0)",
                              (urun_adi, birim, alis_fiyati, satis_fiyati))
        conn.commit()
        yeni_id = cursor.lastrowid
        conn.close()
        return {'success': True, 'id': yeni_id, 'urun_adi': urun_adi, 'satis_fiyati': satis_fiyati, 'alis_fiyati': alis_fiyati}
    conn.close()
    return {'success': False}, 400
@app.route('/fatura_duzenle/<int:fatura_id>', methods=['POST'])
def fatura_duzenle(fatura_id):
    conn = get_db()
    try:
        fatura = conn.execute("SELECT * FROM satislar WHERE id = ?", (fatura_id,)).fetchone()
        if not fatura:
            conn.close()
            return "Fatura bulunamadı", 404

        yeni_cari_id = int(request.form['cari_id'])
        yeni_urun_id = int(request.form['urun_id'])
        yeni_adet = float(request.form['adet'])
        yeni_odeme_tipi = request.form['odeme_tipi']
        yeni_fatura_turu = request.form['fatura_turu']

        # (1) Yeni adet 0 veya daha küçükse işlemi reddet
        if yeni_adet <= 0:
            conn.close()
            flash("Adet 0'dan büyük olmalıdır.")
            return redirect(url_for('faturalar'))

        # (2) Yeni cari_id veritabanında var mı kontrol et, yoksa reddet
        cari_var = conn.execute("SELECT COUNT(*) FROM cariler WHERE id = ?", (yeni_cari_id,)).fetchone()[0]
        if cari_var == 0:
            conn.close()
            flash("Seçilen cari bulunamadı.")
            return redirect(url_for('faturalar'))

        # 3) Fatura türü değiştirilemesin
        if yeni_fatura_turu != fatura['fatura_turu']:
            conn.close()
            flash("Fatura türü değiştirilemez!")
            return redirect(url_for('faturalar'))

        # Eski nakit satış faturası güvenlik kontrolü (fatura_id yoksa)
        if fatura['fatura_turu'] == 'Satış Faturası' and fatura['odeme_tipi'] != 'Açık Hesap':
            kasa_var = conn.execute("SELECT COUNT(*) FROM kasa WHERE fatura_id = ?", (fatura_id,)).fetchone()[0]
            if kasa_var == 0:
                conn.close()
                flash("Bu fatura düzeltilemez, silip yeniden kesiniz.")
                return redirect(url_for('faturalar'))

        # Birim fiyat ve tutar hesaplama
        if yeni_urun_id == fatura['urun_id']:
            eski_birim_fiyat = (fatura['toplam_tutar'] / fatura['adet']) if fatura['adet'] > 0 else 0
            yeni_tutar = yeni_adet * eski_birim_fiyat
        else:
            urun_yeni = conn.execute("SELECT * FROM stoklar WHERE id = ?", (yeni_urun_id,)).fetchone()
            if not urun_yeni:
                conn.close()
                return "Yeni ürün bulunamadı", 400
            if yeni_fatura_turu == 'Satış Faturası':
                yeni_tutar = yeni_adet * urun_yeni['satis_fiyati']
            else:
                yeni_tutar = yeni_adet * urun_yeni['alis_fiyati']

        # 2) Stok kontrolü: Düzeltme sonrası etkilenen her ürünün stoku negatif olacaksa reddet ve rollback yap
        # Etkilenen ürünleri kontrol edeceğiz (eski ürün ve yeni ürün)
        # Önce eski etkileri geçici olarak geri alıp, yenileri uygulayarak stok kontrolü yapabiliriz (transaction içinde)

        # --- ESKİ ETKİLERİ GERİ AL ---
        if fatura['fatura_turu'] == 'Satış Faturası':
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari + ? WHERE id = ?", (fatura['adet'], fatura['urun_id']))
            if fatura['odeme_tipi'] == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye - ? WHERE id = ?", (fatura['toplam_tutar'], fatura['cari_id']))
            else:
                conn.execute("DELETE FROM kasa WHERE fatura_id = ?", (fatura_id,))
        else:
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari - ? WHERE id = ?", (fatura['adet'], fatura['urun_id']))
            if fatura['bakiye_etkiledi'] == 1:
                conn.execute("UPDATE cariler SET bakiye = bakiye + ? WHERE id = ?", (fatura['toplam_tutar'], fatura['cari_id']))

        # --- YENİ ETKİLERİ UYGULA ---
        yeni_bakiye_etkiledi = 0
        if yeni_fatura_turu == 'Satış Faturası':
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari - ? WHERE id = ?", (yeni_adet, yeni_urun_id))
            if yeni_odeme_tipi == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye + ? WHERE id = ?", (yeni_tutar, yeni_cari_id))
            else:
                conn.execute("INSERT INTO kasa (tarih, islem_turu, tutar, aciklama, cari_id, fatura_id) VALUES (?, ?, ?, ?, ?, ?)",
                             (fatura['tarih'], 'GİRİŞ (Tahsilat)', yeni_tutar, f"Satış ({yeni_odeme_tipi}) - Cari ID: {yeni_cari_id}", yeni_cari_id, fatura_id))
        else:
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari + ? WHERE id = ?", (yeni_adet, yeni_urun_id))
            # 1) Alış faturasında yeni bakiye_etkiledi: eski 0 ise yeni de 0 kalsın; eski 1 ise ödeme Açık Hesap olduğunda 1, değilse 0
            if fatura['bakiye_etkiledi'] == 1 and yeni_odeme_tipi == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye - ? WHERE id = ?", (yeni_tutar, yeni_cari_id))
                yeni_bakiye_etkiledi = 1
            else:
                yeni_bakiye_etkiledi = 0

        # Negatif stok kontrolü (etkilenen ürünler: fatura['urun_id'] ve yeni_urun_id)
        etkilenen_urun_ids = set([fatura['urun_id'], yeni_urun_id])
        for u_id in etkilenen_urun_ids:
            stok_kontrol = conn.execute("SELECT stok_miktari FROM stoklar WHERE id = ?", (u_id,)).fetchone()
            if stok_kontrol and stok_kontrol['stok_miktari'] < 0:
                conn.rollback()
                conn.close()
                flash("İşlem reddedildi: Stok miktarı negatif olamaz!")
                return redirect(url_for('faturalar'))

        # Satış kaydını güncelle
        conn.execute("""
            UPDATE satislar
            SET cari_id = ?, urun_id = ?, adet = ?, toplam_tutar = ?, odeme_tipi = ?, bakiye_etkiledi = ?
            WHERE id = ?
        """, (yeni_cari_id, yeni_urun_id, yeni_adet, yeni_tutar, yeni_odeme_tipi, yeni_bakiye_etkiledi, fatura_id))

        conn.commit()
        conn.close()
        return redirect(url_for('faturalar'))

    except Exception as e:
        conn.rollback()
        conn.close()
        flash(f"Hata oluştu: {str(e)}")
        return redirect(url_for('faturalar'))

# Fatura İptal / Silme
@app.route('/fatura_sil/<int:fatura_id>')
def fatura_sil(fatura_id):
    conn = get_db()
    fatura = conn.execute("SELECT * FROM satislar WHERE id = ?", (fatura_id,)).fetchone()
    if fatura:
        urun = conn.execute("SELECT koli_ici FROM stoklar WHERE id = ?", (fatura['urun_id'],)).fetchone()
        koli_ici = urun['koli_ici'] if urun and urun['koli_ici'] and urun['koli_ici'] > 0 else 1.0
        gercek_miktar = fatura['adet'] * koli_ici

        if fatura['fatura_turu'] == 'Satış Faturası':
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari + ? WHERE id = ?", (gercek_miktar, fatura['urun_id']))
            if fatura['odeme_tipi'] == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye - ? WHERE id = ?", (fatura['toplam_tutar'], fatura['cari_id']))
            elif fatura['odeme_tipi'] in ['Kredi Kartı', 'Havale / EFT'] and fatura['banka_id']:
                conn.execute("UPDATE bankalar SET bakiye = bakiye - ? WHERE id = ?", (fatura['toplam_tutar'], fatura['banka_id']))
                conn.execute("DELETE FROM banka_hareketleri WHERE banka_id = ? AND aciklama LIKE ?", (fatura['banka_id'], f"%Fatura ID: {fatura_id}%"))
            else:
                conn.execute("DELETE FROM kasa WHERE fatura_id = ?", (fatura_id,))
        else:
            conn.execute("UPDATE stoklar SET stok_miktari = stok_miktari - ? WHERE id = ?", (gercek_miktar, fatura['urun_id']))
            # Alış faturası silindiğinde cari bakiyesinden düşülen tutarı geri ekle
            if fatura['odeme_tipi'] == 'Açık Hesap':
                conn.execute("UPDATE cariler SET bakiye = bakiye + ? WHERE id = ?", (fatura['toplam_tutar'], fatura['cari_id']))
            if fatura['odeme_tipi'] in ['Kredi Kartı', 'Havale / EFT'] and fatura['banka_id']:
                conn.execute("UPDATE bankalar SET bakiye = bakiye + ? WHERE id = ?", (fatura['toplam_tutar'], fatura['banka_id']))
                conn.execute("DELETE FROM banka_hareketleri WHERE banka_id = ? AND aciklama LIKE ?", (fatura['banka_id'], f"%Fatura ID: {fatura_id}%"))

        conn.execute("DELETE FROM satislar WHERE id = ?", (fatura_id,))
        conn.commit()
    conn.close()
    return redirect(url_for('faturalar'))

# 5. Kasa & Tahsilat Modülü
@app.route('/kasa', methods=['GET', 'POST'])
def kasa():
    conn = get_db()
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'yeni_kalem':
            yeni_kalem = request.form.get('kalem_adi', '').strip()
            if yeni_kalem:
                try:
                    conn.execute("INSERT INTO gider_kalemleri (kalem_adi) VALUES (?)", (yeni_kalem,))
                    conn.commit()
                except:
                    pass
            return redirect(url_for('kasa'))

        islem_turu = request.form['islem_turu']
        cari_id = request.form.get('cari_id')
        odeme_tipi = request.form['odeme_tipi']
        gider_kalemi = request.form.get('gider_kalemi', '')
        tutar = float(request.form['tutar'])
        aciklama = request.form['aciklama']
        tarih = datetime.now().strftime("%Y-%m-%d %H:%M")

        c_id_val = None
        if islem_turu == 'ÇIKIŞ (Gider / Ödeme)' and gider_kalemi:
            aciklama_detay = f"[{odeme_tipi}] ({gider_kalemi}) {aciklama}"
            islem_turu_db = 'ÇIKIŞ (Ödeme)'
        else:
            aciklama_detay = f"[{odeme_tipi}] {aciklama}"
            islem_turu_db = islem_turu

        if islem_turu == 'GİRİŞ (Tahsilat)' and cari_id and cari_id != "":
            c_id_val = int(cari_id)
            conn.execute("UPDATE cariler SET bakiye = bakiye - ? WHERE id = ?", (tutar, c_id_val))
            restoran = conn.execute("SELECT restoran_adi FROM cariler WHERE id = ?", (c_id_val,)).fetchone()
            aciklama_detay = f"Tahsilat ({odeme_tipi}): {restoran['restoran_adi']} - {aciklama} (Cari ID: {c_id_val})"

        conn.execute("INSERT INTO kasa (tarih, islem_turu, tutar, aciklama, cari_id) VALUES (?, ?, ?, ?, ?)",
                     (tarih, islem_turu_db, tutar, aciklama_detay, c_id_val))
        conn.commit()
        return redirect(url_for('kasa'))

    cariler = conn.execute("SELECT * FROM cariler").fetchall()
    gider_kalemleri = conn.execute("SELECT * FROM gider_kalemleri ORDER BY kalem_adi ASC").fetchall()
    kasa_listesi = conn.execute("SELECT * FROM kasa ORDER BY id DESC").fetchall()
    toplam_giren = conn.execute("SELECT SUM(tutar) FROM kasa WHERE islem_turu = 'GİRİŞ (Tahsilat)'").fetchone()[0] or 0.0
    toplam_cikan = conn.execute("SELECT SUM(tutar) FROM kasa WHERE islem_turu = 'ÇIKIŞ (Ödeme)'").fetchone()[0] or 0.0
    net_kasa = toplam_giren - toplam_cikan
    conn.close()
    return render_template('kasa.html', cariler=cariler, gider_kalemleri=gider_kalemleri, kasa=kasa_listesi, net_kasa=net_kasa)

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
    return render_template('raporlar.html', toplam_alacak=toplam_alacak, toplam_stok_maliyeti=toplam_stok_maliyeti, en_cok_satanlar=en_cok_satanlar)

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
    return render_template('bankalar.html', bankalar_listesi=bankalar_listesi, hareketler_listesi=hareketler_listesi, toplam_banka_bakiye=toplam_banka_bakiye)

# 8. Gelir / Gider Modülü (Bilsoft Tasarımı)
@app.route('/gelir_gider', methods=['GET', 'POST'])
def gelir_gider():
    conn = get_db()
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'yeni_kalem':
            kalem_adi = request.form.get('kalem_adi', '').strip()
            if kalem_adi:
                try:
                    conn.execute("INSERT INTO gider_kalemleri (kalem_adi) VALUES (?)", (kalem_adi,))
                    conn.commit()
                except:
                    pass
        elif action == 'yeni_islem':
            islem_turu = request.form.get('islem_turu')
            gider_kalemi = request.form.get('gider_kalemi')
            tutar = float(request.form.get('tutar') or 0)
            aciklama = request.form.get('aciklama', '')
            tarih = datetime.now().strftime("%Y-%m-%d %H:%M")

            detay = f"[{gider_kalemi}] {aciklama}"
            conn.execute("INSERT INTO kasa (tarih, islem_turu, tutar, aciklama) VALUES (?, ?, ?, ?)",
                         (tarih, islem_turu, tutar, detay))
            conn.commit()
        return redirect(url_for('gelir_gider'))

    gider_kalemleri = conn.execute("SELECT * FROM gider_kalemleri ORDER BY kalem_adi ASC").fetchall()
    kasa_hareketleri = conn.execute("SELECT * FROM kasa ORDER BY id DESC").fetchall()

    toplam_giris = conn.execute("SELECT SUM(tutar) FROM kasa WHERE islem_turu LIKE 'GİRİŞ%'").fetchone()[0] or 0.0
    toplam_cikis = conn.execute("SELECT SUM(tutar) FROM kasa WHERE islem_turu LIKE 'ÇIKIŞ%'").fetchone()[0] or 0.0
    net_bakiye = toplam_giris - toplam_cikis

    conn.close()
    return render_template('gelir_gider.html', gider_kalemleri=gider_kalemleri, kasa_hareketleri=kasa_hareketleri, toplam_giris=toplam_giris, toplam_cikis=toplam_cikis, net_bakiye=net_bakiye)

# 9. Çek / Senet Modülü
@app.route('/cek_senet', methods=['GET', 'POST'])
def cek_senet():
    conn = get_db()
    if request.method == 'POST':
        cari_id = request.form.get('cari_id')
        evrak_turu = request.form.get('evrak_turu')
        islem_turu = request.form.get('islem_turu')
        vade_tarihi = request.form.get('vade_tarihi')
        tutar = request.form.get('tutar')
        asil_borclu = request.form.get('asil_borclu')
        durum = 'Portföyde'
        conn.execute("INSERT INTO cek_senet (cari_id, evrak_turu, islem_turu, vade_tarihi, tutar, asil_borclu, durum) VALUES (?, ?, ?, ?, ?, ?, ?)",
                     (cari_id, evrak_turu, islem_turu, vade_tarihi, tutar, asil_borclu, durum))
        conn.commit()
        return redirect(url_for('cek_senet'))

    cek_senet_listesi = conn.execute("SELECT cs.*, c.restoran_adi FROM cek_senet cs LEFT JOIN cariler c ON cs.cari_id = c.id ORDER BY cs.vade_tarihi ASC").fetchall()
    cariler = conn.execute("SELECT id, restoran_adi FROM cariler ORDER BY restoran_adi ASC").fetchall()
    conn.close()
    return render_template('cek_senet.html', cek_senet_listesi=cek_senet_listesi, cariler=cariler)

# 10. Üretim Modülü
@app.route('/uretim', methods=['GET', 'POST'])
def uretim():
    conn = get_db()
    if request.method == 'POST':
        urun_adi = request.form.get('urun_adi')
        malzeme_listesi = request.form.get('malzeme_listesi')
        maliyet = float(request.form.get('maliyet') or 0)
        conn.execute("INSERT INTO uretim_recete (urun_adi, malzeme_listesi, maliyet) VALUES (?, ?, ?)",
                     (urun_adi, malzeme_listesi, maliyet))
        conn.commit()
        return redirect(url_for('uretim'))

    receteler = conn.execute("SELECT * FROM uretim_recete ORDER BY urun_adi ASC").fetchall()
    conn.close()
    return render_template('uretim.html', receteler=receteler)

if __name__ == '__main__':
    app.run(debug=False, port=5000)
