# Referans Projeden Alınanlar ve Alınacak KKD Ekipmanı

Kaynak: https://github.com/smhsmrc/170422824_Semih_Semerci_PPE-Detection

## 1. Repoya alınanlar

> Not: Referans projenin modelleri (`modeller/referans/`), final raporu ve rapordan alınan görseller (`docs/referans/` altında, `demo_cikti.jpg` hariç) lisans dosyası olmadığı için açık repoda paylaşılmıyor; ekipte yerel olarak duruyor. Kaynak: referans repo.

| Dosya | Açıklama |
|---|---|
| `modeller/referans/ppe_detection.torchscript` | YOLOv5, 640x640, 5 sınıf: `gloves, helmet, human, mask, vest` (bu sırayla) |
| `modeller/referans/id_card_detection.torchscript` | YOLOv5, 1 sınıf: yelek üzerindeki ID kartı (`ID_tag`) |
| `uygulama/webcam_demo.py` | Bizim yazdığımız Python demo: webcam/video/görüntü üzerinde tespit + KKD durum paneli |
| `docs/referans/Bitirme_Projesi_Final_Raporu.docx` | Referans projenin final raporu (dataset, hiperparametreler, sonuçlar) |
| `docs/referans/*.jpg/png` | Rapordan örnek görseller ve karışıklık matrisi |

**Alınmayanlar:** C++/Qt uygulaması (macOS'a bağlı, Linux'ta derlenmiyor), Node/Vue panel, `.env` dosyaları, dolu `.db` dosyası, PaddleOCR C++ dosyaları.

## 2. Dataset durumu

Referans repoda **dataset ve eğitim kodu yok.** Rapora göre:

- Kendi çektikleri, LabelImg ile elle etiketlenmiş özel bir dataset (yayınlanmamış)
- Sınıflar: `helmet`, `vest`, `gloves`, `mask`, `human`
- Bölme: %70 eğitim / %20 doğrulama / %10 test
- Albumentations ile augmentation; renk çeşitliliği için kanal değiştirme (RGB → BGR / GRB)
- Kamera **kapı girişinde, kişiye karşıdan (frontal), boydan** bakıyor
- Eğitim: YOLOv5, 640x640, 200 epoch, batch 64, lr 0.01
- Sonuç: mAP@0.5 = 0.994, mAP@0.5:0.95 = 0.955. Zayıf nokta: `vest` ↔ `human` karışıyor (0.21)

Bu yüzden datasetimizi kendimiz oluşturacağız: aldığımız ekipmanla kendi fotoğraflarımız + gerekirse açık datasetler (Roboflow, SH17). Etiket sınıflarını aynı sırada tutarsak (`gloves, helmet, human, mask, vest`) referans modelle doğrudan karşılaştırabiliriz.

## 3. Alınacak ekipman (referans modelin eğitildiği görünüm)

Rapordaki görsellerden çıkan ekipman:

| KKD | Görünüm | Öneri |
|---|---|---|
| **Kask** | **Beyaz** baret (masada sarı baret de var) | 1 beyaz baret (asıl), istenirse 1 sarı |
| **Yelek** | **Turuncu** ve **neon sarı** reflektif yelek, gri reflektif şeritli | 1 turuncu + 1 neon sarı, düz model (önü fermuarlı/cırtlı) |
| **Eldiven** | **Kırmızı bilekli, beyaz/gri avuçlu** iş eldiveni (deri/kumaş karışımı) | 1 çift kırmızı manşetli iş eldiveni |
| **Maske** | **Beyaz** cerrahi/toz maskesi | 1 kutu beyaz maske |
| ID kartı (isteğe bağlı) | Yeleğin sağ göğsüne takılan beyaz kart, üstünde büyük 3 haneli numara | Kartlık + beyaz kâğıda basılmış numara |

Görseller: `docs/referans/ornek_tam_kkd.png` (turuncu yelek, beyaz kask), `docs/referans/ornek_arayuz_sari_yelek.jpg` (sarı yelek).

## 4. Demo çalıştırma

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python uygulama/webcam_demo.py              # webcam
.venv/bin/python uygulama/webcam_demo.py --kaynak 1   # harici kamera
.venv/bin/python uygulama/webcam_demo.py --kaynak docs/referans/ornek_tam_kkd.png
```

Tuşlar: `q` çıkış, `s` ekran görüntüsü. RTX 4050'de kare başına ~16 ms (≈60 FPS).

**Demo ipuçları:** Model boydan, karşıdan çekilmiş görüntülerle eğitildi. Laptop kamerasına çok yakın oturunca `Kisi`/`Yelek` kaçabilir. Kamerayı 2–3 m uzağa koyup ayakta, karşıdan durun; ortam iyi aydınlatılmış olsun.
