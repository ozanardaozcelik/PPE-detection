# v5: v4'ten ince ayar; temizlenmiş kkd_v3 + kendi ekipmanımızla toplanan veri (data/kkd_v5.yaml).
# Çalıştırma: fanguard run -- .venv/bin/python -I egitim/egit_v5.py
from pathlib import Path

from ultralytics import YOLO

KOK = Path(__file__).resolve().parent.parent
m = YOLO(str(KOK / "modeller/kkd_yolo26s_yakin_eldiven_v4.pt"))
m.train(data=str(KOK / "data/kkd_v5.yaml"), epochs=12, patience=5, imgsz=640, batch=16, workers=4,
        optimizer="SGD", lr0=0.003, lrf=0.1, momentum=0.937, weight_decay=0.0005, warmup_epochs=1.0,
        close_mosaic=2, amp=True, project=str(KOK / "runs"), name="yolo26s_yakin_eldiven_v5", exist_ok=True,
        plots=True)
