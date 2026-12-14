# Cari Hesaplar 4. Adım - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement step 4 of Cari Hesaplar: Edit cari, Delete cari (with movement check), New cari verification, and selected-cari links for Tahsilat/Satış.

**Architecture:** Add Flask backend routes and frontend UI elements (edit modal, validation, delete check, query parameter support on template buttons) strictly adhering to user requirements (do not touch kasa.html or faturalar.html).

**Tech Stack:** Flask, SQLite, HTML5, JavaScript, Jinja2.

**Spec:** User instructions in `d4e7` (New cari, Edit, Delete with restriction if has movements, Tahsilat/Satış links passing cari_id).

## Global Constraints
- Türkçe cevap ver.
- Dosya değiştirmeden önce onay al (zaten onaylandı).
- Küçük adımlarla ilerle: Her adımı ayrı yap (1. Yeni Cari, 2. Düzenle, 3. Sil, 4. Bağlantılar), test et, commit at ve dur, onay bekle.
- /kasa ve /faturalar sayfalarına dokunulmayacak.

## Review Focus
- Ensuring caris with movements cannot be deleted and show a proper warning.
- Ensuring selected `cari_id` is passed correctly to `/kasa` and `/faturalar` when clicking the buttons in `cariler.html`.

---

### Task 1: Yeni Cari Modalı Doğrulama ve Kontrolü

**Files:**
- Modify: `templates/cariler.html`
- Test: Manual browser verification via app

- [ ] **Step 1: Check existing Yeni Cari modal and form submit behavior**
- [ ] **Step 2: Ensure proper validation and success handling**
- [ ] **Step 3: Commit**

```bash
git add templates/cariler.html
git commit -m "feat: verify and refine yeni cari modal in cariler.html"
```

---

### Task 2: Cari Düzenle (Edit) Özelliği

**Files:**
- Modify: `adg_panel.py`
- Modify: `templates/cariler.html`

- [ ] **Step 1: Add backend route `/cari_duzenle/<int:cari_id>` in `adg_panel.py`**
- [ ] **Step 2: Add Edit modal and JS handler in `templates/cariler.html` linked to selected cari**
- [ ] **Step 3: Wire "Düzenle" button in `cariler.html` right action box**
- [ ] **Step 4: Commit**

```bash
git add adg_panel.py templates/cariler.html
git commit -m "feat: add cari edit route and edit modal UI"
```

---

### Task 3: Cari Sil (Delete) Özelliği ile Hareket Kontrolü

**Files:**
- Modify: `adg_panel.py`
- Modify: `templates/cariler.html`

- [ ] **Step 1: Add backend route `/cari_sil/<int:cari_id>` checking if cari has records in `satislar` or `kasa`**
- [ ] **Step 2: Add confirmation / alert in `cariler.html` when clicking Delete**
- [ ] **Step 3: Commit**

```bash
git add adg_panel.py templates/cariler.html
git commit -m "feat: add cari delete route with movement check and confirmation"
```

---

### Task 4: Tahsilat / Satış Bağlantıları (Selected Cari ID Passing)

**Files:**
- Modify: `templates/cariler.html`

- [ ] **Step 2: Update buttons in `cariler.html` right action box to pass `?cari_id=X` or handle pre-selection (without modifying kasa.html or faturalar.html backend parsing if not requested, or check how they read request args)**
- [ ] **Step 3: Commit**

```bash
git add templates/cariler.html
git commit -m "feat: pass selected cari_id in action buttons from cariler.html"
```
