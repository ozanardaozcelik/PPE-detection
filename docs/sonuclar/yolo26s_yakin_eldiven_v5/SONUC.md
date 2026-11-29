# v5 — kendi ekipmanımızla toplanan veri eklendi

**Karar: kabul ölçütü geçti, v5 arayüzün varsayılan modeli.** Model: `modeller/kkd_yolo26s_yakin_eldiven_v5.pt`.

## Ne değişti

- **Yeni veri:** Eralp'in arayüz kamerasıyla (1280×720) lab'da çektiği 607 kare (`data/kendi_v5/`, ayrıntı: `docs/KKD_V5_OKUBENI.md`). v4 ile ön etiketlendi, **hepsi elle kontrol edildi**. Video bazlı bölme: train 401 · val 111 · test 95 (videolar arası sızıntı yok, kontrol edildi).
- **Eğitim verisi:** temizlenmiş kkd_v3 train (9.252) + kendi_v5 train ×3 tekrar (1.203) = 10.455 görsel. Val: kkd_v3 val + kendi_v5 val. Kurulum: `egitim/kkd_v5_hazirla.py`.
- **Eğitim:** v4'ten ince ayar, SGD lr0=0.003, 12 epoch (en iyi: 10. epoch). Script: `egitim/egit_v5.py`.
- **Değerlendirme:** v4 ve v5 üç test setinde aynı etiketlerle (`egitim/degerlendir_v5.py`).

## Kendi test setimiz (95 kare, eğitimde yok), mAP50

| Sınıf | v4 | v5 | Fark |
|---|---|---|---|
| **Eldiven** | 0.577 | **0.886** | **+0.309** |
| Kask | 0.989 | 0.991 | +0.003 |
| Kişi | 0.992 | 0.995 | +0.003 |
| Maske | 0.934 | 0.926 | −0.008 |
| Çıplak el | 0.936 | 0.977 | +0.041 |
| Ortalama mAP50 | 0.886 | **0.955** | +0.069 |
| Ortalama mAP50-95 | 0.841 | 0.880 | +0.039 |

(Test videolarında yelek yok.)

Eldiven F1-max: P 0.63 → **0.94**, R 0.51 → **0.81**.

| Eldiven hataları (kendi test, conf=0.25) | v4 | v5 |
|---|---|---|
| TP | 22 | **30** |
| FP | 22 | **9** |
| FN | 15 | **7** |
| · eldiveni çıplak el sanma | 15 | 3 |

## Eski test seti (1631 görsel), mAP50

| Sınıf | v4 | v5 | Fark |
|---|---|---|---|
| Eldiven | 0.563 | 0.572 | +0.009 |
| Kask | 0.947 | 0.945 | −0.002 |
| Kişi | 0.940 | 0.936 | −0.005 |
| Maske | 0.864 | 0.873 | +0.009 |
| Yelek | 0.913 | 0.908 | −0.005 |
| Çıplak el | 0.845 | 0.856 | +0.011 |
| Ortalama mAP50 | 0.846 | 0.848 | +0.002 |

Eldiven yanlış alarmı burada da azaldı: FP 78 → 63.

## Dış test (CPPE, 150 görsel), mAP50

| Sınıf | v4 | v5 | Fark |
|---|---|---|---|
| Eldiven | 0.827 | 0.843 | +0.016 |
| Kask | 0.900 | 0.891 | −0.009 |
| Kişi | 0.984 | 0.988 | +0.004 |
| Yelek | 0.938 | 0.944 | +0.006 |
| Çıplak el | 0.665 | 0.666 | +0.002 |
| Ortalama mAP50 | 0.863 | 0.866 | +0.003 |

## Kabul ölçütü

Eski testte kask/kişi/yelek en fazla 0.01 düşebilir (en büyük düşüş −0.005) ve kendi testte ortalama artmalı (0.886 → 0.955): **geçti**. Model kendi verimize uyarken eski veriyi unutmadı.

## Sınırlamalar

- Kendi verinin tamamı **tek mekân (lab)** ve test dahil ağırlıkla **tek kişi** (Eralp). Kendi test setindeki büyük iyileşme kısmen aynı kişi/ortamdan gelmesinden kaynaklanıyor olabilir; başka kişi/mekânda bu kadar olmayabilir.
- Kendi testte eldiven örneği az (37 kutu); +0.309'un güven aralığı geniş.
- Sıradaki adım (2. aşama): başka kişi(ler) ve ikinci mekânla çekim; özellikle test için train'de olmayan bir kişi.
