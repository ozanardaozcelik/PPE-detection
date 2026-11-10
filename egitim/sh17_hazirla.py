# SH17 (17 sınıf) -> bizim 5 sınıflık KKD dataseti (YOLO formatı), sızıntısız train/val/test
# Sınıf sırası referans modelle aynı: gloves, helmet, human, mask, vest
# Bölme: aynı çekim oturumu (yakın Pexels ID) + görsel olarak çok benzer kareler aynı gruba
#        girer, gruplar bölünmeden %70/%15/%15 dağıtılır
# Girdi : data/raw/sh17/{pexels, labels}
# Çıktı : data/processed/kkd_sh17/{images,labels}/{train,val,test} + data/kkd_sh17.yaml + bolme_raporu.txt

import os
import random
import re
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

KOK = Path(__file__).resolve().parent.parent
HAM = KOK / "data" / "raw" / "sh17"
CIKTI = KOK / "data" / "processed" / "kkd_sh17"

SINIFLAR = ["gloves", "helmet", "human", "mask", "vest"]
ESLEME = {9: 0, 10: 1, 0: 2, 5: 3, 16: 4}
AD_DUZELT = {"carrying-on-head-indian-farm-worker-158011": "carrying-head-indian-farm-worker-158011"}
ORAN = {"train": 0.70, "val": 0.15, "test": 0.15}
ID_ESIK = 50
HASH_ESIK = 6
TOHUM = 42


def dhash(yol):
    g = cv2.imread(str(yol), cv2.IMREAD_REDUCED_GRAYSCALE_8)
    g = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
    return np.packbits((g[:, 1:] > g[:, :-1]).flatten()).view(np.uint64)[0]


class Birlesim:
    def __init__(self, n):
        self.p = list(range(n))

    def bul(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def birlestir(self, a, b):
        self.p[self.bul(a)] = self.bul(b)


def main():
    gorseller = sorted(p for p in (HAM / "pexels").iterdir() if p.stat().st_size > 0)
    n = len(gorseller)
    bl = Birlesim(n)

    idler = []
    for i, p in enumerate(gorseller):
        m = re.search(r"(\d+)$", p.stem)
        if m:
            idler.append((int(m.group(1)), i))
    idler.sort()
    for (a, i), (b, j) in zip(idler, idler[1:]):
        if b - a <= ID_ESIK:
            bl.birlestir(i, j)

    with ProcessPoolExecutor(3) as havuz:
        h = np.array(list(havuz.map(dhash, gorseller, chunksize=64)), dtype=np.uint64)
    benzer = 0
    for i in range(n):
        x = h[i + 1:] ^ h[i]
        mesafe = np.unpackbits(x.view(np.uint8).reshape(-1, 8), axis=1).sum(1)
        for j in np.nonzero(mesafe <= HASH_ESIK)[0] + i + 1:
            if bl.bul(i) != bl.bul(int(j)):
                benzer += 1
            bl.birlestir(i, int(j))

    gruplar = {}
    for i in range(n):
        gruplar.setdefault(bl.bul(i), []).append(i)
    gruplar = list(gruplar.values())
    random.Random(TOHUM).shuffle(gruplar)
    gruplar.sort(key=len, reverse=True)

    def sinif_say(i):
        p = gorseller[i]
        v = np.zeros(len(SINIFLAR) + 1)
        v[-1] = 1
        for e in open(HAM / "labels" / f"{AD_DUZELT.get(p.stem, p.stem)}.txt"):
            s = e.split()
            if len(s) == 5 and int(s[0]) in ESLEME:
                v[ESLEME[int(s[0])]] += 1
        return v

    vek = [sinif_say(i) for i in range(n)]
    gvek = [sum(vek[i] for i in g) for g in gruplar]
    toplam = np.maximum(sum(gvek), 1)
    oran = np.array(list(ORAN.values()))
    durum = np.zeros((len(ORAN), len(toplam)))
    atanan = {b: [] for b in ORAN}
    for g, v in sorted(zip(gruplar, gvek), key=lambda x: -x[1][:-1].sum()):
        en_iyi, skor = 0, None
        for k in range(len(ORAN)):
            d = durum.copy()
            d[k] += v
            s = (((d / toplam) - oran[:, None]) ** 2).sum()
            if skor is None or s < skor:
                en_iyi, skor = k, s
        durum[en_iyi] += v
        atanan[list(ORAN)[en_iyi]].extend(g)

    if CIKTI.exists():
        shutil.rmtree(CIKTI)
    sayim = {b: [0] * len(SINIFLAR) for b in ORAN}
    for bolum, idx in atanan.items():
        (CIKTI / "images" / bolum).mkdir(parents=True)
        (CIKTI / "labels" / bolum).mkdir(parents=True)
        for i in idx:
            p = gorseller[i]
            kok = AD_DUZELT.get(p.stem, p.stem)
            yeni = []
            for e in open(HAM / "labels" / f"{kok}.txt"):
                s = e.split()
                if len(s) == 5 and int(s[0]) in ESLEME:
                    c = ESLEME[int(s[0])]
                    yeni.append(" ".join([str(c)] + s[1:]))
                    sayim[bolum][c] += 1
            os.symlink(p.resolve(), CIKTI / "images" / bolum / p.name)
            (CIKTI / "labels" / bolum / f"{p.stem}.txt").write_text("\n".join(yeni) + ("\n" if yeni else ""))

    (KOK / "data" / "kkd_sh17.yaml").write_text(
        f"path: {CIKTI}\ntrain: images/train\nval: images/val\ntest: images/test\n\nnames:\n"
        + "".join(f"  {i}: {a}\n" for i, a in enumerate(SINIFLAR))
    )
    rapor = [
        f"Toplam görsel: {n}",
        f"Grup sayısı: {len(gruplar)} (en büyük {len(gruplar[0])} görsel)",
        f"Görsel benzerlikle birleştirilen ek grup: {benzer}",
        "",
        f"{'bölüm':6s} {'görsel':>7s} " + " ".join(f"{s:>7s}" for s in SINIFLAR),
    ]
    for b in ORAN:
        rapor.append(f"{b:6s} {len(atanan[b]):7d} " + " ".join(f"{x:7d}" for x in sayim[b]))
    (CIKTI / "bolme_raporu.txt").write_text("\n".join(rapor) + "\n")
    print("\n".join(rapor))


if __name__ == "__main__":
    main()
