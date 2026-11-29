# KKD tespiti — basit webcam / görüntü / video demosu
# Model: kendi YOLO26 modelimiz (.pt) ya da referans projenin YOLOv5 TorchScript modeli
# Kullanım:
#   python uygulama/webcam_demo.py                                  # varsayılan webcam (0)
#   python uygulama/webcam_demo.py --kaynak 1                       # ikinci kamera
#   python uygulama/webcam_demo.py --model modeller/referans/ppe_detection.torchscript
#   python uygulama/webcam_demo.py --zorunlu kask,yelek,maske,eldiven
#   python uygulama/webcam_demo.py --kaynak foto.jpg --cikti sonuc.jpg
# Tuşlar: q = çıkış, s = ekran görüntüsü kaydet

import argparse
import time
import warnings
from pathlib import Path

import cv2
import numpy as np
import torch
import torchvision

warnings.filterwarnings("ignore", category=FutureWarning)

KOK = Path(__file__).resolve().parent.parent
REFERANS_MODEL = KOK / "modeller" / "referans" / "ppe_detection.torchscript"
KENDI_MODEL = KOK / "modeller" / "kkd_yolo26s_yakin_eldiven.pt"
VARSAYILAN_MODEL = KENDI_MODEL if KENDI_MODEL.exists() else REFERANS_MODEL

SINIFLAR = ["gloves", "helmet", "human", "mask", "vest"]
TR_AD = {"gloves": "Eldiven", "helmet": "Kask", "human": "Kisi", "mask": "Maske", "vest": "Yelek"}
RENK = {
    "gloves": (200, 80, 200),
    "helmet": (255, 200, 0),
    "human": (60, 60, 230),
    "mask": (230, 230, 230),
    "vest": (0, 200, 255),
}
TR_KOD = {"kask": "helmet", "yelek": "vest", "maske": "mask", "eldiven": "gloves"}
KKD = ["helmet", "vest", "mask"]
GIRIS = 640


def model_yukle(yol, cihaz):
    if str(yol).endswith(".pt"):
        from ultralytics import YOLO
        return YOLO(str(yol))
    model = torch.jit.load(str(yol), map_location=cihaz).eval()
    with torch.no_grad():
        model(torch.zeros(1, 3, GIRIS, GIRIS, device=cihaz))
    return model


def tespit_et(model, kare, cihaz, guven=0.4, iou=0.45):
    if not isinstance(model, torch.jit.ScriptModule):
        r = model.predict(kare, conf=guven, iou=iou, imgsz=GIRIS, device=cihaz, verbose=False)[0]
        return [(r.names[int(c)], float(s), b) for c, s, b in
                zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.round().int().cpu().numpy())]
    h, w = kare.shape[:2]
    x = cv2.resize(kare, (GIRIS, GIRIS))[:, :, ::-1].copy()
    t = torch.from_numpy(x).to(cihaz).permute(2, 0, 1)[None].float() / 255.0
    with torch.no_grad():
        cikis = model(t)
    p = (cikis[0] if isinstance(cikis, (tuple, list)) else cikis)[0]

    skor_sinif, sinif = p[:, 5:].max(1)
    skor = p[:, 4] * skor_sinif
    p, skor, sinif = p[skor > guven], skor[skor > guven], sinif[skor > guven]
    if len(p) == 0:
        return []

    kutu = torch.stack([p[:, 0] - p[:, 2] / 2, p[:, 1] - p[:, 3] / 2,
                        p[:, 0] + p[:, 2] / 2, p[:, 1] + p[:, 3] / 2], 1)
    tut = torchvision.ops.batched_nms(kutu, skor, sinif, iou)
    olcek = torch.tensor([w / GIRIS, h / GIRIS, w / GIRIS, h / GIRIS], device=cihaz)
    kutu = (kutu[tut] * olcek).round().int().cpu().numpy()
    return [(SINIFLAR[c], float(s), b) for c, s, b in zip(sinif[tut].tolist(), skor[tut].tolist(), kutu)]


