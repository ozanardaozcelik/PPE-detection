# v5 eğitim verisini kurar: temizlenmiş kkd_v3 + Eralp'in kendi_v5 verisi.
# train = kkd_v3 train + kendi_v5 train x TEKRAR (az olan kendi verimizin etkisi olsun diye)
# val   = kkd_v3 val + kendi_v5 val
# Test setleri eğitime girmez; ayrı ayrı ölçülür (kkd_v3 test, CPPE dış test, kendi_v5 test).
# Görseller symlink, etiketler kopya. Çıktı: data/processed/kkd_v5 + data/kkd_v5.yaml
import os
import shutil
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
V3 = KOK / "data/processed/kkd_v3"
KENDI = KOK / "data/kendi_v5"
CIKTI = KOK / "data/processed/kkd_v5"
TEKRAR = 3


def bagla(gorsel, etiket, bolum, ad):
    hedef = CIKTI / "images" / bolum / ad
    os.symlink(Path(gorsel).resolve(), hedef)
    shutil.copy(etiket, CIKTI / "labels" / bolum / (Path(ad).stem + ".txt"))


def main():
    if CIKTI.exists():
        shutil.rmtree(CIKTI)
    sayim = {}
    for b in ("train", "val"):
        (CIKTI / "images" / b).mkdir(parents=True)
        (CIKTI / "labels" / b).mkdir(parents=True)
        for g in sorted((V3 / "images" / b).iterdir()):
            bagla(g, V3 / "labels" / b / (g.stem + ".txt"), b, g.name)
        liste = [KENDI / l.strip().lstrip("./") for l in open(KENDI / f"{b}.txt") if l.strip()]
        for t in range(TEKRAR if b == "train" else 1):
            for g in liste:
                bagla(g, KENDI / "labels" / (g.stem + ".txt"), b, f"kendi_r{t}_{g.name}")
        sayim[b] = len(os.listdir(CIKTI / "images" / b))
    (KOK / "data/kkd_v5.yaml").write_text(
        f"path: {CIKTI}\ntrain: images/train\nval: images/val\n\nnames:\n"
        + "".join(f"  {i}: {a}\n" for i, a in enumerate(["gloves", "helmet", "human", "mask", "vest", "no_gloves"])))
    print(sayim)


if __name__ == "__main__":
    main()
