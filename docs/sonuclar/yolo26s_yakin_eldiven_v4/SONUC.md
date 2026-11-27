# v4 — temizlenmiş veriyle ince ayar

**Karar: kabul ölçütü geçti, v4 arayüzün varsayılan modeli.** Model: `modeller/kkd_yolo26s_yakin_eldiven_v4.pt`.

## Ne değişti

- **Veri:** v3 ile aynı görseller, temizlenmiş etiketler (`docs/sonuclar/veri_temizligi_2026-11-27.md`):
  - Yanlış pseudo-label temizliği (HJ eldivenlerinin %51'i yanlıştı; 105'i çıplak ele çevrildi).
  - **Maske sınıfı artık yalnızca cerrahi maske** (FFP2/N95, kumaş, siyah maske etiketleri silindi; 2.423 cerrahi maske kaldı).
  - Model destekli 2. tur: 197 eksik etiket eklendi (çoğu el), 39 sınıf düzeltmesi.
- **Eğitim:** `kkd_yolo26s_yakin_eldiven_v3.pt`'den ince ayar, 6 sınıf, SGD lr0=0.003, 14 epoch (en iyi: 12. epoch). Script: `egitim/egit_v4.py`.
- **Değerlendirme:** v3 ve v4 **aynı, temizlenmiş** test etiketleriyle ölçüldü (`egitim/degerlendir_v4.py`). Bu yüzden v3'ün buradaki sayıları eski raporlardakinden farklıdır (özellikle maske: eski tanımla eğitilen v3, FFP2'leri maske dediği için yeni etiketlerde düşük çıkıyor).

## Test (1631 görsel), mAP50

| Sınıf | v3 | v4 | Fark |
|---|---|---|---|
| Eldiven | 0.531 | 0.563 | **+0.032** |
| Kask | 0.943 | 0.947 | +0.005 |
| Kişi | 0.943 | 0.940 | −0.003 |
| Maske (cerrahi) | 0.630 | **0.864** | **+0.234** |
| Yelek | 0.909 | 0.913 | +0.004 |
| Çıplak el | 0.813 | 0.845 | **+0.032** |
| Ortalama mAP50 | 0.795 | **0.846** | +0.051 |
| Ortalama mAP50-95 | 0.579 | **0.617** | +0.038 |

Kabul ölçütü (kask/kişi/yelek en fazla 0.01 düşebilir): **geçti** (en büyük düşüş kişi −0.003).

## F1-max noktasında precision / recall (test)

| Sınıf | P v3→v4 | R v3→v4 | F1 v3→v4 | v4 eşik |
|---|---|---|---|---|
| Eldiven | 0.61 → **0.74** | 0.51 → 0.49 | 0.554 → 0.592 | 0.31 |
| Kask | 0.90 → 0.91 | 0.90 → 0.90 | 0.901 → 0.907 | 0.41 |
| Kişi | 0.91 → 0.90 | 0.88 → 0.88 | 0.894 → 0.888 | 0.36 |
| Maske | 0.59 → **0.79** | 0.91 → 0.87 | 0.718 → 0.828 | 0.45 |
| Yelek | 0.87 → 0.88 | 0.87 → 0.85 | 0.869 → 0.865 | 0.48 |
| Çıplak el | 0.86 → 0.88 | 0.73 → 0.75 | 0.788 → 0.811 | 0.40 |

## Dış test (CPPE, 150 görsel), mAP50

| Sınıf | v3 | v4 | Fark |
|---|---|---|---|
| Eldiven | 0.825 | 0.827 | +0.002 |
| Kask | 0.886 | 0.900 | +0.013 |
| Kişi | 0.975 | 0.984 | +0.010 |
| Yelek | 0.939 | 0.938 | −0.001 |
| Çıplak el | 0.653 | 0.665 | +0.012 |
| Ortalama mAP50 | 0.856 | 0.863 | +0.007 |

(Dış testte maske etiketi yok; CPPE'deki eski sözde maske etiketleri temizlikte silindi.)

## Eldiven hataları (test, conf=0.25)

| | v3 | v4 |
|---|---|---|
| TP | 155 | 150 |
| **FP toplam** | **122** | **78** (−36%) |
| · çıplak el | 35 | 19 |
| · kişi içinde etiketsiz bölge | 79 | 50 |
| · arka plan | 8 | 9 |
| FN toplam | 146 | 151 |
| · hiç tahmin yok | 104 | 105 |
| · çıplak el diye tahmin | 30 | 32 |

## Yorum

- **En büyük kazanç maskede:** v4 artık sadece cerrahi maskeyi maske diyor; precision 0.59 → 0.79.
- **Eldivende yanlış alarm %36 azaldı** (122 → 78), çıplak eli eldiven sanma neredeyse yarıya indi (35 → 19). Ancak eldiven recall'u hâlâ ~0.5: eldivenlerin yarısı kaçıyor. Kaçanların çoğu küçük/uzak eldiven ("hiç tahmin yok" 105).
- Kask, kişi, yelek yerinde; dış testte de hafif iyileşme var.
- Sıradaki adım: kendi ekipmanımızla yakın/orta plan veri (v5) — plan: `docs/VERI_TOPLAMA_PLANI.md`.
