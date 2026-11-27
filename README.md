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

## 🖥️ Arayüz (PyQt5)

```bash
.venv/bin/pip install -r requirements.txt      # PyQt5 dahil
.venv/bin/python uygulama/kkd_arayuz.py         # webcam 0
.venv/bin/python uygulama/kkd_arayuz.py --kaynak video.mp4 --kapi --otomatik
.venv/bin/python uygulama/kkd_arayuz.py --yonetici-sifre 1234   # Superadmin paneli şifreli
```

- **Kullanıcı ekranı:** canlı görüntü, genel durum ("Tam korumalı" / "Kask eksik"), ekipman kartları, son olaylar. F11 tam ekran, Boşluk başlat/durdur.
- **Kişi bazlı kontrol:** ekipman kişinin kutusuna konumuna göre atanır (kask başta, yelek gövdede, eldiven elde); her kişi için ayrı ihlal. Yakın çekimde kişi kutusu çıkmazsa ekipman/el görüldüğünde kadrajda bir kişi var sayılır.
- **İhlal kaydı:** ihlal anının fotoğrafı `kayitlar/ihlaller/TARİH/`, kaydı `kayitlar/ihlaller.db` (SQLite). Superadmin → İhlaller sekmesinde liste ve CSV dışa aktarma.
- **Giriş kapısı modu:** kameraya en yakın kişi için büyük "GEÇEBİLİRSİNİZ / GİRİŞ YOK" ekranı.
- **Superadmin** (sağ üst): model, kaynak, cihaz (otomatik: GPU'da yer varsa GPU), aynalama, zorunlu ekipman, sınıf eşikleri, ardışık kare sayıları, ses. Ayarlar `kayitlar/ayarlar.json` dosyasında kalıcı.
- **Ses:** ihlalde "bip bip bip"; `uygulama/sesler/ihlal.wav` konursa bip yerine o çalar.
- Yazı tipi: Chakra Petch (`uygulama/fontlar/`, SIL Open Font License).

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
