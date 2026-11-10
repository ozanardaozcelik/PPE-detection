# Yakın plan (webcam benzeri) ince ayar dataseti
# Kaynaklar:
#   HJ   : Safety Helmet & Reflective Jacket (kask, yelek etiketli)
#   MASK : Face Mask Detection (maske etiketli, VOC xml)
#   SH17 : kkd_sh17 bölmesinden kişinin büyük göründüğü kareler (bölme korunur)
# Eksik sınıflar SH17 modeliyle otomatik etiketlenir (pseudo-label)
# Çıktı: data/processed/kkd_yakin/{images,labels}/{train,val,test} + data/kkd_yakin.yaml

import argparse
import os
import random
import shutil
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from ultralytics import YOLO

KOK = Path(__file__).resolve().parent.parent
EK = KOK / "data" / "raw" / "ek"
HJ = EK / "safety-helmet-and-reflective-jacket" / "safety-Helmet-Reflective-Jacket"
MASK = EK / "face-mask-detection"
SH17 = KOK / "data" / "processed" / "kkd_sh17"
CIKTI = KOK / "data" / "processed" / "kkd_yakin"

SINIFLAR = ["gloves", "helmet", "human", "mask", "vest"]
GLOVES, HELMET, HUMAN, MASKE, VEST = range(5)
HJ_ESLEME = {0: HELMET, 1: VEST}
HJ_EKSIK = {HUMAN, MASKE, GLOVES}
MASK_EKSIK = {HUMAN, HELMET, VEST, GLOVES}
HJ_SAYI = {"train": 3000, "val": 600, "test": 600}
ORAN = (0.70, 0.15, 0.15)
HASH_ESIK = 4
TOHUM = 42


def dhash(yol):
    g = cv2.imread(str(yol), cv2.IMREAD_REDUCED_GRAYSCALE_4)
    g = cv2.resize(g, (9, 8), interpolation=cv2.INTER_AREA)
    return np.packbits((g[:, 1:] > g[:, :-1]).flatten()).view(np.uint64)[0]


def gruplu_bol(gorseller, rnd):
    # Neredeyse aynı kareler (dHash) aynı gruba girer, gruplar bölünmeden 70/15/15 dağıtılır
    with ProcessPoolExecutor(3) as havuz:
        h = np.array(list(havuz.map(dhash, gorseller, chunksize=64)), dtype=np.uint64)
    n = len(gorseller)
    ata = list(range(n))

    def bul(x):
        while ata[x] != x:
            ata[x] = ata[ata[x]]
            x = ata[x]
        return x

    for i in range(n - 1):
        d = np.unpackbits((h[i + 1:] ^ h[i]).view(np.uint8).reshape(-1, 8), axis=1).sum(1)
        for j in np.nonzero(d <= HASH_ESIK)[0] + i + 1:
            ata[bul(i)] = bul(int(j))
    gruplar = {}
    for i in range(n):
        gruplar.setdefault(bul(i), []).append(gorseller[i])
    gruplar = list(gruplar.values())
    rnd.shuffle(gruplar)
    sonuc = {"train": [], "val": [], "test": []}
    hedef = dict(zip(sonuc, (o * n for o in ORAN)))
    for g in sorted(gruplar, key=len, reverse=True):
        b = max(sonuc, key=lambda k: hedef[k] - len(sonuc[k]))
        sonuc[b].extend(g)
    for b in sonuc:
        rnd.shuffle(sonuc[b])
    return sonuc, len(gruplar)


def yolo_oku(yol):
    if not yol.exists():
        return []
    return [s.split() for s in yol.read_text().splitlines() if len(s.split()) == 5]


def voc_oku(xml):
    k = ET.parse(xml).getroot()
    w, h = float(k.find("size/width").text), float(k.find("size/height").text)
    satir = []
    for o in k.findall("object"):
        if o.find("name").text != "with_mask":
            continue
        b = o.find("bndbox")
        x1, y1, x2, y2 = (float(b.find(t).text) for t in ("xmin", "ymin", "xmax", "ymax"))
        satir.append([str(MASKE), f"{(x1 + x2) / 2 / w:.6f}", f"{(y1 + y2) / 2 / h:.6f}",
                      f"{(x2 - x1) / w:.6f}", f"{(y2 - y1) / h:.6f}"])
    return satir


