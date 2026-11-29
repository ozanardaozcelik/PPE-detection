# Webcam ile kendi KKD verimizi toplama + modelle ön etiketleme
# Kullanım:
#   python egitim/veri_topla.py --oturum ozan_turuncu_baret
#   python egitim/veri_topla.py --oturum sinif_yan --aralik 0.3 --kaynak 1
# Tuşlar: BOŞLUK = kaydı başlat/durdur, q = çıkış
# Çıktı : data/kendi/<oturum>/images/*.jpg ve labels/*.txt (YOLO formatı, model ön etiketi)
# Ön etiketler hatalı olabilir; CVAT / Label Studio / Roboflow ile kontrol edilip düzeltilmeli.

import argparse
import time
from pathlib import Path

import cv2

KOK = Path(__file__).resolve().parent.parent
MODEL = KOK / "modeller" / "kkd_yolo26s_yakin_eldiven.pt"

IPUCLARI = [
    "Karsidan dur", "Sola don", "Saga don", "Arkani don", "One egil",
    "Yaklas", "Uzaklas", "Kollarini kaldir", "Otur", "Yuru",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oturum", required=True, help="ör. ozan_tam_kkd, eralp_baretsiz")
    ap.add_argument("--kaynak", default="0")
    ap.add_argument("--aralik", type=float, default=0.5, help="iki kayıt arası saniye")
    ap.add_argument("--model", default=str(MODEL))
    ap.add_argument("--etiketleme", action="store_true", default=True)
    ap.add_argument("--etiketsiz", dest="etiketleme", action="store_false", help="ön etiket üretme")
    a = ap.parse_args()

    hedef = KOK / "data" / "kendi" / a.oturum
    (hedef / "images").mkdir(parents=True, exist_ok=True)
    (hedef / "labels").mkdir(parents=True, exist_ok=True)

    model = None
    if a.etiketleme and Path(a.model).exists():
        from ultralytics import YOLO
        model = YOLO(a.model)

    cap = cv2.VideoCapture(int(a.kaynak) if a.kaynak.isdigit() else a.kaynak)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    if not cap.isOpened():
        raise SystemExit(f"Kamera açılamadı: {a.kaynak}")

    kayit, son, sayi = False, 0.0, len(list((hedef / "images").glob("*.jpg")))
    while True:
        ok, kare = cap.read()
        if not ok:
            break
        simdi = time.time()
        if kayit and simdi - son >= a.aralik:
            ad = f"{a.oturum}_{int(simdi * 1000)}"
            cv2.imwrite(str(hedef / "images" / f"{ad}.jpg"), kare, [cv2.IMWRITE_JPEG_QUALITY, 92])
            satirlar = []
            if model is not None:
                r = model.predict(kare, conf=0.35, verbose=False)[0]
                for c, b in zip(r.boxes.cls.tolist(), r.boxes.xywhn.tolist()):
                    satirlar.append(f"{int(c)} " + " ".join(f"{v:.6f}" for v in b))
            (hedef / "labels" / f"{ad}.txt").write_text("\n".join(satirlar) + ("\n" if satirlar else ""))
            son, sayi = simdi, sayi + 1

        goster = kare.copy()
        ipucu = IPUCLARI[(sayi // 15) % len(IPUCLARI)]
        cv2.putText(goster, f"{'KAYIT' if kayit else 'BEKLEMEDE'}  {sayi} kare", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255) if kayit else (200, 200, 200), 2)
        cv2.putText(goster, f"Poz: {ipucu}", (20, 85), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
        cv2.putText(goster, "BOSLUK: baslat/durdur  q: cikis", (20, goster.shape[0] - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imshow("KKD veri toplama", goster)
        tus = cv2.waitKey(1) & 0xFF
        if tus == ord("q"):
            break
        if tus == ord(" "):
            kayit = not kayit

    cap.release()
    cv2.destroyAllWindows()
    print(f"{sayi} kare: {hedef}")


if __name__ == "__main__":
    main()
