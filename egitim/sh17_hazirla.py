# SH17 (17 sınıf) -> bizim 5 sınıflık KKD dataseti (YOLO formatı)
# Sınıf sırası referans modelle aynı: gloves, helmet, human, mask, vest
# Girdi : data/raw/sh17/{pexels, labels, train_files.txt, val_files.txt}
# Çıktı : data/processed/kkd_sh17/{images,labels}/{train,val} + data/kkd_sh17.yaml

import os
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
HAM = KOK / "data" / "raw" / "sh17"
CIKTI = KOK / "data" / "processed" / "kkd_sh17"

SINIFLAR = ["gloves", "helmet", "human", "mask", "vest"]
# SH17 sınıf no -> bizim sınıf no (sh17.yaml sırasına göre)
ESLEME = {9: 0, 10: 1, 0: 2, 5: 3, 16: 4}
AD_DUZELT = {"carrying-head-indian-farm-worker-158011": "carrying-on-head-indian-farm-worker-158011"}


def gorsel_bul(kok):
    ad = AD_DUZELT.get(kok, kok)
    for uz in (".jpeg", ".jpg", ".png"):
        p = HAM / "pexels" / f"{ad}{uz}"
        if p.exists() and p.stat().st_size > 0:
            return p
    return None


def main():
    sayim = {b: [0] * len(SINIFLAR) for b in ("train", "val")}
    eksik = 0
    for bolum, dosya in (("train", "train_files.txt"), ("val", "val_files.txt")):
        (CIKTI / "images" / bolum).mkdir(parents=True, exist_ok=True)
        (CIKTI / "labels" / bolum).mkdir(parents=True, exist_ok=True)
        for satir in open(HAM / dosya):
            kok = Path(satir.strip()).stem
            if not kok:
                continue
            gorsel = gorsel_bul(kok)
            if gorsel is None:
                eksik += 1
                continue
            yeni = []
            for e in open(HAM / "labels" / f"{kok}.txt"):
                p = e.split()
                if len(p) == 5 and int(p[0]) in ESLEME:
                    c = ESLEME[int(p[0])]
                    yeni.append(" ".join([str(c)] + p[1:]))
                    sayim[bolum][c] += 1
            hedef = CIKTI / "images" / bolum / f"{kok}{gorsel.suffix}"
            if not hedef.exists():
                os.symlink(gorsel.resolve(), hedef)
            (CIKTI / "labels" / bolum / f"{kok}.txt").write_text("\n".join(yeni) + ("\n" if yeni else ""))

    yaml = KOK / "data" / "kkd_sh17.yaml"
    yaml.write_text(
        f"path: {CIKTI}\ntrain: images/train\nval: images/val\n\nnames:\n"
        + "".join(f"  {i}: {a}\n" for i, a in enumerate(SINIFLAR))
    )
    print(f"Eksik görsel: {eksik}")
    for b, s in sayim.items():
        print(b, dict(zip(SINIFLAR, s)))
    print(f"Yazıldı: {yaml}")


if __name__ == "__main__":
    main()
