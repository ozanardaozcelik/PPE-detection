# KKD v5 verisi + veri toplama / etiket kontrol aracı

Hazırlayan: Eralp · 2026-11-29

## Kurulum
Zip'i **repo köküne** (PPE-detection/) aç. Şunlar gelir:
- `uygulama/veri_toplama.py` — çekim + v4 ön etiket + etiket kontrol aracı
- `data/kendi_v5/` — images/, labels/ (YOLO txt, 6 sınıf: gloves, helmet, human, mask, vest, no_gloves), kayit.json, classes.txt, train/val/test.txt
- `data/kendi_v5.yaml` — eğitim için (video bazlı bölme)

`data/kendi_v5/` büyük; repoya girmesin diye `.gitignore`'a ekle:
```
data/kendi_v5/
data/kendi_v5_paket_*.zip
```

## Aracı açmak
```
.venv/bin/python uygulama/veri_toplama.py
```
"Etiket kontrol" sekmesinde açılır (kamera başlamaz). Solda kareler sınıfa ya da videoya göre gruplu.
Kutu çiz: sağdan sınıf seç (1–6) + sürükle · tıkla = seç · köşeden boyutlandır · sağ tık = sil · Ctrl+Z geri al · H kutuları gizle · ←/→ gez · Enter = doğru, sonraki.
Değişiklikler kareden çıkınca otomatik kaydedilir. ("Çekim" sekmesine geçersen kamera açılır ve v4 modeli `modeller/` altından yüklenir.)

## Veri
- 607 kare, hepsi elle kontrol edildi (607 ✓); 32 kare boş arka plan (boş etiket).
- Kutu sayıları: gloves 504, helmet 246, human 639, mask 231, vest 243, no_gloves 447
- Kayıt: 1280x720 webcam, 1 kare/sn, v4 ile ön etiket (F1-max eşikleri) → elle düzeltildi.
- Hepsi tek mekân (lab), çoğu tek kişi (Eralp); 2+ Kişi kutulu kare: 64.
- Dosya adındaki kXX/zXX durum kodu sadece bilgi amaçlı; eğitimde sadece kutular önemli.

## Bölme (öneri)
Aynı videonun kareleri birbirine çok benzediği için bölme **video bazlı** (sızıntı olmasın):
train 401 · val 111 · test 95 kare.
Videolar (mp4) pakette yok (~1 GB); istersen ayrıca gönderirim.

## Fine-tune notu
Veri tek kişi/tek mekân olduğundan sadece bununla eğitmek unutmaya yol açabilir; kkd_v3 ile karıştırıp
(v4'teki gibi düşük lr, az epoch) eğitip hem kkd_v3 test + CPPE dış testte hem de kendi_v5 testte v4 ile kıyaslamak iyi olur.
