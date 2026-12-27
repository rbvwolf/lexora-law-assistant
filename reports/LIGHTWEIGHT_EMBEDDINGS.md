# Torch'suz Embedding (512 MB'lık sunucular için)

**Tarih:** 27 Aralık 2026
**Sonuç:** Aynı `intfloat/multilingual-e5-base` modeli torch olmadan, 512 MB bellekle çalışıyor. Arama sonuçları orijinalle birebir aynı: 30 senaryonun hepsinde ilk 5 madde aynı, hit@5 %100, MRR 0.748. Program belleğinin tepe noktası 166 MB.

## Neden

Tam imaj (`backend/Dockerfile`) torch ve sentence-transformers ile yaklaşık 800 MB RAM kullanıyor. Render'ın ücretsiz planı gibi 512 MB'lık sunuculara sığmıyor. Hafif imaj (`backend/Dockerfile.lite`) modeli ONNX'e aktarıyor ve çalışma anında yalnızca `onnxruntime` ile `sentencepiece` kullanıyor.

## Ne yapıldı

| Parça | Çözüm | Bellek etkisi |
|---|---|---|
| Kelime vektörü tablosu (278M parametrenin 192M'si) | int8, satır başına ölçek, diskten bellek eşlemeli okunur; yalnızca sorgudaki token'ların satırları okunur | ~1 MB |
| Kodlayıcı (transformer katmanları) | fp32 ONNX; ağırlıklar 64 KB'a hizalı ayrı dosyada, onnxruntime eşler (dosya önbelleği, program belleği değil); ön paketleme kapalı | 486 MB → 154 MB program belleği |
| Tokenizer | Hızlı tokenizer (~260 MB bellek) yerine modelin kendi SentencePiece dosyası (5 MB) | ~260 MB → 37 MB |

Dışa aktarma `backend/tools/export_onnx_embedder.py` ile yapılır ve her çalıştırmada kendini doğrular: 121 metinde (30 eval sorusu ve 91 madde) token id'leri hızlı tokenizer'la birebir aynı, vektörlerin orijinale kosinüs benzerliği dört basamakta 1.0000 (eşik 0.99).

## Arama kalitesi (27 kapsam içi senaryo)

| Yapılandırma | hit@5 | all-hit@5 | hit@1 | MRR | Karar |
|---|---|---|---|---|---|
| Orijinal (torch, sentence-transformers) | %100 | %70.37 | %59.26 | 0.748 | referans |
| **Hafif imaj (fp32 kodlayıcı + int8 tablo)** | **%100** | **%70.37** | **%59.26** | **0.748** | **kullanılıyor** |
| int8 kodlayıcı, tensör bazlı | %70.4 (19/27) | – | – | 0.446 | reddedildi |
| int8 kodlayıcı, kanal bazlı | %92.6 (25/27) | – | – | 0.681 | reddedildi |
| Yalnızca FFN katmanları int8 | %88.9 (24/27) | – | – | 0.503 | reddedildi |
| Daha küçük model (multilingual-e5-small) | %92.6 | %77.78 | %55.56 | 0.722 | reddedildi |

fp16 kodlayıcı aramada kayıpsızdı (27/27, MRR 0.748), ama onnxruntime CPU'da ağırlıkları fp32'ye açtığı için bellek kazandırmadı. İlk iki satır ve e5-small satırı `run_eval.py` ile ChromaDB üzerinden ölçüldü; int8 satırları aynı senaryolar ve sorgu genişletmesiyle doğrudan kosinüs sıralamasıyla ölçüldü.

## Bellek ve hız (Docker, 512 MB ve 0.1 CPU sınırı)

| Ölçüm | Değer |
|---|---|
| Program belleği (cgroup `anon`), tepe | 166 MB |
| Bellek yetersizliğinden kapatılma | Yok |
| Açılıştan health cevabına | 23 sn |
| İlk soru (model yükleniyor + Groq) | 23.8 sn |
| Sonraki sorular (Groq dahil) | 3.5–3.8 sn |
| İmaj boyutu | 1.9 GB (tam imaj 5.0 GB) |

Aynı sınırla soru-cevap (TBK ve TKHK atıflarıyla), belge niyeti tespiti, prompt injection engeli ve iki belge türünün .docx/.pdf üretimi denendi; hepsi çalıştı.

## Sınırlar

- 0.1 CPU'da modelin ilk yüklenmesi yavaş. Ücretsiz planlar kullanılmayınca uyuduğu için, demodan önce siteyi bir kez açıp bir soru sormak gerekir.
- Kodlayıcı ağırlıkları dosya önbelleğinde durur. Bellek çok sıkışırsa çekirdek bu sayfaları boşaltıp diskten yeniden okur; sistem çökmez ama o istek yavaşlar.
