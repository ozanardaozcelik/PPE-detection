# v5 için kendi ekipmanımızla veri toplama planı

Amaç: Modelin bizim kameramızda, bizim ekipmanımızla, yakın/orta mesafede doğru çalışması. v3'te görülen iki hata özellikle hedefleniyor: **yakın plandaki çıplak eli eldiven sanması** ve **boş yerlere "kişi" kutusu atması**.

Hedef: **~1.650 etiketli kare** (1.450 kişili + 200 zor örnek). 3 kişi × 2 mekân.

> **İKİ AŞAMALI PLAN**
>
> **1. AŞAMA — şimdi yapılacak (~885 kare, etiketleme ~8–12 saat)**
> tam korumalı 100 · kasksız 75 · yeleksiz 60 · eldivensiz 75 · maskesiz 60 · 2 eksikli kombinasyonlar 30'ar · tek ekipmanlı 25'er · hiç ekipman yok 75 ·
> boş arka plan 100 (etiket gerekmez) · şapka / FFP2 maske / turuncu tişört / yakın çıplak el 15'er. 1 kişi %65 (~470), 2 kişi %35 (~255).
> Görsel: `KKD_v5_veri_toplama_1asama.png`.
>
> **2. AŞAMA — v5 eğitilip denendikten sonra, gerekirse**
> v5 hangi durumda hâlâ hata yapıyorsa yalnızca o kombinasyon / açı / mesafeden ek veri. Üst sınır: aşağıdaki tablolardaki **tam plan** (iki aşama toplamı ~1.650 kare).
>
> Dağılımlar (mesafe, açı, el, ışık, kişi sayısı) ve etiket kuralları iki aşamada da aynı. **Aşağıdaki tablolardaki sayılar tam plandır (1. + 2. aşama).**

## 1. Ekipman ve kurallar

| Sınıf | Bizdeki ekipman | Etiket kuralı |
|---|---|---|
| Kask (`helmet`) | Beyaz baret (+ varsa sarı) | Sadece baret. Şapka/bere **kask değil** |
| Yelek (`vest`) | Turuncu + neon sarı reflektif yelek | Yeleğin görünen kısmı. Turuncu tişört/mont **yelek değil** |
| Eldiven (`gloves`) | Kırmızı manşetli iş eldiveni | **Her el ayrı kutu** |
| Çıplak el (`no_gloves`) | — | Eldivensiz **her el** ayrı kutu |
| Maske (`mask`) | Beyaz/mavi **cerrahi** maske | Sadece cerrahi. FFP2/N95, kumaş, siyah maske **maske değil**, etiketlenmez |
| Kişi (`human`) | — | Görünen tüm kişi (kadrajdan taşan/yarım kişi dahil) |

Görünen **her** nesne etiketlenir; etiketsiz kalan bir eldiven/el model için "arka plan" demektir ve hatanın ana kaynağıdır.

## 2. Kombinasyonlar ve kare sayıları — tam plan (1. + 2. aşama, toplam 1.450)

✓ = takılı, ✗ = takılı değil

| # | Kask | Yelek | Eldiven | Maske | Kare | Not |
|---|---|---|---|---|---|---|
| 1 | ✓ | ✓ | ✓ | ✓ | **200** | Tam korumalı |
| 2 | ✗ | ✓ | ✓ | ✓ | **150** | Kasksız |
| 3 | ✓ | ✗ | ✓ | ✓ | **120** | Yeleksiz |
| 4 | ✓ | ✓ | ✗ | ✓ | **150** | Eldivensiz (çıplak el, yakın plan bol) |
| 5 | ✓ | ✓ | ✓ | ✗ | **120** | Maskesiz |
| 6 | ✗ | ✗ | ✓ | ✓ | 60 | |
| 7 | ✗ | ✓ | ✗ | ✓ | 60 | |
| 8 | ✗ | ✓ | ✓ | ✗ | 60 | |
| 9 | ✓ | ✗ | ✗ | ✓ | 60 | |
| 10 | ✓ | ✗ | ✓ | ✗ | 60 | |
| 11 | ✓ | ✓ | ✗ | ✗ | 60 | |
| 12 | ✗ | ✗ | ✗ | ✓ | 50 | Sadece maske |
| 13 | ✗ | ✗ | ✓ | ✗ | 50 | Sadece eldiven |
| 14 | ✗ | ✓ | ✗ | ✗ | 50 | Sadece yelek |
| 15 | ✓ | ✗ | ✗ | ✗ | 50 | Sadece kask |
| 16 | ✗ | ✗ | ✗ | ✗ | **150** | Hiç ekipman yok |

**Tek eldiven:** #1, #2, #3, #5'teki eldivenli karelerin ~%15'inde bir el eldivenli, diğeri çıplak olsun (ihlal sayılır, ikisi de etiketlenir).

## 3. Her kombinasyonun içindeki dağılım

**Mesafe**

