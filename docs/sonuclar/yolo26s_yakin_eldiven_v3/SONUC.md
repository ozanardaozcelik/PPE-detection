# Eldiven v3 — 6. sınıf `no_gloves` (çıplak el)

**Karar: varsayılan yapılmadı.** Varsayılan model `kkd_yolo26s_yakin_eldiven.pt` olarak kalıyor. Kabul ölçütü geçti, ancak eldiven yanlış alarmı (FP) v1'e göre azalmadı (118 → 126). v3 modeli (`kkd_yolo26s_yakin_eldiven_v3.pt`) repoya eklenmedi; yerelde duruyor.

## Kurulum

- Sınıflar: `gloves, helmet, human, mask, vest, no_gloves`. İlk 5 sınıfın ID'leri aynı, `no_gloves` = 5.
- `no_gloves` kaynakları: SH17 ham `hands` etiketleri ve Construction-PPE `no_gloves` etiketleri. Eldivenle IoU≥0.3 çakışan el kutuları atıldı (train 60, val 3, test 11).
- Train: 9252 görsel (kkd_yakin 8402 + CPPE 850), 10660 `no_gloves` kutusu. Kutu oranları: eldiven %7.2, kask %16.3, kişi %34.0, maske %5.9, yelek %13.6, çıplak el %23.1.
- Val/test: kkd_yakin ile aynı görseller ve ilk 5 sınıfın aynı etiketleri, üzerine `no_gloves` eklendi. Dış test: CPPE'den ayrılan 150 görsel.
- Sınırlama: HJ ve Face Mask görsellerindeki eller etiketsiz (bu kaynaklarda el etiketi yok).
- Model: `kkd_yolo26s_yakin_eldiven.pt`'nin sınıf katmanları 5→6 genişletildi, ilk 5 sınıfın ağırlıkları birebir korundu. SGD lr0=0.003, 8 epoch.

## Test (1631 görsel), mAP50

| Sınıf | v1 (`eldiven.pt`) | v3 | Fark |
|---|---|---|---|
| Eldiven | 0.512 | 0.514 | +0.002 |
| Kask | 0.941 | 0.940 | −0.001 |
| Kişi | 0.940 | 0.943 | +0.003 |
| Maske | 0.912 | 0.919 | +0.007 |
| Yelek | 0.902 | 0.902 | +0.001 |
| Çıplak el | – | 0.808 | – |
| İlk 5 ortalama | 0.841 | 0.844 | +0.002 |

Kabul ölçütü (kask/kişi/maske/yelek en fazla 0.01 düşebilir): **geçti**.

## Dış test (CPPE, 150 görsel), mAP50

| Sınıf | v1 | v3 | Fark |
|---|---|---|---|
| Eldiven | 0.788 | 0.825 | +0.037 |
| Kask | 0.863 | 0.886 | +0.023 |
| Kişi | 0.962 | 0.975 | +0.012 |
| Yelek | 0.828 | 0.939 | +0.111 |
| Maske* | 0.830 | 0.830 | 0.000 |
| Çıplak el | – | 0.653 | – |

\* Dış testteki maske etiketleri eski modelin sözde etiketleri (12 kutu); anlamlı değil.

## Eldiven hataları (test, conf=0.25)

| | v1 | v3 |
|---|---|---|
| TP | 163 | 163 |
| FP toplam | 118 | 126 |
| · çıplak el (SH17 `hands`) | 31 | 27 |
| · kişi içinde etiketsiz bölge | 80 | 94 |
| · arka plan | 7 | 5 |
| FN toplam | 173 | 173 |
| · hiç tahmin yok | 159 | 124 |
| · başka sınıf (çıplak el) diye tahmin | 0 | 34 |

Yorum: Çıplak elden gelen yanlış alarm azaldı (31→27). Buna karşın kişi içindeki etiketsiz bölgelerden gelen FP arttı ve 34 eldiven artık "çıplak el" diye tahmin ediliyor. Eldiven ile el ayrımı tam oturmadı. Dış testte (yakın/orta plan inşaat görüntüleri) v3 belirgin şekilde daha iyi. Ayrıntılar `test_analizi/ANALIZ.md` dosyasında.
