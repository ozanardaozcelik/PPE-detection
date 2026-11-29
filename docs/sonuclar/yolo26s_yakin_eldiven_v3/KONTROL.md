# v3 güvenilirlik kontrolü — overfit, veri sızıntısı, precision/recall

Model: `modeller/kkd_yolo26s_yakin_eldiven_v3.pt` · Kontrol tarihi: 2026-11-27

**Özet:** Overfit ve train↔test sızıntısı yok; test sonuçları gerçekten görülmemiş görsellerde ölçülmüş. Kask, kişi, maske ve yelek iyi (F1 ≈ 0.87–0.90), eldiven zayıf (F1 0.53). Ancak sonuçlar veri kaynağına göre belirgin değişiyor; iş yerinde kullanmadan önce o ortamın kendi görüntüleriyle test edilmeli.

## 1. Overfit (eğitim eğrileri, `runs/yolo26s_yakin_eldiven_v3/results.csv`)

| Epoch | train box | train cls | val box | val cls | val mAP50 |
|---|---|---|---|---|---|
| 1 | 1.040 | 1.073 | 1.034 | 0.891 | 0.803 |
| 4 | 1.022 | 0.750 | 0.991 | 0.745 | 0.835 |
| 6 | 1.003 | 0.725 | 0.965 | 0.700 | 0.849 |
| 8 | 0.905 | 0.547 | 0.972 | 0.706 | 0.843 |

Val kaybı train kaybıyla birlikte düşüyor, yükselmiyor. Son 2 epoch'taki ani train düşüşü YOLO'nun `close_mosaic` davranışı (mosaic augmentation kapanıyor); val kaybı sabit kaldı. Önceki eğitimlerde (`yakin`, `yakin_eldiven`) de aynı tablo var.

## 2. Veri sızıntısı

| Kontrol | val (1606) | test (1631) | dış test (150) |
|---|---|---|---|
| Train ile birebir aynı dosya (MD5) | 0 | 0 | 0 |
| Train'e görsel olarak çok yakın (dHash ≤5/256 bit) | 0 | 1 | 0 |
| Train'e görsel olarak yakın (dHash ≤12/256 bit) | 0 | 2 | 0 |

Scriptler: `scripts/sizinti_kontrol.py`, `scripts/yakin_kopya_kontrol.py` (argüman: `data/processed`).

Not: Dış test CPPE veri setinden; v3 eğitimine CPPE'nin ayrı 850 görseli eklendi. Dış test görselleri eğitimde yok, ama aynı veri setinden geldiği için v3 için tamamen "yabancı" sayılmaz.

## 3. Precision / Recall (test, 1631 görsel, IoU 0.5, sınıf başına F1-max eşiği)

| Sınıf | conf | Precision | Recall | F1 |
|---|---|---|---|---|
| Kask | 0.34 | 0.911 | 0.891 | 0.901 |
| Kişi | 0.36 | 0.882 | 0.905 | 0.893 |
| Maske | 0.54 | 0.951 | 0.849 | 0.897 |
| Yelek | 0.42 | 0.903 | 0.837 | 0.868 |
| Çıplak el | 0.40 | 0.848 | 0.727 | 0.783 |
| Eldiven | 0.30 | 0.605 | 0.464 | 0.525 |

Küçük kutularda recall düşüyor: eldiven 0.37, maske 0.66 (kutu alanı görselin %0.25'inden küçükse). Ayrıntı: `test_analizi/ANALIZ.md`.

## 4. Kaynağa göre fark (mAP50)

| Kaynak | kask | yelek | eldiven |
|---|---|---|---|
| SH17 (fabrika, uzak çekim) | 0.695 | 0.424 | 0.535 |
| HJ (inşaat, yakın çekim) | 0.955 | 0.926 | 0.442 |

Bir kısmı kaynakların eksik etiketlemesinden olabilir, ama kamera açısı/mesafe değişince performansın ciddi değiştiğini gösteriyor.

## 5. Eldiven sınıfı ne içeriyor

Train'den rastgele 48 eldiven kesitinin büyük çoğunluğu iş eldiveni (örgü, kaplamalı, deri, inşaat eldiveni); yaklaşık 5'i tek kullanımlık nitril/lateks/medikal eldiven. Model asıl olarak iş eldivenini öğrenmiş, ince tek kullanımlık eldiveni de eldiven sayabilir.

## 6. İş yerinde kullanım önerisi

1. İş yerinin kendi kamerasından 100–200 görsel etiketleyip modeli onunla test edin.
2. İlk aşamada kask ve yelek uyarısıyla sınırlı kalın; eldiven uyarısı yanlış alarm üretir.
3. Sistem iş güvenliği denetiminin yerine değil, yardımcısı olarak kullanılmalı.
