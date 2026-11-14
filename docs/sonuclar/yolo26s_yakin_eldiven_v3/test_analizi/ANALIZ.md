# Test analizi — `kkd_yolo26s_yakin_eldiven_v3.pt`

Test seti: `data/kkd_yakin.yaml` split=test (1631 görsel). IoU eşiği 0.5.

## 1. Kaynağa göre mAP50

| Kaynak | Görsel | mAP50 | mAP50-95 | eldiven | kask | kişi | maske | yelek | çıplak el |
|---|---|---|---|---|---|---|---|---|---|
| sh17 | 903 | 0.666 | 0.447 | 0.535 | 0.695 | 0.951 | 0.565 | 0.424 | 0.824 |
| hj | 600 | 0.746 | 0.554 | 0.442 | 0.955 | 0.915 | 0.495 | 0.926 | – |
| mask | 128 | 0.591 | 0.454 | 0.310 | 0.332 | 0.955 | 0.964 | 0.395 | – |
| tum | 1631 | 0.837 | 0.608 | 0.514 | 0.941 | 0.941 | 0.919 | 0.899 | 0.808 |

## 2. Kutu boyutuna göre recall (conf=0.25, alan = kutu alanı / görsel alanı)

| Sınıf | <%0.25 | %0.25–1 | >%1 |
|---|---|---|---|
| eldiven | 0.37 (26/71) | 0.43 (49/114) | 0.58 (88/151) |
| maske | 0.66 (39/59) | 0.94 (187/200) | 0.92 (183/198) |

## 3. Eldiven hataları (conf=0.25)

TP=163, FP=126, FN=173

| FP türü | Sayı |
|---|---|
| çıplak el (SH17 hands etiketi) | 27 |
| başka sınıfın kutusu (IoU≥0.5) | 0 |
| kişi kutusu içinde, etiketsiz bölge | 94 |
| arka plan | 5 |

| FN türü | Sayı |
|---|---|
| hiç tahmin yok | 124 |
| başka sınıf olarak tahmin edildi | 34 |
| konum hatası (0.1≤IoU<0.5) | 15 |

Kaynağa göre: FP sh17=80, hj=45, mask=1 · FN sh17=132, hj=37, mask=4

Not: "çıplak el" yalnızca SH17 görsellerinde ölçülebilir (orijinal `hands` etiketi). HJ/Mask'te bu FP'ler diğer başlıklara düşer.

## 4. En kötü 12 eldiven örneği

![](eldiven_en_kotu12.jpg)

## 5. Sınıf bazında önerilen conf eşiği (F1 max)

| Sınıf | conf | F1 | P | R |
|---|---|---|---|---|
| eldiven | 0.30 | 0.525 | 0.605 | 0.464 |
| kask | 0.34 | 0.901 | 0.911 | 0.891 |
| kişi | 0.36 | 0.893 | 0.882 | 0.905 |
| maske | 0.54 | 0.897 | 0.951 | 0.849 |
| yelek | 0.42 | 0.868 | 0.903 | 0.837 |
| çıplak el | 0.40 | 0.783 | 0.848 | 0.727 |
