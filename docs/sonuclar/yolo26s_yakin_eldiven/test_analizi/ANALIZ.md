# Test analizi — `kkd_yolo26s_yakin_eldiven.pt`

Test seti: `data/kkd_yakin.yaml` split=test (1631 görsel). IoU eşiği 0.5.

## 1. Kaynağa göre mAP50

| Kaynak | Görsel | mAP50 | mAP50-95 | eldiven | kask | kişi | maske | yelek |
|---|---|---|---|---|---|---|---|---|
| sh17 | 903 | 0.610 | 0.416 | 0.507 | 0.664 | 0.946 | 0.552 | 0.379 |
| hj | 600 | 0.746 | 0.570 | 0.548 | 0.952 | 0.908 | 0.404 | 0.920 |
| mask | 128 | 0.640 | 0.498 | 0.240 | 0.497 | 0.953 | 0.961 | 0.548 |
| tum | 1631 | 0.841 | 0.628 | 0.512 | 0.941 | 0.940 | 0.912 | 0.902 |

## 2. Kutu boyutuna göre recall (conf=0.25, alan = kutu alanı / görsel alanı)

| Sınıf | <%0.25 | %0.25–1 | >%1 |
|---|---|---|---|
| eldiven | 0.35 (25/71) | 0.49 (56/114) | 0.54 (82/151) |
| maske | 0.63 (37/59) | 0.94 (187/200) | 0.92 (182/198) |

## 3. Eldiven hataları (conf=0.25)

TP=163, FP=118, FN=173

| FP türü | Sayı |
|---|---|
| çıplak el (SH17 hands etiketi) | 31 |
| başka sınıfın kutusu (IoU≥0.5) | 0 |
| kişi kutusu içinde, etiketsiz bölge | 80 |
| arka plan | 7 |

| FN türü | Sayı |
|---|---|
| hiç tahmin yok | 159 |
| başka sınıf olarak tahmin edildi | 0 |
| konum hatası (0.1≤IoU<0.5) | 14 |

Kaynağa göre: FP sh17=81, hj=33, mask=4 · FN sh17=134, hj=35, mask=4

Not: "çıplak el" yalnızca SH17 görsellerinde ölçülebilir (orijinal `hands` etiketi). HJ/Mask'te bu FP'ler diğer başlıklara düşer.

## 4. En kötü 12 eldiven örneği

![](eldiven_en_kotu12.jpg)

## 5. Sınıf bazında önerilen conf eşiği (F1 max)

| Sınıf | conf | F1 | P | R |
|---|---|---|---|---|
| eldiven | 0.35 | 0.553 | 0.697 | 0.458 |
| kask | 0.34 | 0.902 | 0.909 | 0.894 |
| kişi | 0.35 | 0.893 | 0.886 | 0.900 |
| maske | 0.40 | 0.899 | 0.932 | 0.869 |
| yelek | 0.43 | 0.858 | 0.878 | 0.839 |