| Mesafe | Kadraj | Oran |
|---|---|---|
| Yakın (0,5–1 m) | Baş–omuz, eller kameraya yakın | %30 |
| Orta (1,5–2,5 m) | Bel üstü / diz üstü | %45 |
| Uzak (3–4 m) | Boydan | %25 |

**Açı**

| Açı | Oran |
|---|---|
| Önden (0°) | %45 |
| Çapraz 45° (sağ + sol) | %30 |
| Yandan 90° | %10 |
| Yukarıdan (kamera ~2 m yükseklikte, 20–30° aşağı bakıyor; kapı kamerası gibi) | %15 |

**El pozisyonu** (eldiven/çıplak el için kritik): eller iki yanda %30, önde/göğüs hizasında %30, **kameraya doğru uzatılmış / avuç-avuç içi gösterir %25**, bir şey tutarken (telefon, alet, kutu) %15.

**Diğer çeşitlilik**
- **Kişi:** 3 ekip üyesi; mümkünse 1–2 gönüllü daha (farklı ten rengi, saç, gözlük).
- **Kıyafet:** Her kişi en az 2 farklı üst (biri turuncu/sarı tonlu — yelekle karışmasın diye zor örnek).
- **Işık:** Gün ışığı %40, floresan/iç mekân %40, loş veya arkadan ışık (pencere önü) %20.
- **Mekân:** En az 2 farklı yer (ör. lab + koridor/kapı girişi).
- **Kişi sayısı (en fazla 2):** Her kombinasyonun %65'i **1 kişi** (~940 kare), %35'i **2 kişi** (~510 kare). 2 kişili karelerde iki kişi **farklı kombinasyonda** olsun (ör. biri tam korumalı, biri kasksız); yan yana, önde-arkada, kısmen örtüşerek. 0 kişi = 100 boş arka plan karesi (bkz. zor örnekler).

## 4. Zor örnekler (negatifler) — tam plan 200 kare (1. aşamada 160)

| Tür | Kare | Neden |
|---|---|---|
| Boş arka plan (kimse yok; sandalye, askıdaki mont, kapı, poster) | **100** | Rastgele "kişi" kutularını keser |
| Şapka / bere / kapüşon (kask yok) | 25 | "Şapka = kask" hatası |
| FFP2 / kumaş / siyah maske (maske etiketi YOK) | 25 | Maske artık sadece cerrahi |
| Turuncu/sarı tişört, mont (yelek yok) | 25 | "Turuncu = yelek" hatası |
| Ten rengi / açık renk nesne tutan çıplak el, yüzü elle kapatma | 25 | Yakın eli eldiven sanma |

Boş karelerde etiket dosyası **boş** olur (bu bilinçli; silmeyin).

## 5. Nasıl çekilecek (pratik yöntem)

1. Arayüzün kullanacağı kamerayla çekin (aynı webcam, 1280×720).
2. Her **kişi × mekân × kombinasyon** için **20–30 sn video**: kişi kameraya doğru yürür, durur, 45° döner, yana döner, ellerini gösterir, bir şey alır.
3. Videodan **saniyede 1 kare** alın (art arda neredeyse aynı kareler işe yaramaz). 3 kişi × 2 mekân = 6 video/kombinasyon × ~25 kare ≈ 150 kare → tablodaki sayılara göre video sayısını ayarlayın.
4. Ön etiket: v4 modeliyle otomatik etiketleyin (`yolo predict ... save_txt=True`) ya da arayüzde **K** tuşuyla kare toplayın; sonra **X-AnyLabeling / CVAT / Roboflow**'da **her kareyi gözle düzeltin**. Otomatik etiketi düzeltmeden kullanmayın.
5. Dosya adı: `kisi_mekan_kombinasyon_sira.jpg` (ör. `ozan_lab_k02_0013.jpg`, k02 = kasksız). Bölme ve kontrol bu isimlerden yapılacak.

## 6. Train / val / test bölmesi

**Rastgele kare bölmeyin** — aynı videodan kareler hem train'de hem test'te olursa sonuç şişer.

| Bölüm | Oran | Ne |
|---|---|---|
| Train | %70 | 2 kişi, 2 mekân |
| Val | %15 | Train kişilerinin ayrı videoları |
| Test | %15 | **Train'de hiç olmayan 1 kişi** (veya 1 mekân) |

## 7. Kontrol listesi

- [ ] Her karede görünen tüm eller etiketli (eldiven ya da çıplak el)
- [ ] Sadece cerrahi maske `mask`
- [ ] Şapka/bere ve turuncu kıyafet etiketsiz
- [ ] Boş arka plan kareleri boş etiket dosyasıyla duruyor
- [ ] Kombinasyon sayıları tabloyla uyumlu (±%20)
- [ ] Test kişisi train'de yok

v5: bu veri, temizlenmiş kkd_v3 verisine eklenip v4'ten ince ayarla eğitilecek; bizim verimiz eğitimde 2–3 kat tekrar (oversample) edilecek ki az olmasına rağmen etkisi olsun. Ayrıca bizim test setimiz ayrı rapor edilecek (gerçek kullanım ölçüsü).
