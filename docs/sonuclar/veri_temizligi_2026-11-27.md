# Veri temizliği — 2026-11-27 (v4 eğitimi için)

Hedef: `kkd_v3` ve `kkd_dis_test_v3` etiketleri. Görseller silinmedi, yalnızca etiket satırları silindi ya da sınıfı değişti.

- Yedek (temizlik öncesi): `data/processed/etiket_yedek_2026-11-27.tar.gz`
- Kararlar: `veri_temizligi_2026-11-27/kararlar.json` (974 dosya; dosya başına silinen satırlar ve sınıfı değişen satırlar)
- Uygulama: `python egitim/veri_temizle_v4.py`. Yedekten açılan etiketlere uygulandığında bugünkü etiketleri birebir üretiyor (doğrulandı).
- Yardımcılar: `egitim/etiket_inceleme_mozaik.py`, `egitim/maske_renk_grupla.py`

**Önemli:** val ve test etiketleri de değişti. v4 sonuçları v1–v3 tablolarıyla birebir karşılaştırılamaz. Karşılaştırma için eski modeller de yeni test etiketleriyle yeniden ölçülmeli.

## Toplam değişiklik

| İşlem | Kutu |
|---|---|
| Eldiven silindi | 146 |
| Eldiven → çıplak el (`0` → `5`) | 105 |
| Kask silindi | 22 |
| Kişi silindi | 9 |
| Maske silindi | 1359 |
| Yelek silindi | 13 |
| Çıplak el silindi | 3 |

## 1. Otomatik etiket (pseudo-label) temizliği

`yakin_plan_hazirla.py`, kaynakta bulunmayan sınıfları SH17 modeliyle (conf 0.5) otomatik etiketlemişti. Bu otomatik etiketlerin 576'sı numaralı mozaiklerde tek tek incelendi:

| Grup | İncelenen | Silinen | Çıplak ele çevrilen | Hata oranı |
|---|---|---|---|---|
| HJ eldiven | 431 | 113 | 105 | %51 |
| HJ maske | 61 | 23 | – | %38 |
| Face Mask eldiven | 46 | 33 | – | %72 |
| Face Mask kask | 21 | 21 | – | %100 (hepsi şapka/bere) |
| Face Mask yelek | 17 | 13 | – | %76 (düz mont/kazak) |

- Silinenler: el olmayan kutular (kol, alet, kask, bulanık leke) ve eldiven olduğu seçilemeyen kutular.
- Çıplak ele çevrilenler: eldivensiz olduğu açıkça görülen eller (`0` → `5`).
- Gözden kaçmış olabilecekler: HJ eldivende "tutuldu" denen ~213 kutunun bir kısmı düşük çözünürlükte. Belirsiz olanlar tutuldu.

Ayrıca:
- **Kopya kutu:** Aynı sınıftan ve IoU>0.85 olan 14 kutu silindi.
- **CPPE maske:** CPPE'de maske sınıfı yok. Bu kaynaktaki 15 maske etiketinin (train 9 + dış test 6) hepsi eski modelin koruyucu gözlüğü maske sanmasından gelmiş, hepsi silindi.

## 2. Maske sınıfı yalnızca cerrahi maskeye daraltıldı

Karar (kullanıcı): `mask` = pileli, tek kullanımlık cerrahi/ameliyat maskesi (mavi, beyaz, açık renk; açık yeşil, pembe, lila da dahil). FFP2/N95/KN95 (kalıplı, ventilli dahil), kumaş, siyah, desenli, moda ve gaz maskeleri artık maske **değil**. Bu maskelerin etiketleri silindi, görseller veride kalıyor. Böylece model bu maskeleri "maske değil" olarak öğrenecek.

### Face Mask (Kaggle, `with_mask`, 3232 kutu)

Kutunun alt-orta bölgesinin medyan HSV değerine göre ön gruplama yapıldı, sonra gruplar gözle incelendi:

