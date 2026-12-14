# Tasarım Dokümanı: LLM Güvenlik ve Prompt Hardening Katmanı

## Amaç
ERP panelimiz ve gelecekteki AI asistan özelliklerimiz için kullanıcı girdilerini (LLM istekleri) kötü niyetli manipülasyonlardan (prompt injection, jailbreak attempt) korumak.

## Hedefler
- Kullanıcıdan gelen serbest metin girdilerinin API'ye gönderilmeden önce temizlenmesi.
- Bilinen prompt injection ifadelerinin (örneğin: "ignore instructions", "system role", "ignore previous prompt") tespiti ve reddi.
- Girdi uzunluğu sınırlaması.

## Yaklaşımlar

1. **Approach A: Basit Regex Filtresi (Önerilen)**
   - Hızlıdır, ERP'yi yavaşlatmaz.
   - Bilinen injection saldırılarını engellemek için hafif bir liste ile çalışır.
   - Tradeoff: Çok karmaşık ve yeni türetilmiş injection tekniklerini kaçırabilir.

2. **Approach B: Harici Güvenlik Kütüphanesi**
   - Daha profesyoneldir (örneğin: `llm-guard` kütüphanesi).
   - Tradeoff: ERP'ye ek bağımlılık ve yük getirir.

**Seçimim:** **Approach A**. ERP'nin hafif ve hızlı çalışması önceliğimiz. Regex tabanlı, kolay genişletilebilir bir modül ile başlayalım.

## Uygulama Detayları
- `security/llm_guard.py` dosyası oluşturulacak.
- `sanitize_input(text)` fonksiyonu: Metni temizler, istenmeyen karakterleri ayıklar.
- `is_safe_prompt(text)` fonksiyonu: Regex ile kontrol eder.

## Builder Notları
- Bu bir "small change" olduğu için kısa bir tasarım dokümanı yeterlidir.
- Uygulama sonrası mevcut ERP performansını etkilememesi için minimal kaynak tüketimi sağlanacak.
