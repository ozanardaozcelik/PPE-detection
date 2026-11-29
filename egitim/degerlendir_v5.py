# v4 ve v5'i üç test setinde ölçer (kkd_v3 test, CPPE dış test, kendi_v5 test), eldiven hata analizini yapar.
# Kullanım: python egitim/degerlendir_v5.py  ->  runs/yolo26s_yakin_eldiven_v5/karsilastirma.json
import glob
import json
import os
from pathlib import Path

import numpy as np
from ultralytics import YOLO

KOK = Path(__file__).resolve().parent.parent
MODELLER = {"v4": KOK / "modeller/kkd_yolo26s_yakin_eldiven_v4.pt",
            "v5": KOK / "runs/yolo26s_yakin_eldiven_v5/weights/best.pt"}
VERILER = {"test": KOK / "data/kkd_v3.yaml", "dis_test": KOK / "data/kkd_dis_test_v3.yaml",
           "kendi_test": KOK / "data/kendi_v5.yaml"}
# eldiven analizi için (görsel listesi, etiket klasörü)
ELDIVEN_SETLERI = {
    "test": (lambda: sorted(glob.glob(str(KOK / "data/processed/kkd_v3/images/test/*"))),
             KOK / "data/processed/kkd_v3/labels/test"),
    "kendi_test": (lambda: [str(KOK / "data/kendi_v5" / l.strip().lstrip("./"))
                            for l in open(KOK / "data/kendi_v5/test.txt") if l.strip()],
                   KOK / "data/kendi_v5/labels"),
}


def iou(a, b):
    ax1, ay1, ax2, ay2 = a[0] - a[2] / 2, a[1] - a[3] / 2, a[0] + a[2] / 2, a[1] + a[3] / 2
    bx1, by1, bx2, by2 = b[0] - b[2] / 2, b[1] - b[3] / 2, b[0] + b[2] / 2, b[1] + b[3] / 2
    i = max(0, min(ax2, bx2) - max(ax1, bx1)) * max(0, min(ay2, by2) - max(ay1, by1))
    u = a[2] * a[3] + b[2] * b[3] - i
    return i / u if u > 0 else 0


def icinde(a, b):  # a kutusunun merkezi b kutusunun içinde mi
    return abs(a[0] - b[0]) <= b[2] / 2 and abs(a[1] - b[1]) <= b[3] / 2


def metrikler(model, yaml):
    m = model.val(data=str(yaml), split="test", imgsz=640, batch=16, verbose=False, plots=False,
                  project=str(KOK / "runs/tmp_deger"), name="v", exist_ok=True)
    b = m.box
    sonuc = {}
    f1 = np.array(b.f1_curve) if hasattr(b, "f1_curve") else None
    for j, c in enumerate(b.ap_class_index):
        ad = m.names[int(c)]
        d = {"mAP50": float(b.ap50[j]), "mAP50-95": float(b.ap[j]), "P": float(b.p[j]), "R": float(b.r[j])}
        if f1 is not None and len(f1) > j:
            k = int(f1[j].argmax())
            x = np.linspace(0, 1, f1.shape[1])
            d.update({"f1_max": float(f1[j][k]), "f1_esik": float(x[k]),
                      "P_f1": float(np.array(b.p_curve)[j][k]), "R_f1": float(np.array(b.r_curve)[j][k])})
        sonuc[ad] = d
    ilk5 = [sonuc[a]["mAP50"] for a in ["gloves", "helmet", "human", "mask", "vest"] if a in sonuc]
    sonuc["ilk5_ortalama_mAP50"] = float(np.mean(ilk5))
    sonuc["ortalama_mAP50"] = float(b.map50)
    sonuc["ortalama_mAP50-95"] = float(b.map)
    return sonuc


def eldiven_analizi(model, gorseller, etiket_klasor, conf=0.25):
    tp = fp = fn = 0
    fp_t = {"ciplak_el": 0, "baska_sinif": 0, "kisi_ici_etiketsiz": 0, "arka_plan": 0}
    fn_t = {"tahmin_yok": 0, "baska_sinif": 0, "konum": 0}
    for i in range(0, len(gorseller), 32):
        for r, g in zip(model.predict(gorseller[i:i + 32], conf=conf, imgsz=640, verbose=False), gorseller[i:i + 32]):
            et = etiket_klasor / (Path(g).stem + ".txt")
            lab = [list(map(float, s.split())) for s in open(et) if s.strip()] if et.exists() else []
            pr = [[int(c)] + b for c, b in zip(r.boxes.cls.tolist(), r.boxes.xywhn.tolist())]
            gl = [l[1:] for l in lab if int(l[0]) == 0]
            gp = [p[1:] for p in pr if p[0] == 0]
            esl = set()
            for p in gp:
                en, ej = 0, -1
                for j, l in enumerate(gl):
                    v = iou(p, l)
                    if v > en and j not in esl:
                        en, ej = v, j
                if en >= 0.5:
                    tp += 1; esl.add(ej); continue
                fp += 1
                if any(int(l[0]) == 5 and iou(p, l[1:]) >= 0.3 for l in lab):
                    fp_t["ciplak_el"] += 1
                elif any(int(l[0]) != 0 and iou(p, l[1:]) >= 0.5 for l in lab):
                    fp_t["baska_sinif"] += 1
                elif any(int(l[0]) == 2 and icinde(p, l[1:]) for l in lab):
                    fp_t["kisi_ici_etiketsiz"] += 1
                else:
                    fp_t["arka_plan"] += 1
            for j, l in enumerate(gl):
                if j in esl:
                    continue
                fn += 1
                if any(p[0] != 0 and iou(l, p[1:]) >= 0.5 for p in pr):
                    fn_t["baska_sinif"] += 1
                elif any(0.1 <= iou(l, p) < 0.5 for p in gp):
                    fn_t["konum"] += 1
                else:
                    fn_t["tahmin_yok"] += 1
    return {"TP": tp, "FP": fp, "FN": fn, "FP_tur": fp_t, "FN_tur": fn_t}


def main():
    sonuc = {}
    for ad, yol in MODELLER.items():
        model = YOLO(str(yol))
        sonuc[ad] = {v: metrikler(model, y) for v, y in VERILER.items()}
        sonuc[ad]["eldiven_hata"] = {k: eldiven_analizi(model, f(), e) for k, (f, e) in ELDIVEN_SETLERI.items()}
        print(ad, sonuc[ad]["eldiven_hata"], flush=True)
    eski, yeni = sonuc["v4"], sonuc["v5"]
    sonuc["kabul"] = {f"test_{a}": yeni["test"][a]["mAP50"] - eski["test"][a]["mAP50"] >= -0.01
                      for a in ["helmet", "human", "vest"]}
    sonuc["kabul"]["kendi_test_ortalama"] = yeni["kendi_test"]["ortalama_mAP50"] > eski["kendi_test"]["ortalama_mAP50"]
    sonuc["gecti"] = all(sonuc["kabul"].values())
    hedef = KOK / "runs/yolo26s_yakin_eldiven_v5/karsilastirma.json"
    hedef.write_text(json.dumps(sonuc, indent=2, ensure_ascii=False))
    print("kabul:", sonuc["kabul"], "geçti:", sonuc["gecti"])


if __name__ == "__main__":
    main()
