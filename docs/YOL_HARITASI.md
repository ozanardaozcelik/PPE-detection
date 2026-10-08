# KKD Tespit Projesi — Referans Analizi ve Yol Haritası

**Ekip:** Ozan Arda Özçelik (2230656037) · Eralp Akyüz (2230656022) · Yakup Aydın (2230656042)
**Teslim şekli:** Çalışan uygulama + PowerPoint sunumu (tez/rapor yok)
**Tarih:** 08.10.2026

---

## 1. Referans Projenin Analizi

Referans: https://github.com/smhsmrc/170422824_Semih_Semerci_PPE-Detection
(Marmara Üniversitesi, 2025 Bahar bitirme tezi)

### 1.1 Bileşenler

| Klasör | Teknoloji | Ne yapıyor |
|---|---|---|
| `ppe/` | C++17, Qt6, OpenCV 4.5, libtorch 1.13 | Ana masaüstü uygulaması: kamera → tespit → takip → OCR → DB → mail |
| `ppe/model/` | C++ | `detection` (YOLOv5 çıkarım + NMS), `person` (kişinin KKD durumu), `crop`, `mail`, `id_card` |
| `ppe/include`, `ppe/src` | C++ | Takip algoritmaları: SORT, Centroid, ByteTrack, OC-SORT, DeepSORT (fabrika deseniyle seçilebilir) |
| `ppe/cpp_infer/` | PaddleOCR C++ | Yelek üzerindeki kimlik kartı numarasını okuma |
| `ppe/db/` | SQLite | `Images` (TrackID, görüntü, zaman, Helmet/Vest/Gloves/Mask) ve `Workers` (Ad, Soyad, CardID, Departman) tabloları |
| `ppe/ui/pages/` | Qt6 | Giriş, ana sayfa, ihlaller, çalışan listesi, ayarlar |
| `ppe-backend/` | Node.js, Express, SQLite | JWT ile auth, admin, dosya yükleme, izleme başlat/durdur, kamera akışı, günlük/haftalık/aylık istatistik, mail ayarları |
| `ppe-frontend/` | Vue 3, Vite | Web panel |
| `ppe/detection_model/` | TorchScript | Hazır eğitilmiş `ppe_detection` ve `id_card_detection` modelleri |

### 1.2 Sistem Akışı

```
Kamera → YOLO tespiti → Kişi takibi (Track ID) → Kişi–KKD eşleştirme
       → Kimlik kartı tespiti + OCR → İhlal kararı (ayarlarda seçili KKD'lere göre)
       → SQLite kaydı → E-posta uyarısı → Arayüz güncellemesi
```

İhlal mantığı (`person.cpp`): ayarlarda hangi KKD'ler zorunlu seçildiyse, kişide hepsi varsa "tam korumalı", yoksa ihlal.

### 1.3 Dikkat Edilecekler

- **Dataset ve eğitim kodu repoda yok.** Sadece eğitilmiş ağırlıklar var. Kendi datasetimizi bulup kendimiz eğitmemiz gerekiyor.
- **LICENSE dosyası yok.** README'de MIT rozeti olsa da lisans dosyası eklenmemiş. Kodu birebir almak yerine yeniden yazıyoruz ve referansı kaynak olarak gösteriyoruz.
- Derleme yolları macOS'a sabit (`/Users/semihsemerci/...`, Homebrew). Linux'ta doğrudan derlenmiyor.
- Repoda `.env` dosyaları ve dolu bir `.db` var. Bunlar **kesinlikle kopyalanmayacak.**
- Projenin boyutu yaklaşık 133 MB, büyük kısmı model ve OCR dosyaları.

---

## 2. Bizim Projemiz: Ne Aynı, Ne Farklı

| Konu | Referans | Biz |
|---|---|---|
| Amaç | KKD tespiti ve ihlal takibi | **Aynı** |
| KKD sınıfları | Baret, yelek, eldiven, maske | **Aynı** (dataset uygunsa) |
| Model | Hazır YOLOv5 TorchScript | **Kendi eğittiğimiz** YOLO (v8/11) |
| Takip | SORT + 4 alternatif | ByteTrack / BoT-SORT (karşılaştırmalı) |
| Kimlik kartı OCR | PaddleOCR (C++) | ✅ İsteniyor (PaddleOCR veya EasyOCR, Python) |
| İhlal veritabanı + geçmiş | SQLite | ✅ İsteniyor |
| Giriş / admin paneli | Node + Vue | ✅ İsteniyor |
| E-posta uyarısı | SMTP | İsteğe bağlı (sona bırakılabilir) |
| Dil | Türkçe arayüz | **Türkçe** arayüz, kod yorumları ve sunum |
| Çıktı | Tez + sunum | **Sadece sunum (.pptx)** |

