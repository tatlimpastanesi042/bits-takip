# Bilsoft Yeni Nesil Ön Muhasebe Entegrasyonu Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** ADG ERP muhasebe programını, Bilsoft Yeni Nesil Ön Muhasebe masaüstü/web arayüzü ve modüllerine (Üst menü, Hızlı İşlem Kısayolları, Çek/Senet, Banka, Raporlar, E-Fatura, Üretim) birebir kavuşacak şekilde tam kapsamlı entegre etmek.

**Architecture:** Flask tabanlı arka uçta eksik veritabanı tablolarını (`cek_senet`, `gelir_gider_detay`, `uretim_recete` vb.) tamamlayıp, Bilsoft'un ikonik üst menü çubuğunu, fonksiyon tuş kısayollarını (F3-F12) ve modül sayfalarını şık bir arayüzle sisteme giydireceğiz.

**Tech Stack:** Python 3, Flask, SQLite, HTML5, CSS3, JavaScript (Vanilla).

**Spec:** `docs/superpowers/specs/2026-12-11-bilsoft-entegrasyon-design.md`

## Global Constraints
- Python 3 ve Flask standartları korunacak.
- Arayüz Bilsoft v1.7.3 Web/Cloud Dashboard ve Masaüstü renk paletine (Gri, Mavi, Beyaz tonlar) tam uyumlu olacak.
- Küçük, test edilebilir ve her aşamada çalışır adımlarla ilerlenecek.

## Review Focus
- Hızlı kısayol tuşlarının (F3 - F12) tarayıcıda çakışma yapmadan doğru sayfaları tetiklemesi.
- Çek/Senet ve Banka modüllerinde bakiye güncellemelerinin hatalı işlem üretmemesi.
- Fatura ve irsaliye modüllerinde stok hareketlerinin eksiksiz düşülmesi/arttırılması.

---

### Task 1: Veritabanı ve Tablo Genişletmeleri (Çek, Senet, Banka, Üretim)

**Files:**
- Modify: `adg_panel.py`

**Interfaces:**
- Produces: `cek_senet`, `uretim` and expanded `bankalar` tables in SQLite DB.

- [ ] **Step 1: Write database schema migration code in `tablo_guncelle()` in `adg_panel.py`**
- [ ] **Step 2: Run migration via python test check**
- [ ] **Step 3: Commit**