| Renk grubu | Kutu | Yöntem | Silinen |
|---|---|---|---|
| Koyu (V<70) | 321 | Toplu silindi (örnek mozaikte ~%95 siyah kumaş/moda maske) | 321 |
| Renkli | 268 | ≥35px gözle incelendi (86); <35px toplu silindi | 43 + 182 |
| Gri | 135 | ≥20px gözle incelendi (79); <20px toplu silindi | 51 + 56 |
| Mavi | 883 | ≥35px gözle incelendi (190); küçükler tutuldu | 26 |
| Beyaz | 1625 | ≥20px gözle incelendi (979); <20px tutuldu | 372 |

Kalan Face Mask maskesi: 2181.

### SH17 (`face-mask-medical`, 473 kutu) ve HJ (38 kutu)

SH17'nin "medical" etiketinin de N95/KN95 ve siyah kumaş maske içerdiği görüldü. Hepsi gözle incelendi: SH17'de 259 kutu, HJ'de 10 kutu silindi. Kalan: 242.

## 3. Son durum (sınıf başına kutu)

| Bölüm | eldiven | kask | kişi | maske | yelek | çıplak el |
|---|---|---|---|---|---|---|
| train | 3149 | 7538 | 15681 | 1790 | 6263 | 10729 |
| val | 246 | 1140 | 2713 | 370 | 947 | 1735 |
| test | 288 | 1086 | 2729 | 263 | 970 | 1784 |

Kalan maskelerden rastgele 48'i kontrol edildi, hepsi cerrahi maske: `veri_temizligi_2026-11-27/kalan_maske_ornekleri.jpg`

## Belirsiz kalanlar

- **Küçük beyaz maskeler (<20px, 646 kutu):** İncelenmeden tutuldu. 96'lık örnekte ~%10'u KN95/kumaş görünüyordu, yani ~60 hatalı maske etiketi kalmış olabilir.
- **Küçük mavi maskeler (<35px, 693 kutu):** İncelenmeden tutuldu. Büyüklerde hata oranı %14'tü, küçüklerde muhtemelen daha düşük.
- **Toplu silinen küçük renkli ve gri kutular (238):** İçlerinde cerrahi maske de vardı. Bunlar artık etiketsiz pozitif örnek olarak duruyor, maske recall'unu az da olsa düşürebilir.
- **Siyah pileli cerrahi maskeler:** Tanım gereği (açık renk) silindi.
- **Otomatik etiketin hiç uygulanmadığı kaynaklar:** HJ ve Face Mask görsellerindeki eldivensiz eller hâlâ etiketsiz (`no_gloves` yok).
- Gözle inceleme 110px'lik küçük kesitlerle yapıldı, tek kişinin kararı. Sınırda kalan örneklerde hata olabilir.

## Genel temizlik (2. tur) — model destekli denetim

Yöntem: v3 modeliyle (`conf≥0.25`) tüm görsellerde (kkd_v3 + kkd_dis_test_v3) tahmin alındı. İki liste çıkarıldı:
- **Olası eksik etiket:** `conf≥0.6` tahmin, aynı sınıftan hiçbir etiketle IoU≥0.3 eşleşmiyor.
- **Olası yanlış etiket:** etiket, aynı sınıftan hiçbir tahminle IoU≥0.3 eşleşmiyor.

Öncelikli kümeler mozaiklerle gözle incelendi; yalnızca gözle doğrulanan değişiklikler uygulandı. Kararlar: `veri_temizligi_2026-11-27/kararlar_tur2.json` (`python egitim/veri_temizle_v4.py` iki turu birlikte uygular; yedekten birebir aynı etiketleri ürettiği doğrulandı). 2. tur öncesi yedek: `data/processed/etiket_yedek_2026-11-27_b.tar.gz`.

Ön kontroller: okunamayan, boş/siyah ya da aşırı küçük görsel yok (12.639 görsel).

### Uygulanan değişiklikler

