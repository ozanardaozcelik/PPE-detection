# 🦺 KKD (Kişisel Koruyucu Donanım) Tespit Sistemi

Görüntü İşleme dersi projesi. Kameradaki kişilerin **kask, yelek, eldiven ve maske** kullanımını gerçek zamanlı tespit eden, eksik ekipmanı kişi bazında uyaran ve ihlalleri kaydeden sistem.

Bu, projenin **çalışma reposu**: modelleri adım adım nasıl geliştirdiğimiz, her adımın sonuçları ve kararları commit geçmişinde ve `docs/sonuclar/` altında duruyor.

**Güncel durum (29.11.2026):** Arayüz kendi eğittiğimiz **v5** modeliyle çalışıyor. Kendi kameramızla çektiğimiz test setinde mAP50 **0.955**, eldivende **0.886**.

| | |
|---|---|
| Model | YOLO26s (Ultralytics), 6 sınıf: `gloves, helmet, human, mask, vest, no_gloves` |
| Arayüz | PyQt5, yerel çalışır (`uygulama/kkd_arayuz.py`) |
| Ekip | Ozan Arda Özçelik (2230656037) · Eralp Akyüz (2230656022) · Yakup Aydın (2230656042) |

---

## İçindekiler

1. [Çalıştırma](#1-çalıştırma)
2. [Repo yapısı](#2-repo-yapısı)
3. [Model geliştirme süreci (v0 → v5)](#3-model-geliştirme-süreci-v0--v5)
4. [Veri setleri](#4-veri-setleri)
5. [Değerlendirme yöntemi](#5-değerlendirme-yöntemi)
6. [Arayüz](#6-arayüz)
7. [Bilinen sınırlamalar ve sıradaki işler](#7-bilinen-sınırlamalar-ve-sıradaki-işler)
8. [Çalışma düzeni](#8-çalışma-düzeni)
9. [Referans](#9-referans)

---

## 1. Çalıştırma

```bash
git clone https://github.com/ozanardaozcelik/PPE-detection.git
cd PPE-detection
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

.venv/bin/python uygulama/kkd_arayuz.py                    # webcam 0, v5 modeli
.venv/bin/python uygulama/kkd_arayuz.py --kaynak video.mp4 # video ya da fotoğraf
.venv/bin/python uygulama/kkd_arayuz.py --kapi --otomatik  # giriş kapısı modu
```

Ayarlar (model, kamera, zorunlu ekipman, eşikler) arayüzde sağ üstteki **Superadmin** düğmesinden değiştirilir. Eğitilmiş tüm modeller `modeller/` altında repoda; eğitim verisi büyük olduğu için repoda değil.

İlk sürümden kalan basit demo: `.venv/bin/python uygulama/webcam_demo.py` (v1 modeli ile).

## 2. Repo yapısı

| Klasör / dosya | İçerik |
|---|---|
| `uygulama/kkd_arayuz.py` | Ana uygulama: PyQt5 arayüzü, kişi bazlı kontrol, ihlal kaydı |
| `uygulama/veri_toplama.py` | Kendi verimiz için çekim + model ile ön etiket + elle etiket düzeltme aracı |
| `uygulama/webcam_demo.py` | İlk demo (OpenCV penceresi) |
| `modeller/` | Eğittiğimiz modeller (`kkd_yolo26s_*.pt`) |
| `egitim/` | Veri hazırlama, eğitim ve değerlendirme scriptleri |
| `scripts/` | Kurulum, veri sızıntısı kontrolleri |
| `data/*.yaml` | Eğitimde kullanılan veri tanımları (verinin kendisi repoda yok) |
| `docs/sonuclar/` | **Her modelin sonuç raporu** (`SONUC.md`), karşılaştırma tabloları, eğitim grafikleri |
| `docs/YOL_HARITASI.md` | Referans projenin analizi ve başlangıç planı |
| `docs/VERI_TOPLAMA_PLANI.md` | Kendi ekipmanımızla veri toplama planı |
| `mds/githubpush.md` | Branch ve push kuralları |

## 3. Model geliştirme süreci (v0 → v5)

Her adımda bir önceki modelden **ince ayar** (fine-tune) yaptık ve yeni modeli ancak **kabul ölçütünü** geçerse kullandık: zaten iyi olan sınıflar (kask, kişi, yelek) en fazla 0.01 düşebilir, hedeflenen sınıf iyileşmeli.

| Sürüm | Model dosyası | Ne yaptık | Neden | Sonuç (test mAP50) | Rapor |
|---|---|---|---|---|---|
| v0 | referans projenin `ppe_detection.torchscript` modeli (repoda yok) | Referans projenin hazır YOLOv5 modeliyle demo | Başlangıç noktası; dataset ve eğitim kodu paylaşılmadığı için kendi modelimizi eğittik | — | `docs/YOL_HARITASI.md` |
| v1-a | `kkd_yolo26s_sh17.pt` | SH17 veri setiyle sıfırdan YOLO26s eğitimi (34 epoch) | Kendi modelimiz; sınıf sırasını referansla aynı tuttuk | 0.549 | `docs/sonuclar/yolo26s_sh17/` |
| v1-b | `kkd_yolo26s_yakin.pt` | Yakın plan ince ayarı: HJ + Face Mask + SH17'nin yakın kareleri | SH17 fabrika/uzak çekim; webcam yakın plan | 0.835 | `docs/sonuclar/yolo26s_yakin_ara/` |
| v1 | `kkd_yolo26s_yakin_eldiven.pt` | Eldivenli görselleri 4× tekrar ederek ince ayar | Eldiven en zayıf sınıftı (0.49) | 0.841 (eldiven 0.51) | `docs/sonuclar/yolo26s_yakin_eldiven/` |
| v2 | `kkd_yolo26s_yakin_eldiven_v2.pt` | Construction-PPE (CPPE) eklendi | Eldiven çeşitliliği | ≈ v1; dış testte maske düştü → **kullanılmadı** | `karsilastirma.json` |
| v3 | `kkd_yolo26s_yakin_eldiven_v3.pt` | 6. sınıf `no_gloves` (çıplak el) eklendi | Modelin çıplak eli eldiven sanması | 0.844 (çıplak el 0.81); FP azalmadı | `docs/sonuclar/yolo26s_yakin_eldiven_v3/` |
| v4 | `kkd_yolo26s_yakin_eldiven_v4.pt` | **Veri temizliği** + maske sınıfı yalnızca cerrahi maske | Otomatik etiketlerin yarısı yanlıştı (aşağıda) | 0.846; maske 0.63→0.86, eldiven FP −%36 | `docs/sonuclar/yolo26s_yakin_eldiven_v4/` |
| **v5** | **`kkd_yolo26s_yakin_eldiven_v5.pt`** | **Kendi kameramız ve ekipmanımızla 607 kare** eklendi | Model bizim ortamımızda yakın eli eldiven sanıyordu | Kendi testimizde 0.886→**0.955**, eldiven 0.58→**0.89** | `docs/sonuclar/yolo26s_yakin_eldiven_v5/` |

> Not: v1–v3 ile v4–v5 sayıları **aynı test etiketleriyle ölçülmedi** (v4'te test etiketleri de temizlendi). Her raporda önceki model yeni etiketlerle yeniden ölçülerek karşılaştırıldı.

### Adımlardan öğrendiklerimiz

- **Sıfırdan eğitim yetmedi (v1-a):** SH17 tek başına 0.549'da kaldı; uzak/fabrika görüntüleri webcam'e benzemiyor. Yakın plan veriyle ince ayar en büyük sıçramayı verdi (0.549 → 0.835).
- **Oversampling sınırlı yardım etti (v1):** Eldivenli görselleri tekrar etmek eldiveni yalnızca +0.025 artırdı.
- **Asıl sorun veriydi (v3 → v4):** v3'ün hata analizinde eldiven yanlış alarmlarının çoğu "kişinin içinde etiketsiz bölge"den geliyordu. Otomatik etiketlenmiş (pseudo-label) 576 kutuyu tek tek inceledik: **308'i yanlıştı**; HJ setindeki otomatik eldiven etiketlerinin %51'i aslında çıplak el ya da el bile değildi. Temizlik sonrası eğitilen v4'te eldiven yanlış alarmı 122 → 78'e indi. Ayrıntı: `docs/sonuclar/veri_temizligi_2026-11-27.md`.
- **Sınıf tanımı netleşmeli (v4):** "Maske" etiketinde cerrahi, FFP2, kumaş, siyah maske ve hatta koruyucu gözlük karışıktı. Projede yalnızca cerrahi maskeyi hedefledik, diğerlerinin etiketini sildik (görseller negatif örnek olarak kaldı). Maske precision 0.59 → 0.79.
- **Kendi ortamımızın verisi en etkilisi (v5):** 607 karelik kendi verimiz (toplam verinin ~%6'sı, eğitimde 3× tekrar) bizim kameramızdaki eldiven sonucunu 0.58'den 0.89'a çıkardı; genel test setindeki sonuçlar korundu.

## 4. Veri setleri

| Kaynak | Kullanım | Not |
|---|---|---|
| [SH17](https://github.com/ahmadmughees/SH17dataset) | v1-a'dan itibaren | Fabrika ortamı, 17 sınıf → 6 sınıfa eşlendi |
| Safety Helmet & Reflective Jacket (HJ) | v1-b'den itibaren | Kask/yelek elle etiketli; diğer sınıflar otomatik etiketlendi |
| Face Mask Detection | v1-b'den itibaren | Maske elle etiketli; v4'te yalnızca cerrahi maskeler bırakıldı |
| Construction-PPE (CPPE) | v2'den itibaren | 150 görseli **dış test** olarak ayrıldı (eğitimde yok) |
| **Kendi verimiz** (`data/kendi_v5/`) | v5 | Eralp'in arayüz kamerasıyla lab'da çektiği 607 kare; v4 ile ön etiket, **hepsi elle kontrol edildi**. Ayrıntı: `docs/KKD_V5_OKUBENI.md` |

Toplam eğitim verisi (v5): 10.455 görsel (train) · 1.717 (val). Veri seti hazırlama: `egitim/sh17_hazirla.py`, `egitim/yakin_plan_hazirla.py`, `egitim/veri_temizle_v4.py`, `egitim/kkd_v5_hazirla.py`.

## 5. Değerlendirme yöntemi

- **Üç ayrı test seti**, hiçbiri eğitimde kullanılmadı:
  1. Genel test (1.631 görsel; SH17 + HJ + Face Mask'ten ayrılmış),
  2. Dış test (150 CPPE görseli; farklı veri seti),
  3. Kendi test setimiz (95 kare; kendi kameramız).
- **Sızıntısız bölme:** Benzer görseller (aynı video, aynı sahne) aynı bölüme düşecek şekilde gruplu bölme; kendi verimizde **video bazlı** bölme. Train ile test arasında birebir ve görsel olarak neredeyse aynı (dHash) görsel kontrolü yapıldı: `scripts/sizinti_kontrol.py`, `scripts/yakin_kopya_kontrol.py`, rapor: `docs/sonuclar/yolo26s_yakin_eldiven_v3/KONTROL.md`.
- **Overfit kontrolü:** train ve val kayıp eğrileri her eğitimde incelendi (`docs/sonuclar/*/results.png`).
- **Metrikler:** sınıf bazında mAP50, mAP50-95, precision, recall, F1-max eşiği; eldiven için TP/FP/FN hata türü analizi (`egitim/degerlendir_v4.py`, `egitim/degerlendir_v5.py`).

### Güncel model (v5) — kendi test setimiz, mAP50

| Eldiven | Çıplak el | Kask | Kişi | Maske | Ortalama |
|---|---|---|---|---|---|
| 0.886 | 0.977 | 0.991 | 0.995 | 0.926 | **0.955** |

Genel test setinde: kask 0.945 · kişi 0.936 · yelek 0.908 · cerrahi maske 0.873 · çıplak el 0.856 · eldiven 0.572.

## 6. Arayüz

`uygulama/kkd_arayuz.py` — PyQt5, tespit ayrı iş parçacığında çalışır.

- **Kişi bazlı kontrol:** ekipman, konumuna göre kişiye atanır (kask baş bölgesinde, yelek gövdede, eldiven elde). Her kişi için ayrı "Tam korumalı" / "Kask eksik" kararı; bir el eldivenli diğeri çıplaksa eldiven eksik sayılır.
- **Titreşme önleme:** bir ekipman 3 ardışık karede görülünce "var", 8 karede görülmeyince "yok" sayılır.
- **İhlal kaydı:** ihlal anının kutulu fotoğrafı `kayitlar/ihlaller/TARİH/`, kaydı SQLite'a (`kayitlar/ihlaller.db`); Superadmin → İhlaller'de liste ve CSV.
- **Giriş kapısı modu:** kameraya en yakın kişi için büyük "GEÇEBİLİRSİNİZ / GİRİŞ YOK" ekranı.
- **Superadmin paneli:** model, kaynak, cihaz (GPU/CPU), zorunlu ekipman, sınıf başına güven eşiği; ayarlar `kayitlar/ayarlar.json`'da kalıcı. İsteğe bağlı şifre: `--yonetici-sifre`.
- **Veri toplama kısayolu:** yanlış tespit görülen kare **K** tuşuyla modelin tahminleriyle birlikte kaydedilir (sonraki eğitim için).
- İhlalde sesli uyarı (bip); `uygulama/sesler/ihlal.wav` konursa o çalar.

![Demo çıktısı](docs/referans/demo_cikti.jpg)

## 7. Bilinen sınırlamalar ve sıradaki işler

- Kendi verimiz **tek mekân** (lab) ve ağırlıkla **tek kişi** ile çekildi; kendi test setindeki yüksek sonuç başka kişi/ortamda bu kadar olmayabilir. Sıradaki adım: başka kişiler ve ikinci bir mekânla çekim (`docs/VERI_TOPLAMA_PLANI.md`, 2. aşama).
- Genel test setinde eldiven hâlâ en zayıf sınıf (0.57); kaçırılanların çoğu küçük/uzak eldiven.
- Maske yalnızca cerrahi maskeyi kapsıyor; FFP2/gaz maskesi gibi iş tipi solunum koruyucuları tanınmıyor.
- SH17'nin "el" etiketinde eldivenli eller de "çıplak el" olarak geçiyor; tam temizlik yapılmadı.
- Referans projedeki kimlik kartı okuma (OCR) ve e-posta uyarısı henüz yok.

## 8. Çalışma düzeni

- Her üye kendi dalında çalışır (`ozan-dev`, `eralp-dev`, `yakup-dev`), işler `dev`'de birleşir, `main` kararlı sürümdür. Kurallar: `mds/githubpush.md`.
- Commit geçmişi projenin gelişimini adım adım gösterir (iskelet → SH17 modeli → yakın plan → eldiven → v3 → veri temizliği + arayüz → v4 → v5).
- Büyük dosyalar (`data/raw`, `data/processed`, `data/kendi_v5`, `runs/`) `.gitignore`'da; yalnızca eğitilmiş modeller ve sonuç raporları repoda.

## 9. Referans

Proje, aşağıdaki çalışmanın amacı ve mimarisi örnek alınarak geliştirildi; kod yeniden yazıldı, `modeller/` altındaki modeller tamamen kendi eğittiklerimizdir. Başlangıçta denediğimiz referans modelleri (`ppe_detection`, `id_card_detection`) lisans dosyası olmadığı için bu repoda paylaşılmıyor; kendi kaynağından indirilip `modeller/referans/` altına konabilir:

- Atik, E., Semerci, S., Çetinbaş, Ö. — *Kişisel Koruyucu Donanım Tespit Sistemi*, Marmara Üniversitesi Bitirme Projesi, 2025. https://github.com/smhsmrc/170422824_Semih_Semerci_PPE-Detection
- Ultralytics YOLO: https://github.com/ultralytics/ultralytics
