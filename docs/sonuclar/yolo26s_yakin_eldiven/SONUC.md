# Eldiven odaklı ince ayar — `kkd_yolo26s_yakin_eldiven.pt`

**Varsayılan model.** Webcam demosu ve veri toplama aracı bu modeli kullanır.

## Model zinciri

1. `kkd_yolo26s_sh17.pt`: SH17 (8099 görsel, sızıntısız gruplu bölme), 34 epoch, test mAP50 0.549
2. `kkd_yolo26s_yakin.pt`: yakın plan ince ayarı (HJ + Face Mask + SH17 yakın kareler), 20 epoch, test mAP50 0.835. Repoya eklenmedi; bir sonraki adım her sınıfta ondan eşit ya da daha iyi.
3. **`kkd_yolo26s_yakin_eldiven.pt`**: eldiven odaklı ince ayar, 5 epoch, test mAP50 0.841

## Yöntem

- Train: `kkd_yakin` train setinin tamamı (diğer sınıflar unutulmasın diye) + eldivenli 943 görsel 3 kez daha kopyalandı (4x oversample). Toplam 11231 görsel.
- Val/test: `kkd_yakin` ile birebir aynı (adil karşılaştırma için).
- Başlangıç `kkd_yolo26s_yakin.pt`. SGD, lr0=0.002, lrf=0.1, warmup 0.5, close_mosaic 2, 5 epoch.

## Test sonuçları (1631 görsel, mAP50)

| Sınıf | Önce (`yakin`) | Sonra (`yakin_eldiven`) | Fark |
|---|---|---|---|
| Eldiven | 0.487 | 0.512 | +0.025 |
| Kask | 0.940 | 0.941 | +0.001 |
| Kişi | 0.938 | 0.940 | +0.002 |
| Maske | 0.910 | 0.912 | +0.003 |
| Yelek | 0.901 | 0.902 | +0.001 |
| **Ortalama mAP50** | 0.835 | 0.841 | +0.006 |
| **Ortalama mAP50-95** | 0.627 | 0.628 | +0.001 |

Kabul ölçütü (kask/kişi/maske/yelek en fazla 0.01 düşebilir): **geçti**. Ham değerler `karsilastirma.json` dosyasında.

## Notlar

- Test etiketlerinin bir kısmı (HJ'de kişi/maske/eldiven, Face Mask'te kişi/kask/yelek) SH17 modeliyle otomatik üretildi. Skor biraz iyimser olabilir; asıl doğrulama sınıfta webcam ile yapılmalı.
- Eldiven etiketlerinin çoğu SH17'nin elle yapılmış etiketleri. Kalan açık büyük ihtimalle küçük/uzak eldivenlerden geliyor. Daha fazla artış için `egitim/veri_topla.py` ile yakın plan eldiven verisi toplanmalı.