def yaz(bolum, ad, gorsel, satirlar):
    hedef = CIKTI / "images" / bolum / f"{ad}{gorsel.suffix}"
    os.symlink(gorsel.resolve(), hedef)
    (CIKTI / "labels" / bolum / f"{ad}.txt").write_text(
        "\n".join(" ".join(s) for s in satirlar) + ("\n" if satirlar else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=str(KOK / "modeller" / "kkd_yolo26s_sh17.pt"))
    ap.add_argument("--guven", type=float, default=0.5)
    ap.add_argument("--yakin_alan", type=float, default=0.10, help="SH17: en büyük kişi kutusu alanı eşiği")
    a = ap.parse_args()

    model = YOLO(a.model)
    rnd = random.Random(TOHUM)

    def tahmin(gorsel, siniflar):
        r = model.predict(str(gorsel), conf=a.guven, imgsz=640, verbose=False, classes=sorted(siniflar))[0]
        return [[str(int(c))] + [f"{v:.6f}" for v in b]
                for c, b in zip(r.boxes.cls.tolist(), r.boxes.xywhn.tolist())]

    if CIKTI.exists():
        shutil.rmtree(CIKTI)
    for b in ("train", "val", "test"):
        (CIKTI / "images" / b).mkdir(parents=True)
        (CIKTI / "labels" / b).mkdir(parents=True)

    sayim = {b: {"hj": 0, "mask": 0, "sh17": 0} for b in ("train", "val", "test")}

    hj_tum = sorted(p for k in ("train", "valid", "test") for p in (HJ / k / "images").iterdir())
    hj_bol, hj_grup = gruplu_bol(hj_tum, rnd)
    print(f"HJ: {len(hj_tum)} görsel, {hj_grup} grup", flush=True)
    for bolum, liste in hj_bol.items():
        for g in liste[:HJ_SAYI[bolum]]:
            etiket = g.parent.parent / "labels" / f"{g.stem}.txt"
            gt = [[str(HJ_ESLEME[int(s[0])])] + s[1:] for s in yolo_oku(etiket) if int(s[0]) in HJ_ESLEME]
            yaz(bolum, f"hj_{g.parent.parent.name}_{g.stem}", g, gt + tahmin(g, HJ_EKSIK))
            sayim[bolum]["hj"] += 1
        print(f"HJ {bolum} tamam", flush=True)

    parca, m_grup = gruplu_bol(sorted((MASK / "images").iterdir()), rnd)
    print(f"MASK: {m_grup} grup", flush=True)
    for bolum, liste in parca.items():
        for g in liste:
            gt = voc_oku(MASK / "annotations" / f"{g.stem}.xml")
            yaz(bolum, f"mask_{g.stem}", g, gt + tahmin(g, MASK_EKSIK))
            sayim[bolum]["mask"] += 1
    print("MASK tamam", flush=True)

    for bolum in ("train", "val", "test"):
        for etiket in sorted((SH17 / "labels" / bolum).glob("*.txt")):
            s = yolo_oku(etiket)
            alan = max((float(x[3]) * float(x[4]) for x in s if int(x[0]) == HUMAN), default=0)
            if alan >= a.yakin_alan:
                g = next((SH17 / "images" / bolum).glob(f"{etiket.stem}.*"))
                yaz(bolum, f"sh17_{etiket.stem}", g, s)
                sayim[bolum]["sh17"] += 1

    (KOK / "data" / "kkd_yakin.yaml").write_text(
        f"path: {CIKTI}\ntrain: images/train\nval: images/val\ntest: images/test\n\nnames:\n"
        + "".join(f"  {i}: {s}\n" for i, s in enumerate(SINIFLAR)))

    sinif = {b: [0] * 5 for b in sayim}
    for b in sayim:
        for e in (CIKTI / "labels" / b).glob("*.txt"):
            for s in yolo_oku(e):
                sinif[b][int(s[0])] += 1
    rapor = [f"{'bölüm':6s} {'HJ':>5s} {'MASK':>5s} {'SH17':>5s} | " + " ".join(f"{s:>7s}" for s in SINIFLAR)]
    for b in sayim:
        rapor.append(f"{b:6s} {sayim[b]['hj']:5d} {sayim[b]['mask']:5d} {sayim[b]['sh17']:5d} | "
                     + " ".join(f"{x:7d}" for x in sinif[b]))
    (CIKTI / "rapor.txt").write_text("\n".join(rapor) + "\n")
    print("\n".join(rapor))


if __name__ == "__main__":
    main()