---

## 3. Açık Kararlar (sonra konuşulacak)

1. **Uygulama teknolojisi:**
   - (a) Python + Streamlit: en hızlı, tek dil
   - (b) Python FastAPI + Vue: referansa en yakın web yapısı
   - (c) C++ Qt6: referansın aynısı, Linux'ta en zahmetlisi
2. **Dataset seçimi** (aşağıdaki adaylardan)
3. **Model boyutu:** YOLOv8n / v8s / YOLO11s (RTX 4050, 6 GB VRAM ile n ve s rahat eğitilir)
4. **Görev dağılımı:** kim hangi fazdan sorumlu

---

## 4. Araştırılacak Konular

### Dataset adayları
- Roboflow Universe: "Construction Site Safety", "PPE Detection", "Hard Hat Workers"
- SH17 Dataset: 17 sınıf, baret, yelek, eldiven ve maske içeriyor
- Kaggle: "Construction Site Safety Image Dataset"
- Kimlik kartı için: kendi çektiğimiz örnek fotoğraflar + Roboflow'da etiketleme

### Teknik
- YOLOv8 ile YOLO11 farkı, mAP metrikleri
- Takip algoritmaları: SORT, ByteTrack, DeepSORT (sunumda kısa bir literatür slaytı için)
- Kişi–KKD eşleştirme: KKD kutusunun kişi kutusunun içinde kalıp kalmadığı (IoU/içerme)
- OCR: PaddleOCR ile EasyOCR'ın doğruluk ve hız karşılaştırması

---

## 5. Yol Haritası

### Faz 0 — Kurulum
- [x] GitHub reposu (private) + ekip erişimi
- [ ] Python ortamı (`venv`, `ultralytics`, `opencv-python`)
- [ ] Klasör yapısı ve `CLAUDE.md`
- [ ] Teknoloji kararı (Bölüm 3)

### Faz 1 — Dataset
- [ ] Dataset seçimi ve indirilmesi (YOLO formatında)
- [ ] Sınıfları birleştirme/eşleme (ör. `hardhat` → `baret`)
- [ ] Train/val/test ayrımı
- [ ] Sınıf dağılımı grafikleri (sunum için)
- [ ] Kimlik kartı alt dataseti

### Faz 2 — Model Eğitimi
- [ ] Temel eğitim (YOLOv8n)
- [ ] Daha büyük model / hiperparametre denemeleri
- [ ] Metrikler: mAP@50, mAP@50-95, precision, recall, karışıklık matrisi
- [ ] Kimlik kartı tespit modeli

### Faz 3 — Uygulama
- [ ] Görüntü/video/kamera üzerinde tespit
- [ ] Kişi takibi (Track ID)
- [ ] Kişi–KKD eşleştirme ve ihlal kuralı (ayarlardan zorunlu KKD seçimi)
- [ ] Kimlik kartı OCR → çalışan eşleme
- [ ] SQLite: `ihlaller`, `calisanlar`, `kullanicilar` tabloları
- [ ] Giriş ekranı + admin paneli (kullanıcı yönetimi, istatistikler)
- [ ] İhlal geçmişi ekranı (filtre, görüntü, tarih)
- [ ] (İsteğe bağlı) E-posta uyarısı

### Faz 4 — Sunum
- [ ] Demo videosu
- [ ] PowerPoint: Problem → Amaç → Literatür → Dataset → Yöntem → Mimari → Sonuçlar → Demo → Sonuç ve Gelecek → Kaynaklar

---

## 6. Planlanan Agent (Claude Code) Yapısı

Proje başladığında `.claude/agents/` altına kurulacak:

| Ajan | Sorumluluk |
|---|---|
| `veri-ajani` | Dataset indirme, format dönüşümü, sınıf eşleme, istatistik grafikleri |
| `egitim-ajani` | Eğitim konfigürasyonu, eğitimi çalıştırma, metrik raporu |
| `uygulama-ajani` | Tespit/takip/ihlal mantığı, OCR, veritabanı, arayüz, auth |
| `sunum-ajani` | Sonuç görsellerini toplama, slayt içeriği, `.pptx` üretimi |

Ana oturum koordinatör olarak çalışır ve her faz sonunda ekiple kontrol eder.

---

## 7. Hedef Klasör Yapısı (taslak)

```
kkd-tespit/
├── data/            # dataset (git dışı) + data.yaml
├── egitim/          # eğitim scriptleri ve konfigler
├── uygulama/        # tespit, takip, ihlal, ocr, db, arayüz
├── modeller/        # eğitilmiş ağırlıklar (git dışı)
├── sunum/           # .pptx ve görseller
└── docs/            # bu yol haritası ve notlar
```