| Küme | İncelenen | Karar | Kutu |
|---|---|---|---|
| HJ: etiketsiz çıplak el (model `no_gloves` ≥0.6) | 34 | hepsi çıplak el → eklendi | 34 |
| HJ: etiketsiz eldiven (model `gloves` ≥0.6) | 119 | 30 gerçek eldiven → `gloves` eklendi; 50 aslında çıplak el → `no_gloves` eklendi; 39 belirsiz → eklenmedi | 30 + 50 |
| Face Mask: etiketsiz çıplak el | 86 | 83 çıplak el → eklendi; 3 belirsiz | 83 |
| Face Mask: etiketsiz "eldiven" tahmini | 15 | hepsi çıplak el ya da maske → eklenmedi | 0 |
| SH17: `no_gloves` etiketli ama model eldiven diyor | 64 | 22 kutu açıkça eldivenli el → `gloves` yapıldı | 22 |
| HJ: `vest` etiketli ama kask (model kask diyor) | 20 | 17 kaynak etiket hatası → `helmet` yapıldı; 1 bulanık → silindi | 17 + 1 |

Toplam: 197 kutu eklendi, 39 kutunun sınıfı değişti, 1 kutu silindi.

### İncelenip dokunulmayanlar

- **SH17 `gloves` etiketli ama model çıplak el diyor (70):** Neredeyse hepsi gerçekten eldiven (ince lateks/nitril, şeffaf naylon eldiven). Etiket doğru, model yanılıyor.
- **HJ'de converted çıplak eller (99/105 "eşleşmiyor"):** 1. turda gözle çıplak el diye düzeltilen kutular; v3 bunları eski yanlış etiketlerle öğrendiği için eldiven diyor. Dokunulmadı.
- **Eksik "kişi" (HJ 313, Face Mask 153, SH17 150):** Örneklerde ~%75–85'i gerçek kişi, ama yalnız yelek, nesne, kısmi kişi de var. Kişi sınıfı zaten güçlü (mAP50 0.94); toplu ekleme yapılmadı.
- **HJ eksik kask (147) / yelek (145):** Örneklerin yaklaşık yarısı şapka, bere, kovboy şapkası ya da kırmızı/turuncu tişört ve mont. Bunlar model hatası; eklenmedi.
- **Face Mask eksik maske (894), SH17 eksik maske (151):** Çoğu 1. turda bilerek silinen cerrahi olmayan maskeler (v3 eski tanımla eğitildiği için hâlâ maske diyor). Eklenmedi.
- **CPPE "eşleşmeyen" etiketler (eldiven %21, kask %19, yelek %18, çıplak el %43):** CPPE etiketleri elle yapılmış; eşleşmeyenler büyük ölçüde modelin kaçırdığı küçük/uzak nesneler. Toplu silme yapılmadı.

### 2. tur sonrası durum (sınıf başına kutu)

| Bölüm | eldiven | kask | kişi | maske | yelek | çıplak el |
|---|---|---|---|---|---|---|
| train | 3176 | 7550 | 15681 | 1790 | 6250 | 10831 |
| val | 258 | 1142 | 2713 | 370 | 945 | 1756 |
| test | 301 | 1089 | 2729 | 263 | 967 | 1806 |

### Belirsiz kalanlar (2. tur)

- **SH17 `hands` → `no_gloves` eşlemesi sistematik hata içeriyor:** SH17'de eldiven ayrıca etiketlenmemişse eldivenli el de "çıplak el" oldu. Sadece modelle çelişen 64 örnek incelendi (22'si düzeltildi); modelin de yanıldığı durumlar bulunamaz. Toplam SH17 çıplak el 13 bin kutu; tam temizlik için ayrı bir çalışma gerekir.
- HJ ve Face Mask'te model güveni 0.6'nın altında kalan eller hâlâ etiketsiz.
- Kararlar küçük kesitlerden tek kişi tarafından verildi.
