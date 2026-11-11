# 🦺 KKD (Kişisel Koruyucu Donanım) Tespit Sistemi

Görüntü işleme ve derin öğrenme kullanarak çalışanların baret, yelek, eldiven ve maske kullanımını gerçek zamanlı tespit eden, ihlalleri kaydeden sistem.

> Durum: **Kendi eğittiğimiz YOLO26s modeli ile webcam demosu çalışıyor.** Yol haritası: [docs/YOL_HARITASI.md](docs/YOL_HARITASI.md) · Ekipman ve referans: [docs/EKIPMAN_VE_REFERANS.md](docs/EKIPMAN_VE_REFERANS.md)

## ▶️ Hızlı Demo

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python uygulama/webcam_demo.py
```

Varsayılan model `modeller/kkd_yolo26s_yakin_eldiven.pt` (test mAP50: kask 0.94, kişi 0.94, maske 0.91, yelek 0.90, eldiven 0.51). Sonuçlar: [docs/sonuclar/yolo26s_yakin_eldiven/SONUC.md](docs/sonuclar/yolo26s_yakin_eldiven/SONUC.md)

![Demo çıktısı](docs/referans/demo_cikti.jpg)

## 🚀 Başlarken

```bash
git clone https://github.com/ozanardaozcelik/PPE-detection.git
cd PPE-detection
bash scripts/kurulum.sh   # hesabını algılar, kendi branch'ine geçirir
```

Branch yapısı ve push kuralları: [mds/githubpush.md](mds/githubpush.md)

## 👥 Ekip

| Ad Soyad | Öğrenci No |
|---|---|
| Ozan Arda Özçelik | 2230656037 |
| Eralp Akyüz | 2230656022 |
| Yakup Aydın | 2230656042 |

## 📚 Referans

Bu proje, aşağıdaki çalışmanın amacı ve mimarisi örnek alınarak geliştirilmektedir. `modeller/referans/` altındaki eğitilmiş modeller bu çalışmaya aittir:

- Atik, E., Semerci, S., Çetinbaş, Ö. — *Kişisel Koruyucu Donanım Tespit Sistemi*, Marmara Üniversitesi Bitirme Projesi, 2025. https://github.com/smhsmrc/170422824_Semih_Semerci_PPE-Detection
