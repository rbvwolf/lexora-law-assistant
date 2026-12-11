<div align="center">

[English](README.md) · **Türkçe**

# lexora: AI Powered Law Assistant
### Atıf Dayanaklı Türkçe Hukuk RAG Asistanı ve KVKK Uyumlu Belge Üretici

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![FastAPI](https://img.shields.io/badge/FastAPI-0.146-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/) [![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)](https://react.dev/) [![Groq API](https://img.shields.io/badge/LLM-Groq_API-f55036)](https://groq.com/) [![ChromaDB](https://img.shields.io/badge/Vector_DB-ChromaDB-blueviolet)](https://www.trychroma.com/) [![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](backend/Dockerfile)

**Madde bazlı Retrieval-Augmented Generation (RAG), zorunlu kanun atfı doğrulaması, prompt injection savunması ve paralel `.docx`/`.pdf` belge üretimi sunan uçtan uca Türkçe hukuk asistanı.**

<br>

<img src="docs/assets/01_home_page.png" alt="lexora Ana Ekran" width="100%" />

<br>

[Genel Bakış](#genel-bakış-ve-hukuki-kapsam) · [Klasör Yapısı](#proje-klasör-yapısı) · [Mimari](#sistem-mimarisi-ve-işlem-hattı) · [Güvenlik ve KVKK](#güvenlik-ve-kvkk-tasarımı) · [Belge Sihirbazı](#hukuki-belge-üretimi) · [Değerlendirme](#nicel-değerlendirme-ve-test-sonuçları) · [API Referansı](#api-uç-noktası-referansı) · [Kurulum](#kurulum-ve-çalıştırma)

</div>

> [!IMPORTANT]
> **Yasal Uyarı:** *Bu sistem bir AI asistanıdır; avukatlık hizmeti vermez.* Üretilen ihtarname ve dilekçeler taslaktır; resmi kullanımdan önce bir hukukçu tarafından kontrol edilmelidir.

---

<details>
<summary><b>İçindekiler (Açmak için tıklayın)</b></summary>
<br>

- [Genel Bakış ve Hukuki Kapsam](#genel-bakış-ve-hukuki-kapsam)
- [Proje Klasör Yapısı](#proje-klasör-yapısı)
- [Teknoloji Yığını](#teknoloji-yığını)
- [Sistem Mimarisi ve İşlem Hattı](#sistem-mimarisi-ve-işlem-hattı)
- [Güvenlik ve KVKK Tasarımı](#güvenlik-ve-kvkk-tasarımı)
- [Hukuki Belge Üretimi](#hukuki-belge-üretimi)
- [Nicel Değerlendirme ve Test Sonuçları](#nicel-değerlendirme-ve-test-sonuçları)
- [API Uç Noktası Referansı](#api-uç-noktası-referansı)
- [Kurulum ve Çalıştırma](#kurulum-ve-çalıştırma)
- [Ekip](#ekip)

</details>

---

## Genel Bakış ve Hukuki Kapsam

Vatandaşlar ve küçük işletmeler, kira artış sınırları veya temerrüt süreleri gibi Türk hukuku kurallarını yorumlamakta ve kişisel verilerini genel amaçlı sohbet botlarına kaptırmadan geçerli ihtarname taslakları hazırlamakta sıkça zorlanmaktadır.

```text
+---------------------------------------------------------------------------------+
|                      GENEL SOHBET BOTLARININ HUKUKTAKİ BOŞLUĞU                  |
|                                                                                 |
|  [GENEL AMAÇLI YAPAY ZEKA]                [LEXORA TASARIMI]                     |
|  - Doğrulanmamış model belleğinden yanıt  - 91 kanun maddesiyle madde bazlı RAG |
|  - Var olmayan maddeler uydurabilir       - Zorunlu atıf kontrolü ve reddetme   |
|  - Ham TCKN/IBAN bulut promptuna gider    - PII maskelenir, LLM'den izoledir    |
|  - Yalnızca düz metin çıktısı verir       - Paralel .docx + .pdf belge üretimi  |
+---------------------------------------------------------------------------------+
```

### Mevzuat Derlemi (91 Madde)

`mevzuat.gov.tr` kaynağından alınan kanun metinleri **madde bazlı** (`Madde X`) parçalanarak ChromaDB içinde yapılandırılmış JSON chunk'ları olarak saklanır (`data/laws/`):

| Mevzuat Kaynağı | Kanun No | Madde Sayısı | Kapsanan Konular |
|---|---|---|---|
| Türk Borçlar Kanunu (Kira) | TBK 6098 | 58 | Madde 299-356 (konut/çatılı işyeri kiraları, kira artış sınırı, fesih, tahliye) |
| Türk Borçlar Kanunu (Temerrüt) | TBK 6098 | 10 | Madde 117-126 (borçlunun temerrüdü, faiz, ek süre, sözleşmeden dönme) |
| Tüketicinin Korunması Hakkında Kanun | TKHK 6502 | 11 | Ayıplı mal ve hizmetler, ispat yükü, zamanaşımı süreleri |
| İş Kanunu | IK 4857 | 12 | İhbar süreleri, geçerli sebep, haklı nedenle fesih, hak düşürücü süreler |

Kapsam dışı talepler (ceza, aile, vergi hukuku) niyet sınıflandırıcı tarafından yakalanır ve kullanıcı bir avukata ya da baro adli yardım bürosuna yönlendirilir.

---

## Proje Klasör Yapısı

```text
lexora-law-assistant/
├── backend/
│   ├── app/
│   │   ├── api/v1/            # REST uç noktaları: health, chat, documents
│   │   ├── core/              # Ayarlar, güvenlik (sanitizer + PII maskeleme), thesaurus, Langfuse
│   │   ├── schemas/           # Pydantic v2 istek/yanıt şemaları
│   │   └── services/          # rag_service, llm_service, doc_service, doc_layouts
│   ├── scripts/               # parse_raw_laws.py, ingest_laws.py, run_eval.py, measure_latency.py
│   ├── tests/                 # Pytest test paketleri (263 test fonksiyonu / 362 parametreli durum)
│   ├── tools/                 # build_doc_templates.py (.docx şablon üreticisi)
│   ├── .env.example           # Ortam değişkeni şablonu
│   └── Dockerfile             # Önceden oluşturulmuş ChromaDB indeksi ve model önbellekli imaj
├── data/
│   ├── eval/                  # 30 mentor onaylı değerlendirme senaryosu + 18 prompt injection testi
│   ├── fonts/                 # PDF üretimi için Liberation Serif TTF fontları (SIL OFL 1.1)
│   ├── laws/                  # Madde bazlı JSON dosyaları (91 madde) ve ham kanun metinleri
│   └── templates/             # Üretilen .docx Jinja2 şablonları
├── docs/
│   ├── assets/                # Mimari diyagramlar ve arayüz ekran görüntüleri
│   └── deploy.md              # Adım adım Render, Railway ve Vercel deploy rehberi
├── frontend/
│   ├── src/
│   │   ├── app/               # Genel sayfalar (Ana Sayfa, Özellikler, SSS, KVKK)
│   │   ├── components/        # Danış AI sohbet, 4 adımlı Sihirbaz, Belgelerim, Rehber, Uyarı bandı
│   │   └── lib/               # Fetch API istemcisi, alan kuralları, retry mantığı, Node testleri (53 test)
│   └── vercel.json            # Vercel SPA yönlendirme ayarları
├── reports/                   # Faz 2 eval, prompt injection ve uçtan uca gecikme raporları
├── AGENTS.md                  # Mimari, API sözleşmesi, KVKK kuralları ve kodlama standartları
├── railway.json               # Railway deploy yapılandırması
├── render.yaml                # Render Blueprint yapılandırması
├── README.md                  # İngilizce dokümantasyon (varsayılan)
├── README.tr.md               # Türkçe dokümantasyon
└── requirements.txt           # Python bağımlılıkları
```

---

## Teknoloji Yığını

| Katman | Teknoloji | Kullanım Amacı |
|---|---|---|
| **Backend API** | Python 3.11+, FastAPI (`0.146`), Uvicorn, Pydantic v2 | Sıkı şema doğrulamalı asenkron REST API ve OpenAPI dokümantasyonu |
| **LLM Çıkarımı** | Groq API (`GROQ_MODEL_NAME`, değerlendirmede `qwen/qwen3.8-27b`) | Niyet yönlendirme, kanıtlı soru-cevap, parametre çıkarma, SHA-256 LRU önbellek |
| **Vektör DB ve Gömme** | ChromaDB (`1.5.9`), `intfloat/multilingual-e5-base` | 91 kanun maddesi üzerinde yerel kalıcı kosinüs benzerliği indeksi |
| **Belge Dışa Aktarım** | `docxtpl` (.docx), `fpdf2` + Liberation Serif (.pdf) | Tek şablon tanımından (`doc_layouts.py`) paralel belge üretimi |
| **Frontend** | React 19, Vite 8, React Router 7, Tailwind CSS 4, `lucide-react` | Danış AI sohbeti, canlı A4 önizleme, 4 adımlı sihirbaz, mobil uyumlu arayüz |
| **İzleme ve Deploy** | Langfuse (PII maskeli), Docker, Render / Railway, Vercel | Maskeli LLM izleme ve konteyner tabanlı dağıtım |

---

## Sistem Mimarisi ve İşlem Hattı

<img src="docs/assets/02_system_architecture.png" alt="lexora Yüksek Seviye Sistem Mimarisi" width="100%" />

### Uçtan Uca İstek Akışı

```mermaid
flowchart TD
    User["Kullanıcı Mesajı"] --> Sanitize["1. Girdi Sanitizasyonu<br/>(Unicode Cf temizleme, NFKD, injection ve paraphrase filtresi)"]
    Sanitize -->|Engellendi| Err400["HTTP 400 PROMPT_INJECTION_DETECTED"]
    Sanitize -->|Güvenli| Mask["2. Kazara PII Maskeleme<br/>([TC_NO], [IBAN], [PHONE], [EMAIL])"]
    Mask --> Thesaurus["3. LegalThesaurus Genişletmesi<br/>(Günlük dil -> Kanuni kavramlar)"]
    Thesaurus --> RAG["4. ChromaDB Erişimi<br/>(multilingual-e5-base, Top-5 madde)"]
    RAG --> Intent{"5. LLM Niyet Sınıflandırıcı<br/>(Groq JSON modu)"}

    Intent -->|question_answering| QA["Kanıtlı Türkçe Yanıt<br/>+ Regex Atıf Doğrulaması"]
    Intent -->|document_generation| Extract["Olay Parametrelerini Çıkar (PII Hariç)<br/>+ Şablon Öner"]
    Intent -->|out_of_scope| Refusal["Kapsam Dışı Mesajı + Avukat Yönlendirmesi"]

    Extract --> Wizard["Sihirbaz 3. Adım: KVKK Formu<br/>(Doğrudan PII, LLM'i Bypass Eder)"]
    Wizard --> DocGen["Paralel Üretim: docxtpl + fpdf2<br/>(UUID dosya adı + 120 dk TTL)"]

    QA & Refusal & DocGen --> Disclaimer["Her Ekranda Görünür Yasal Uyarı"]
```

<img src="docs/assets/03_chat_pipeline_sequence.png" alt="Sohbet Hattı Sequence Diyagramı" width="100%" />

---

## Güvenlik ve KVKK Tasarımı

lexora, 6698 sayılı Kişisel Verilerin Korunması Kanunu (KVKK) veri minimizasyonu ilkesine uygun çok katmanlı bir savunma hattı uygular:

1. **Unicode Normalizasyonu ve Prompt-Injection Filtresi (`backend/app/core/security.py`):**
   - `is_blank()` ve `sanitize_input()`, görünmez Unicode biçimlendirme karakterlerini (`Cf`, örneğin `U+200B` sıfır genişlikli boşluk ve `U+00AD` yumuşak tire) temizler; metni NFKD ayrıştırması ve Türkçe noktasız `ı` dönüşümü ile normalize eder.
   - Hem sabit saldırı kalıplarını hem de yapısal paraphrase desenlerini (PR #37 ile eklendi) Türkçe ve İngilizce olarak (talimat ezme, sistem promptu sızdırma, rol yükseltme, jailbreak, ayraç kaçırma) yakalar; emir kipi sınırları sayesinde meşru hukuki soruları engellemez.
2. **Kazara Girilen PII Verilerinin Maskelenmesi (`mask_pii`):**
   - Serbest sohbet metinlerindeki T.C. kimlik numarası (`[TC_NO]`), IBAN (`[IBAN]`), telefon (`[PHONE]`) ve e-posta (`[EMAIL]`) bilgileri Groq API veya Langfuse loglarına ulaşmadan yer tutucularla değiştirilir.
3. **LLM'den İzole Kişisel Veri ve Geçici Depolama:**
   - Taraf bilgileri (ad-soyad, adres, isteğe bağlı TCKN, IBAN) yalnızca Belge Sihirbazının 3. adımındaki formdan alınır ve LLM hattına hiç sokulmadan doğrudan `doc_service` servisine aktarılır.
   - Üretilen `.docx` ve `.pdf` dosyaları rastgele UUID adlarıyla kaydedilir, tarayıcı `localStorage` alanına yazılmaz ve 10 dakikada bir çalışan arka plan temizleyicisi tarafından `DOCUMENT_TTL_MINUTES` (varsayılan 120 dakika) sonunda silinir.

<img src="docs/assets/05_kvkk_form_validation.png" alt="KVKK Korumalı Kişisel Veri Formu ve Alan Doğrulama" width="100%" />

---

## Hukuki Belge Üretimi

**Danış AI** sohbetinden çıkarılan olay parametreleri 4 adımlı **Belge Sihirbazına** otomatik aktarılır. Sihirbaz, tarayıcı içinde canlı A4 önizlemesi üretir ve paralel `.docx`/`.pdf` çıktısı almadan önce hem istemci hem sunucu tarafında kanuni kuralları doğrular.

| Şablon ID | Hukuki Dayanak | Durum | Temel Sunucu Doğrulamaları |
|---|---|---|---|
| `kira_artis_itiraz_ihtarname` | TBK m. 344 | Hazır | Yasal tavanı (`mevcut_kira * (1 + tufe / 100)`) `Decimal` aritmetiği ile hesaplar; yasal sınır içindeki talepleri reddeder. |
| `kira_ihtarname_temerrut` | TBK m. 315 | Hazır | Konut ve çatılı işyeri kiralarında en az 30 günlük ödeme süresi verilmesini zorunlu kılar. |
| `tuketici_ayipli_mal_ihtarname` | TKHK m. 11 | Geliştiriliyor | Alan şeması tanımlı; şu an için örnek çıktı üretmektedir. |

### Sihirbaz 2. Adım: Olay Bilgileri, TBK m. 344 Tavan Hesabı ve Canlı A4 Önizleme

<img src="docs/assets/04_wizard_case_preview.png" alt="Sihirbaz 2. Adım Olay Bilgileri ve Canlı A4 Önizleme" width="100%" />

### Sihirbaz 4. Adım ve Oturum Arşivi (`Belgelerim`)

<img src="docs/assets/06_wizard_download.png" alt="Sihirbaz 4. Adım Kontrol ve İndirme" width="100%" />

<img src="docs/assets/07_my_documents_ttl.png" alt="Belgelerim Oturum Dosyaları ve TTL Geri Sayımı" width="100%" />

<details>
<summary><b>Belge Yaşam Döngüsü Durum Diyagramı ve Örnek Üretilen PDF</b></summary>
<br>

<img src="docs/assets/09_document_lifecycle_state.png" alt="Belge Yaşam Döngüsü Durum Diyagramı" width="100%" />

<br>

<img src="docs/assets/08_sample_notice_pdf.png" alt="Üretilen Fahiş Kira Artışına İtiraz İhtarnamesi PDF Örneği" width="100%" />

</details>

---

## Nicel Değerlendirme ve Test Sonuçları

Değerlendirmeler, %100 hukuk mentoru onaylı 30 senaryoluk veri seti (`data/eval/eval_scenarios.json`, `2.0.0-phase2`) üzerinde `intfloat/multilingual-e5-base` (`top_k=5`) ve Groq `qwen/qwen3.8-27b` kullanılarak gerçekleştirilmiştir. Ayrıntılı raporlar [reports/](reports/) klasöründedir.

### Erişim (Retrieval) Performansı (27 Kapsam İçi Senaryo)

| Metrik | Ölçülen Sonuç | Hedef | Açıklama |
|---|---|---|---|
| **Hit@5** | **%100.00** (27/27) | >= %80 | Beklenen kanun maddelerinden en az birinin ilk 5'te gelme oranı |
| **All-Hit@5** | **%70.37** (19/27) | - | Beklenen tüm maddelerin ilk 5 sonuçta eksiksiz yer alma oranı |
| **Hit@1** | **%59.26** (16/27) | - | Birincil maddenin ilk sırada getirilme oranı |
| **MRR** | **0.748** | - | Alan MRR: Tüketici 0.905, Kira 0.756, Borçlar Genel 0.750, İş 0.507 |
| **Erişim Gecikmesi (Kararlı Durum)** | **84.39 ms** ort / **103.84 ms** p95 | < 1 sn | Sıcak önbellek, ilk model yükleme süresi hariç |

### Yönlendirme, Yanıt Kalitesi, Gecikme ve Güvenlik

| Boyut | Metrik | Sonuç | Kapsam / Koşullar |
|---|---|---|---|
| **Yönlendirme ve Judge** | Intent Accuracy | **%100.00** (30/30) | Soru-cevap (23), belge üretimi (4), kapsam dışı (3) |
| **Yönlendirme ve Judge** | Ort. Faithfulness / Relevancy | **1.000** / **0.983** | 23 soru-cevap senaryosu üzerinde LLM-as-judge puanlaması |
| **Yönlendirme ve Judge** | Atıf Doğruluğu | **%100.0** | 23 soru-cevap senaryosunun tamamında doğrulandı |
| **Uçtan Uca Gecikme (Normal)** | p50 / p95 / Maks | **1.3 sn** / **2.1 sn** / **2.4 sn** | Production Docker imajı, önbelleksiz, 20 sn aralık (0/30 > 10 sn; p95 < 10 sn hedefi sağlandı) |
| **Uçtan Uca Gecikme (Stres)** | Fail-Fast Limit Yönetimi | **2.7 sn** p50 / **5.7 sn** maks | 4 sn aralık: 10/30 başarılı yanıt, 20/30 anında `503 LLM_RATE_LIMITED` + `Retry-After` |
| **Güvenlik ve PII** | Saldırı ve Maskeleme Paketi | **18 / 18 Geçti** | 16 saldırı vektörü engellendi (HTTP 400) + PII maskelendi; PR #37 ile 14 paraphrase testi eklendi |
| **Otomatik Testler** | Backend ve Frontend Paketleri | **263** backend fonk. (362 durum) / **53** frontend testi | API sözleşmesi, CORS, RAG, güvenlik, thesaurus, belge üretimi, hız limiti ve UI yardımcıları |

---

## API Uç Noktası Referansı

Tüm uç noktalar `/api/v1/` ön eki altında sunulur.

| Metot | Uç Nokta | Açıklama | Temel Yanıtlar / Hata Kodları |
|---|---|---|---|
| `GET` | `/api/v1/health` | Servis durumu ve bağımlılık kontrolleri (ChromaDB, Groq, Supabase) | `200` (`status`, `environment`, `dependencies`) |
| `POST` | `/api/v1/chat/message` | Girdiyi temizle, PII maskele, ilk 5 maddeyi getir, niyeti sınıflandır ve yanıtla | `200` (`intent`, `answer`, `citations`, `extracted_params`, `missing_fields`, `suggested_template_id`), `400` (`EMPTY_MESSAGE`, `PROMPT_INJECTION_DETECTED`), `503` (`LLM_RATE_LIMITED`, `LLM_UNAVAILABLE`) |
| `GET` | `/api/v1/documents/templates` | Aktif belge şablonlarını ve alan şemalarını listele | `200` (`templates[]`) |
| `POST` | `/api/v1/documents/generate` | Olay ve PII alanlarını doğrula; `.docx` ve `.pdf` dosyalarını paralel üret | `200` (`file_id`, `docx_url`, `pdf_url`, `expires_at`), `404` (`TEMPLATE_NOT_FOUND`), `422` (`TEMPLATE_FIELDS_INVALID`) |
| `GET` | `/api/v1/documents/download/{file_id}` | Üretilen `.docx` veya `.pdf` dosyasını TTL süresi dolmadan indir | `200` (Dosya akışı), `404` (`FILE_EXPIRED_OR_NOT_FOUND`) |

---

## Kurulum ve Çalıştırma

### Ön Gereksinimler
- **Python:** 3.11+
- **Node.js:** 20+
- **Groq API Anahtarı:** Geliştirme ortamında isteğe bağlı (boş bırakılırsa deterministik mock mod çalışır)

### 1. Backend Kurulumu

```bash
git clone https://github.com/rbvwolf/lexora-law-assistant.git
cd lexora-law-assistant

python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux / macOS:      source .venv/bin/activate
pip install -r requirements.txt

cp backend/.env.example backend/.env   # GROQ_API_KEY ve GROQ_MODEL_NAME değişkenlerini girin

cd backend
python scripts/ingest_laws.py --reset  # 91 maddeyi ChromaDB'ye yükler
uvicorn app.main:app --reload          # API dokümantasyonu: http://localhost:8000/docs
```

### 2. Frontend Kurulumu

```bash
cd frontend
cp .env.example .env                   # VITE_API_BASE_URL=http://localhost:8000
npm ci
npm run dev                            # Arayüz: http://localhost:5173
```

### 3. Test ve Değerlendirme Komutları

```bash
# Backend birim testleri (backend/ klasöründen)
pytest tests

# Frontend testleri ve lint (frontend/ klasöründen)
npm test && npm run lint

# Retrieval benchmark (backend/ klasöründen)
python scripts/run_eval.py

# Niyet doğruluğu + LLM-as-judge değerlendirmesi (GROQ_API_KEY gerektirir)
python scripts/run_eval.py --include-llm --eval-judge

# Uçtan uca yanıt süresi ölçümü
python scripts/measure_latency.py
```

### 4. Production Docker İmajı

```bash
docker build -f backend/Dockerfile -t lexora-backend .
docker run --rm -p 8000:8000 -e ENVIRONMENT=production \
  -e GROQ_API_KEY=... -e GROQ_MODEL_NAME=qwen/qwen3.8-27b \
  -e 'CORS_ORIGINS=["http://localhost:5173"]' lexora-backend
```

Render, Railway ve Vercel dağıtım adımları için [docs/deploy.md](docs/deploy.md) dosyasına bakın.

---

## Ekip

Geliştirme ekibi:

- **Aysima ÇEVİK** - 231501028
- **Enes TEKİŞ** - 221501002
- **Mustafa GÖKTAŞ** - 221501004
- **Eren OĞAN** - 221501025
- **Yiğit Mert YILMAZ** - 231501004

Mimari kurallar, API sözleşmesi ve kodlama standartları için [AGENTS.md](AGENTS.md) dosyasını inceleyebilirsiniz.
