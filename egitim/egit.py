# YOLO eğitimi (ultralytics)
# Örnek:
#   python egitim/egit.py                                   # SH17 üzerinde yolo26s
#   python egitim/egit.py --veri data/kendi.yaml --model modeller/kkd_yolo26s_sh17.pt --epoch 50 --ad finetune
# Fine-tune için --model'e önceden eğitilmiş .pt verilir.

import argparse
import shutil
from pathlib import Path

from ultralytics import YOLO

KOK = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--veri", default=str(KOK / "data" / "kkd_sh17.yaml"))
    ap.add_argument("--model", default="yolo26s.pt")
    ap.add_argument("--epoch", type=int, default=100)
    ap.add_argument("--boyut", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--ad", default="yolo26s_sh17")
    a = ap.parse_args()

    model = YOLO(a.model)
    model.train(
        data=a.veri,
        epochs=a.epoch,
        imgsz=a.boyut,
        batch=a.batch,
        patience=25,
        workers=6,
        project=str(KOK / "runs"),
        name=a.ad,
        exist_ok=True,
        plots=True,
    )
    en_iyi = KOK / "runs" / a.ad / "weights" / "best.pt"
    if en_iyi.exists():
        hedef = KOK / "modeller" / f"kkd_{a.ad}.pt"
        shutil.copy(en_iyi, hedef)
        print(f"En iyi model: {hedef}")


if __name__ == "__main__":
    main()