def ciz(kare, tespitler, fps=None):
    for ad, skor, (x1, y1, x2, y2) in tespitler:
        renk = RENK[ad]
        cv2.rectangle(kare, (x1, y1), (x2, y2), renk, 2)
        etiket = f"{TR_AD[ad]} {skor:.0%}"
        (tw, th), _ = cv2.getTextSize(etiket, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        cv2.rectangle(kare, (x1, max(0, y1 - th - 8)), (x1 + tw + 6, y1), renk, -1)
        cv2.putText(kare, etiket, (x1 + 3, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

    bulunan = {ad for ad, _, _ in tespitler}
    panel = np.zeros((kare.shape[0], 220, 3), dtype=np.uint8)
    panel[:] = (40, 40, 40)
    cv2.putText(panel, "KKD Durumu", (15, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    for i, ad in enumerate(KKD):
        var = ad in bulunan
        y = 60 + i * 55
        cv2.rectangle(panel, (15, y), (205, y + 42), (0, 170, 0) if var else (0, 0, 200), -1)
        cv2.putText(panel, f"{TR_AD[ad]}: {'VAR' if var else 'YOK'}", (25, y + 29),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    y = 60 + len(KKD) * 55 + 20
    if "human" not in bulunan:
        durum, renk = "Kisi yok", (150, 150, 150)
    elif all(ad in bulunan for ad in KKD):
        durum, renk = "TAM KORUMALI", (0, 220, 0)
    else:
        durum, renk = "IHLAL!", (0, 0, 255)
    cv2.putText(panel, durum, (15, y), cv2.FONT_HERSHEY_SIMPLEX, 0.9, renk, 2)
    if fps is not None:
        cv2.putText(panel, f"FPS: {fps:.1f}", (15, kare.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
    return np.hstack([kare, panel])


def main():
    ap = argparse.ArgumentParser(description="KKD tespiti webcam demosu")
    ap.add_argument("--kaynak", default="0", help="kamera no, video ya da görüntü dosyası")
    ap.add_argument("--model", default=str(VARSAYILAN_MODEL))
    ap.add_argument("--guven", type=float, default=0.4)
    ap.add_argument("--zorunlu", default="kask,yelek,maske", help="kontrol edilecek KKD'ler: kask,yelek,maske,eldiven")
    ap.add_argument("--cihaz", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--cikti", help="görüntü girişinde sonucu bu dosyaya kaydet (pencere açmaz)")
    a = ap.parse_args()
    KKD[:] = [TR_KOD[k.strip()] for k in a.zorunlu.split(",") if k.strip()]

    model = model_yukle(a.model, a.cihaz)
    print(f"Model yüklendi ({a.cihaz}): {a.model}")

    yol = Path(a.kaynak)
    if yol.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}:
        kare = cv2.imread(str(yol))
        tespitler = tespit_et(model, kare, a.cihaz, a.guven)
        for ad, s, b in tespitler:
            print(f"  {TR_AD[ad]:8s} {s:.2f}  {b.tolist()}")
        sonuc = ciz(kare, tespitler)
        if a.cikti:
            cv2.imwrite(a.cikti, sonuc)
            print(f"Kaydedildi: {a.cikti}")
        else:
            cv2.imshow("KKD Tespit", sonuc)
            cv2.waitKey(0)
        return

    cap = cv2.VideoCapture(int(a.kaynak) if a.kaynak.isdigit() else a.kaynak)
    if not cap.isOpened():
        raise SystemExit(f"Kaynak açılamadı: {a.kaynak}")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    fps, onceki = 0.0, time.time()
    while True:
        ok, kare = cap.read()
        if not ok:
            break
        tespitler = tespit_et(model, kare, a.cihaz, a.guven)
        simdi = time.time()
        fps = 0.9 * fps + 0.1 / max(simdi - onceki, 1e-6)
        onceki = simdi
        sonuc = ciz(kare, tespitler, fps)
        cv2.imshow("KKD Tespit  (q: cikis, s: kaydet)", sonuc)
        tus = cv2.waitKey(1) & 0xFF
        if tus == ord("q"):
            break
        if tus == ord("s"):
            ad = f"kayit_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(ad, sonuc)
            print(f"Kaydedildi: {ad}")

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
