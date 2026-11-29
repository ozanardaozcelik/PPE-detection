# KKD v5 veri toplama ve etiket kontrol aracı (PyQt5)
# Plan: docs/VERI_TOPLAMA_PLANI.md (1. aşama, ~885 kare)
#
# 1 · ÇEKİM: kişi, mekân ve ekipman durumu (k01–k16, zor örnekler z01–z05) seçilir, 20–30 sn kayıt yapılır.
#     Kayıt sırasında saniyede 1 kare kaydedilir ve v4 modeliyle o an otomatik etiketlenir.
#     Telefonla çekilmiş foto/video da "Dosyadan ekle" ile aynı şekilde eklenebilir (videodan saniyede 1 kare).
# 2 · ETİKET KONTROL: her kare açılır, modelin kutuları gözle düzeltilir, kişi sayısı (0/1/2) doğrulanır.
#
# Çıktı (data/kendi_v5/):
#   images/<kisi>_<mekan>_<durum>_p<kişi sayısı>_<sıra>.jpg   ör. eralp_lab_k02_p1_0013.jpg, ozan-eralp_lab_k01-k02_p2_0004.jpg
#   labels/*.txt   YOLO formatı, sınıf sırası classes.txt ile aynı (model sırası)
#   videolar/*.mp4 ham kayıtlar
#   kayit.json     her karenin kişileri, mekânı, durumu, kişi sayısı, kontrol edildi mi (asıl bilgi kaynağı)
#
# Kullanım:
#   .venv/bin/python uygulama/veri_toplama.py
#   .venv/bin/python uygulama/veri_toplama.py --kaynak 2 --mekan lab --kisi eralp

import argparse
import copy
import getpass
import json
import os
import random
import re
import sys
import time
import zipfile
from pathlib import Path

# PyQt5 cv2'den önce yüklenmeli (bkz. kkd_arayuz.py)
from PyQt5.QtCore import QRectF, Qt, QThread, QTimer, QUrl, pyqtSignal
from PyQt5.QtGui import QColor, QDesktopServices, QFont, QFontDatabase, QImage, QKeySequence, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QCheckBox, QComboBox, QFileDialog,
                             QFormLayout, QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow,
                             QMessageBox, QPushButton, QScrollArea, QShortcut, QSizePolicy, QSpinBox, QTableWidget,
                             QTableWidgetItem, QTabWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

import cv2  # noqa: E402

os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)

KOK = Path(__file__).resolve().parent.parent
UYG = Path(__file__).resolve().parent
VERI = KOK / "data" / "kendi_v5"
RESIM, ETIKET, VIDEO = VERI / "images", VERI / "labels", VERI / "videolar"
KAYIT_DOSYA = VERI / "kayit.json"
MODEL_ADAYLARI = [KOK / "modeller" / "kkd_yolo26s_yakin_eldiven_v4.pt",
                  KOK / "modeller" / "kkd_yolo26s_yakin_eldiven_v3.pt"]
GORSEL_UZANTI = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_UZANTI = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".3gp"}

ZEMIN, KART, KART2, CIZGI = "#0b1016", "#131b24", "#1a2430", "#243241"
METIN, SOLUK = "#e7eef5", "#8597a8"
YESIL, KIRMIZI, TURUNCU, GRI, VURGU = "#22c55e", "#ef4444", "#f59e0b", "#64748b", "#22d3ee"
FONT = "Chakra Petch"

# Sınıf id sırası = model.names = classes.txt
SINIFLAR = ["gloves", "helmet", "human", "mask", "vest", "no_gloves"]
SINIF_AD = {"helmet": "Kask", "vest": "Yelek", "gloves": "Eldiven", "no_gloves": "Çıplak el", "mask": "Maske",
            "human": "Kişi"}
SINIF_RENK = {"helmet": "#facc15", "vest": "#fb923c", "gloves": "#c084fc", "mask": "#38bdf8", "no_gloves": "#ef4444",
              "human": "#94a3b8"}
TUS_SIRASI = ["helmet", "vest", "gloves", "no_gloves", "mask", "human"]  # klavyede 1..6
ESIK = {"helmet": 0.41, "vest": 0.48, "gloves": 0.40, "mask": 0.45, "no_gloves": 0.40, "human": 0.50}  # v4 F1-max

# Plan 1. aşama: kod -> ad, hedef kare, ekipman (kask, yelek, eldiven, maske; 1 = takılı) ya da açıklama
DURUMLAR = {}
for _kod, _k, _y, _e, _m, _hedef, _ad in [
        ("k01", 1, 1, 1, 1, 100, "Tam korumalı"), ("k02", 0, 1, 1, 1, 75, "Kasksız"),
        ("k03", 1, 0, 1, 1, 60, "Yeleksiz"), ("k04", 1, 1, 0, 1, 75, "Eldivensiz"),
        ("k05", 1, 1, 1, 0, 60, "Maskesiz"), ("k06", 0, 0, 1, 1, 30, "Kask + yelek yok"),
        ("k07", 0, 1, 0, 1, 30, "Kask + eldiven yok"), ("k08", 0, 1, 1, 0, 30, "Kask + maske yok"),
        ("k09", 1, 0, 0, 1, 30, "Yelek + eldiven yok"), ("k10", 1, 0, 1, 0, 30, "Yelek + maske yok"),
        ("k11", 1, 1, 0, 0, 30, "Eldiven + maske yok"), ("k12", 0, 0, 0, 1, 25, "Sadece maske"),
        ("k13", 0, 0, 1, 0, 25, "Sadece eldiven"), ("k14", 0, 1, 0, 0, 25, "Sadece yelek"),
        ("k15", 1, 0, 0, 0, 25, "Sadece kask"), ("k16", 0, 0, 0, 0, 75, "Hiç ekipman yok")]:
    DURUMLAR[_kod] = {"ad": _ad, "hedef": _hedef, "ekipman": (_k, _y, _e, _m), "not": ""}
for _kod, _hedef, _ad, _not in [
        ("z01", 100, "Boş arka plan", "Kadrajda kimse olmasın (sandalye, askıdaki mont, kapı). Etiket dosyası boş kalır."),
        ("z02", 15, "Şapka / bere / kapüşon", "Kask YOK. Şapka kask diye etiketlenmez."),
        ("z03", 15, "FFP2 / kumaş / siyah maske", "Bu maskeler etiketlenmez; sadece cerrahi maske = Maske."),
        ("z04", 15, "Turuncu / sarı tişört, mont", "Yelek YOK. Turuncu kıyafet yelek diye etiketlenmez."),
        ("z05", 15, "Yakın çıplak el, yüzü elle kapatma", "Eller kameraya yakın ve eldivensiz; her el Çıplak el.")]:
    DURUMLAR[_kod] = {"ad": _ad, "hedef": _hedef, "ekipman": None, "not": _not}
TOPLAM_HEDEF = sum(d["hedef"] for d in DURUMLAR.values())
GRUPLAMA = ["Sınıfa göre", "Videoya göre"]
EKIPMAN_AD = ["Kask", "Yelek", "Eldiven", "Maske"]

IPUCLARI = ["Kameraya doğru yürü", "Dur, kameraya bak", "45° sağa dön", "45° sola dön", "Yana dön (90°)",
            "Ellerini kameraya uzat, avuç içini göster", "Ellerini göğüs hizasında tut", "Bir şey al (telefon, kutu)",
            "Geri çekil, uzaklaş"]
DOSYA_RE = re.compile(r"^(?P<kisi>[a-z0-9-]+)_(?P<mekan>[a-z0-9]+)_(?P<durum>[kz]\d\d(?:-[kz]\d\d)?)_p(?P<n>\d)_\d+$")


# ---------------------------------------------------------------- yardımcılar

def temiz(s):
    """Dosya adında kullanılacak sade ad: küçük harf, Türkçe karaktersiz, yalnız harf/rakam."""
    s = s.strip().lower().translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
    return re.sub(r"[^a-z0-9]+", "", s)


def ekipman_kisa(kod):
    e = DURUMLAR[kod]["ekipman"]
    return " ".join(f"{a[0]}{'✓' if v else '✗'}" for a, v in zip(EKIPMAN_AD, e)) if e else "zor örnek"


def beklenen_html(kod, kisi=""):
    d = DURUMLAR.get(kod)
    bas = f"<b>{kisi.upper()}</b> &nbsp; " if kisi else ""
    if d is None:
        return bas + f"<span style='color:{SOLUK}'>bilinmeyen durum</span>"
    if d["ekipman"]:
        return bas + " &nbsp; ".join(
            f"<span style='color:{YESIL if v else KIRMIZI}'>{'✓' if v else '✗'}&nbsp;{a}</span>"
            for a, v in zip(EKIPMAN_AD, d["ekipman"]))
    return bas + f"<span style='color:{TURUNCU}'>{d['ad']}</span><br><span style='color:{SOLUK}'>{d['not']}</span>"


def kesisim_orani(a, b):
    """İki kutunun (x1, y1, x2, y2) kesişim / birleşim oranı (IoU)."""
    g = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    birlesim = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - g
    return g / birlesim if birlesim > 0 else 0


def etiket_oku(yol):
    satirlar = []
    if yol.exists():
        for s in yol.read_text().split("\n"):
            p = s.split()
            if len(p) == 5:
                try:
                    satirlar.append((int(p[0]), *map(float, p[1:])))
                except ValueError:
                    pass
    return satirlar


def etiket_yaz(yol, satirlar):
    yol.write_text("".join(f"{c} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n" for c, x, y, w, h in satirlar))


def bgr_qimage(kare):
    rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    return QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888).copy()


def sonraki_sira(onek):
    en = 0
    for p in RESIM.glob(f"{onek}_*.jpg"):
        m = re.fullmatch(re.escape(onek) + r"_(\d+)", p.stem)
        if m:
            en = max(en, int(m.group(1)))
    return en + 1


def kameralari_bul():
    """Video yakalama aygıtları: [(no, ad)]. Her kamera iki düğüm açar; görüntü veren index=0 olandır."""
    sonuc = []
    for d in Path("/sys/class/video4linux").glob("video*"):
        try:
            if (d / "index").read_text().strip() != "0":
                continue
            sonuc.append((int(d.name[5:]), (d / "name").read_text().strip().split(":")[0]))
        except (OSError, ValueError):
            continue
    return sorted(sonuc) or [(0, "Kamera")]


_MODEL = {}


def model_yukle(yol):
    if yol not in _MODEL:
        import torch
        from ultralytics import YOLO
        _MODEL[yol] = (YOLO(str(yol)), "cuda" if torch.cuda.is_available() else "cpu")
    return _MODEL[yol]


def etiketle(model, cihaz, kare):
    r = model.predict(kare, conf=min(ESIK.values()), iou=0.45, imgsz=640, device=cihaz, verbose=False)[0]
    sonuc = []
    for c, s, b in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xywhn.tolist()):
        ad = r.names[int(c)]
        if ad in SINIFLAR and s >= ESIK[ad]:
            sonuc.append((SINIFLAR.index(ad), *b))
    return sonuc


def kare_kaydet(kare, b, model, cihaz):
    """Kareyi images/ altına yazar, model ön etiketini labels/ altına yazar. Boş arka planda etiket boş kalır."""
    ad = f"{b['onek']}_{b['sira']:04d}"
    b["sira"] += 1
    cv2.imwrite(str(RESIM / f"{ad}.jpg"), kare, [cv2.IMWRITE_JPEG_QUALITY, 95])
    satirlar = [] if b["kisi_sayisi"] == 0 or model is None else etiketle(model, cihaz, kare)
    etiket_yaz(ETIKET / f"{ad}.txt", satirlar)
    return ad + ".jpg", len(satirlar)


class Kayit:
    """kayit.json: dosya adı -> kişiler, mekân, durum(lar), kişi sayısı, kaynak video, kontrol edildi mi."""

    def __init__(self):
        self.v = {}
        if KAYIT_DOSYA.exists():
            try:
                self.v = json.loads(KAYIT_DOSYA.read_text(encoding="utf-8"))
            except ValueError:
                KAYIT_DOSYA.replace(KAYIT_DOSYA.with_name(f"kayit_bozuk_{int(time.time())}.json"))

    def kaydet(self):
        gecici = KAYIT_DOSYA.with_suffix(".tmp")
        gecici.write_text(json.dumps(self.v, ensure_ascii=False, indent=1), encoding="utf-8")
        gecici.replace(KAYIT_DOSYA)

    def bilgi(self, ad):
        if ad in self.v:
            return self.v[ad]
        m = DOSYA_RE.match(Path(ad).stem)  # kayıtta yoksa dosya adından çıkar
        if not m:
            return {"kisiler": [], "kombinasyonlar": [], "kisi_sayisi": None, "mekan": "", "kontrol": False}
        return {"kisiler": [] if m["kisi"] == "bos" else m["kisi"].split("-"),
                "kombinasyonlar": m["durum"].split("-"), "kisi_sayisi": int(m["n"]), "mekan": m["mekan"],
                "kontrol": False}

    def ekle(self, ad, b, kutu):
        self.v[ad] = {"kisiler": b["kisiler"], "kombinasyonlar": b["kombinasyonlar"], "kisi_sayisi": b["kisi_sayisi"],
                      "mekan": b["mekan"], "kaynak": b["kaynak"], "zaman": time.strftime("%Y-%m-%d %H:%M:%S"),
                      "otomatik_kutu": kutu, "kontrol": False}

    def sayim(self):
        durum = {kod: [0, 0] for kod in DURUMLAR}
        kisi = {0: 0, 1: 0, 2: 0}
        toplam = kontrol = 0
        for p in RESIM.glob("*.jpg"):
            b = self.bilgi(p.name)
            ok = bool(b.get("kontrol"))
            toplam += 1
            kontrol += ok
            if b.get("kisi_sayisi") in kisi:
                kisi[b["kisi_sayisi"]] += 1
            for kod in set(b.get("kombinasyonlar", [])):
                if kod in durum:
                    durum[kod][0] += 1
                    durum[kod][1] += ok
        return durum, kisi, toplam, kontrol


def arayuz_oku():
    try:
        return json.loads((VERI / "arayuz.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def arayuz_yaz(**degerler):
    """Arayüz tercihlerini (filtre, gruplama, son kare, son sekme) saklar; araç kapanıp açılınca kalınan yerden devam edilir."""
    a = arayuz_oku()
    a.update(degerler)
    try:
        (VERI / "arayuz.json").write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def kart(baslik=None):
    f = QFrame()
    f.setObjectName("kart")
    v = QVBoxLayout(f)
    v.setContentsMargins(14, 12, 14, 12)
    v.setSpacing(8)
    if baslik:
        etiket = QLabel(baslik.upper())
        etiket.setObjectName("baslik")
        v.addWidget(etiket)
    return f, v


# ---------------------------------------------------------------- arka plan iş parçacıkları

class Kamera(QThread):
    kare = pyqtSignal(object)
    kaydedildi = pyqtSignal(str, object, int)
    durum = pyqtSignal(str)
    hata = pyqtSignal(str)

    def __init__(self, kaynak, model_yolu):
        super().__init__()
        self.kaynak, self.model_yolu = kaynak, model_yolu
        self.kayit = None  # kayıt sürerken bilgi sözlüğü; GUI atar, iş parçacığı okur
        self._dur = False

    def durdur(self):
        self.kayit = None
        self._dur = True
        self.wait(4000)

    def run(self):
        model = cihaz = None
        if self.model_yolu:
            self.durum.emit("Model yükleniyor…")
            try:
                model, cihaz = model_yukle(self.model_yolu)
            except Exception as e:  # noqa: BLE001
                self.hata.emit(f"Model yüklenemedi, kareler etiketsiz kaydedilecek: {e}")
        k = self.kaynak
        cap = cv2.VideoCapture(int(k), cv2.CAP_V4L2) if str(k).isdigit() else cv2.VideoCapture(str(k))
        if not cap.isOpened():
            self.hata.emit(f"Kamera {k} açılamadı. Takılı mı? Başka bir program kullanıyor olabilir.")
            return
        if str(k).isdigit():
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.durum.emit(f"Kamera hazır · {int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))}×{int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))}"
                        f"{' · ' + cihaz.upper() if cihaz else ''}")
        yazici, aktif, son = None, None, 0.0
        try:
            while not self._dur:
                ok, kare = cap.read()
                if not ok:
                    self.hata.emit("Kameradan görüntü gelmiyor. Kablo çıkmış olabilir; takıp kamerayı yeniden seçin.")
                    break
                b = self.kayit
                if b is not aktif:
                    if yazici is not None:
                        yazici.release()
                        yazici = None
                    aktif = b
                    if b is not None:
                        h, w = kare.shape[:2]
                        fps = cap.get(cv2.CAP_PROP_FPS) or 30
                        yazici = cv2.VideoWriter(str(b["video_yol"]), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
                        son = 0.0
                if aktif is not None:
                    yazici.write(kare)
                    t = time.monotonic()
                    if t - son >= aktif["aralik"]:
                        son = t
                        ad, n = kare_kaydet(kare, aktif, model, cihaz)
                        self.kaydedildi.emit(ad, dict(aktif), n)
                self.kare.emit(kare)
                if not str(k).isdigit():
                    time.sleep(1 / 30)  # video dosyasıyla denerken gerçek hızda oynat
        finally:
            if yazici is not None:
                yazici.release()
            cap.release()


class IceAktar(QThread):
    """Telefondan gelen foto/videoları ekler: video ise saniyede 1 kare, foto ise olduğu gibi (en fazla 1280 px)."""
    kaydedildi = pyqtSignal(str, object, int)
    ilerleme = pyqtSignal(str)
    hata = pyqtSignal(str)

    def __init__(self, yollar, bilgi, model_yolu):
        super().__init__()
        self.yollar, self.bilgi, self.model_yolu = yollar, bilgi, model_yolu
        self._dur = False

    @staticmethod
    def _kucult(kare):
        h, w = kare.shape[:2]
        o = 1280 / max(h, w)
        return cv2.resize(kare, (round(w * o), round(h * o)), interpolation=cv2.INTER_AREA) if o < 1 else kare

    def _kaydet(self, kare, model, cihaz):
        ad, n = kare_kaydet(self._kucult(kare), self.bilgi, model, cihaz)
        self.kaydedildi.emit(ad, dict(self.bilgi), n)

    def run(self):
        model = cihaz = None
        if self.model_yolu:
            self.ilerleme.emit("Model yükleniyor…")
            try:
                model, cihaz = model_yukle(self.model_yolu)
            except Exception as e:  # noqa: BLE001
                self.hata.emit(f"Model yüklenemedi, kareler etiketsiz eklenecek: {e}")
        for i, yol in enumerate(self.yollar, 1):
            if self._dur:
                break
            self.ilerleme.emit(f"{i}/{len(self.yollar)} · {yol.name}")
            self.bilgi["kaynak"] = yol.name
            if yol.suffix.lower() in GORSEL_UZANTI:
                kare = cv2.imread(str(yol))
                if kare is None:
                    self.hata.emit(f"Okunamadı: {yol.name}")
                    continue
                self._kaydet(kare, model, cihaz)
                continue
            cap = cv2.VideoCapture(str(yol))
            if not cap.isOpened():
                self.hata.emit(f"Video açılamadı: {yol.name}")
                continue
            adim = max(1, round((cap.get(cv2.CAP_PROP_FPS) or 30) * self.bilgi["aralik"]))
            n = 0
            while not self._dur and cap.grab():
                if n % adim == 0:
                    ok, kare = cap.retrieve()
                    if ok:
                        self._kaydet(kare, model, cihaz)
                n += 1
            cap.release()


# ---------------------------------------------------------------- 1 · çekim sekmesi

class CekimSekmesi(QWidget):
    kayit_durumu = pyqtSignal(bool)  # kayıt/aktarma sürüyor mu (sekme geçişini kilitlemek için)

    def __init__(self, kayit, args, model_yolu):
        super().__init__()
        self.kayit, self.args, self.model_yolu = kayit, args, model_yolu
        self.kamera = None
        self.aktarici = None
        self.bilgi = None
        self.bekleyen = None
        self.geri_sayim = 0
        self.kayit_bas = 0.0
        self.bu_kayit = 0
        self.ipucu_bas = 0  # her kayıt pozlara farklı yerden başlar; kısa kayıtta hep aynı pozlar atlanmasın
        self.saat = QTimer(self)
        self.saat.timeout.connect(self._tik)

        ana = QHBoxLayout(self)
        ana.setContentsMargins(14, 14, 14, 14)
        ana.setSpacing(14)

        # sol: önizleme
        sol = QVBoxLayout()
        self.onizleme = QLabel("Kamera kapalı")
        self.onizleme.setAlignment(Qt.AlignCenter)
        self.onizleme.setMinimumSize(640, 360)
        self.onizleme.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.onizleme.setStyleSheet(f"background:#000; border:1px solid {CIZGI}; border-radius:10px; color:{SOLUK};")
        sol.addWidget(self.onizleme, 1)
        alt = QHBoxLayout()
        self.kayit_btn = QPushButton("●  Kaydı başlat  (Boşluk)")
        self.kayit_btn.setObjectName("buyuk")
        self.kayit_btn.clicked.connect(self.basla_dur)
        alt.addWidget(self.kayit_btn, 1)
        alt.addWidget(QLabel("Süre"))
        self.sure = QSpinBox()
        self.sure.setRange(5, 120)
        self.sure.setValue(30)
        self.sure.setSuffix(" sn")
        alt.addWidget(self.sure)
        alt.addWidget(QLabel("Poz"))
        self.poz_sure = QSpinBox()
        self.poz_sure.setRange(3, 20)
        self.poz_sure.setValue(6)
        self.poz_sure.setSuffix(" sn")
        self.poz_sure.setToolTip("Ekrandaki her poz komutunun kaç saniye kalacağı")
        alt.addWidget(self.poz_sure)
        self.aynala = QCheckBox("Önizlemeyi aynala")
        self.aynala.setChecked(True)
        self.aynala.setToolTip("Sadece ekranda; kaydedilen kareler aynalanmaz")
        alt.addWidget(self.aynala)
        sol.addLayout(alt)
        self.durum_yazi = QLabel("")
        self.durum_yazi.setWordWrap(True)
        sol.addWidget(self.durum_yazi)
        ana.addLayout(sol, 3)

        # sağ: form + ilerleme
        sag = QVBoxLayout()
        sag.setSpacing(12)
        fk, fv = kart("Çekim bilgisi")
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)
        kam_satir = QHBoxLayout()
        self.kamera_sec = QComboBox()
        kam_satir.addWidget(self.kamera_sec, 1)
        yenile = QPushButton("↻")
        yenile.setToolTip("Kamera listesini yenile")
        yenile.setFixedWidth(40)
        yenile.clicked.connect(self.kameralari_doldur)
        kam_satir.addWidget(yenile)
        form.addRow("Kamera", kam_satir)
        self.mekan = QComboBox()
        self.mekan.setEditable(True)
        self.mekan.addItems(["lab", "koridor", "kapi", "sinif", "ev"])
        if args.mekan:
            self.mekan.setCurrentText(args.mekan)
        form.addRow("Mekân", self.mekan)
        self.kisi_sayisi = QComboBox()
        self.kisi_sayisi.addItem("1 kişi", 1)
        self.kisi_sayisi.addItem("2 kişi", 2)
        self.kisi_sayisi.addItem("0 kişi · boş arka plan (z01)", 0)
        form.addRow("Kişi sayısı", self.kisi_sayisi)
        varsayilan = args.kisi or (getpass.getuser() if getpass.getuser() in ("ozan", "eralp", "yakup") else "ozan")
        self.kisi1, self.durum1 = self._kisi_alanlari(varsayilan)
        self.kisi2, self.durum2 = self._kisi_alanlari("ozan" if varsayilan != "ozan" else "eralp")
        self.durum2.setCurrentIndex(1)
        form.addRow("Kişi 1", self.kisi1)
        form.addRow("Durum 1", self.durum1)
        self.k2_etiket, self.d2_etiket = QLabel("Kişi 2"), QLabel("Durum 2")
        form.addRow(self.k2_etiket, self.kisi2)
        form.addRow(self.d2_etiket, self.durum2)
        fv.addLayout(form)
        self.beklenen = QLabel()
        self.beklenen.setWordWrap(True)
        self.beklenen.setTextFormat(Qt.RichText)
        self.beklenen.setStyleSheet(f"background:{KART2}; border-radius:8px; padding:10px; font-size:15px;")
        fv.addWidget(self.beklenen)
        self.ice_btn = QPushButton("Dosyadan ekle (telefon foto / video)…")
        self.ice_btn.setToolTip("Seçilen dosyalar yukarıdaki kişi/mekân/durum bilgisiyle eklenir; videodan saniyede 1 kare")
        self.ice_btn.clicked.connect(self.dosyadan_ekle)
        fv.addWidget(self.ice_btn)
        sag.addWidget(fk)

        ik, iv = kart("İlerleme · 1. aşama")
        self.ozet = QLabel()
        self.ozet.setWordWrap(True)
        iv.addWidget(self.ozet)
        self.tablo = QTableWidget(len(DURUMLAR), 4)
        self.tablo.setHorizontalHeaderLabels(["Kod", "Durum", "Kare", "Kontrol"])
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tablo.setToolTip("Tıkla: bu durumu seç (Durum 1)")
        hh = self.tablo.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        self.tablo.cellClicked.connect(self._tablodan_sec)
        iv.addWidget(self.tablo, 1)
        paket = QPushButton("Paketle (zip) · Ozan'a gönder")
        paket.clicked.connect(self.paketle)
        iv.addWidget(paket)
        sag.addWidget(ik, 1)
        ana.addLayout(sag, 2)

        for w in (self.kisi_sayisi, self.durum1, self.durum2):
            w.currentIndexChanged.connect(self._form_guncelle)
        for w in (self.kisi1, self.kisi2):
            w.currentTextChanged.connect(self._form_guncelle)
        kisa = QShortcut(QKeySequence("Space"), self)
        kisa.setContext(Qt.WidgetWithChildrenShortcut)
        kisa.activated.connect(self.basla_dur)

        self.kameralari_doldur(ilk=True)
        self.kamera_sec.currentIndexChanged.connect(lambda _: self.kamera_ac(yeniden=True))
        self._form_guncelle()
        self.ilerleme_guncelle()

    def _kisi_alanlari(self, kisi):
        ad = QComboBox()
        ad.setEditable(True)
        ad.addItems(["ozan", "eralp", "yakup"])
        ad.setCurrentText(kisi)
        durum = QComboBox()
        for kod, d in DURUMLAR.items():
            if kod == "z01":
                continue
            if kod == "z02":
                durum.insertSeparator(durum.count())
            durum.addItem(f"{kod} · {d['ad']}   [{ekipman_kisa(kod)}]", kod)
        return ad, durum

    # --- kamera
    def kameralari_doldur(self, ilk=False):
        onceki = self.kamera_sec.currentData()
        self.kamera_sec.blockSignals(True)
        self.kamera_sec.clear()
        kaynak = self.args.kaynak if ilk else None
        if kaynak is not None and not str(kaynak).isdigit():
            self.kamera_sec.addItem(f"Dosya · {Path(kaynak).name}", kaynak)
        for no, ad in kameralari_bul():
            self.kamera_sec.addItem(f"{no} · {ad}", str(no))
        hedef = kaynak if kaynak is not None else onceki
        i = self.kamera_sec.findData(str(hedef)) if hedef is not None else -1
        # varsayılan: harici kamera (dahili laptop kamerası genelde ilk sıradadır)
        self.kamera_sec.setCurrentIndex(i if i >= 0 else self.kamera_sec.count() - 1)
        self.kamera_sec.blockSignals(False)
        if not ilk:
            self.kamera_ac(yeniden=True)

    def kamera_ac(self, yeniden=False):
        if self.bilgi or self.geri_sayim:
            return
        if self.kamera is not None:
            if not yeniden and self.kamera.isRunning():
                return
            self.kamera_kapat()
        self.kamera = Kamera(self.kamera_sec.currentData(), self.model_yolu)
        self.kamera.kare.connect(self._goster)
        self.kamera.kaydedildi.connect(self._kaydedildi)
        self.kamera.durum.connect(lambda s: self._yaz(s))
        self.kamera.hata.connect(self._hata)
        self.kamera.start()

    def kamera_kapat(self):
        if self.bilgi or self.geri_sayim:
            self.kaydi_bitir()
        if self.kamera is not None:
            self.kamera.durdur()
            self.kamera = None
        self.onizleme.clear()
        self.onizleme.setText("Kamera kapalı")

    def _yaz(self, metin, renk=SOLUK):
        self.durum_yazi.setStyleSheet(f"color:{renk};")
        self.durum_yazi.setText(metin)

    def _hata(self, metin):
        self._yaz(metin, KIRMIZI)
        if self.bilgi or self.geri_sayim:
            self.kaydi_bitir()

    # --- form
    def _form_guncelle(self, *_):
        n = self.kisi_sayisi.currentData()
        for w in (self.kisi1, self.durum1):
            w.setEnabled(n > 0)
        for w in (self.kisi2, self.durum2, self.k2_etiket, self.d2_etiket):
            w.setVisible(n == 2)
        # tablodaki vurgu her zaman kayıtta kullanılacak durumu göstersin (Durum 1 ya da boş arka plan)
        satir = list(DURUMLAR).index("z01" if n == 0 else self.durum1.currentData())
        self.tablo.blockSignals(True)
        self.tablo.selectRow(satir)
        self.tablo.blockSignals(False)
        if n == 0:
            self.beklenen.setText(beklenen_html("z01"))
            return
        satirlar = [beklenen_html(self.durum1.currentData(), self.kisi1.currentText())]
        if n == 2:
            satirlar.append(beklenen_html(self.durum2.currentData(), self.kisi2.currentText()))
            if self.durum1.currentData() == self.durum2.currentData():
                satirlar.append(f"<span style='color:{TURUNCU}'>Plan: 2 kişili karelerde iki kişi farklı durumda olsun.</span>")
        self.beklenen.setText("<br>".join(satirlar))

    def _tablodan_sec(self, satir, _sutun):
        kod = list(DURUMLAR)[satir]
        if kod == "z01":
            self.kisi_sayisi.setCurrentIndex(self.kisi_sayisi.findData(0))
            return
        if self.kisi_sayisi.currentData() == 0:
            self.kisi_sayisi.setCurrentIndex(self.kisi_sayisi.findData(1))
        self.durum1.setCurrentIndex(self.durum1.findData(kod))

    def _bilgi_olustur(self):
        n = self.kisi_sayisi.currentData()
        mekan = temiz(self.mekan.currentText())
        if not mekan:
            QMessageBox.warning(self, "Eksik bilgi", "Mekân adı boş olamaz.")
            return None
        if n == 0:
            kisiler, durumlar, kisi_ad = [], ["z01"], "bos"
        else:
            kisiler = [temiz(self.kisi1.currentText())]
            durumlar = [self.durum1.currentData()]
            if n == 2:
                kisiler.append(temiz(self.kisi2.currentText()))
                durumlar.append(self.durum2.currentData())
            if not all(kisiler) or "bos" in kisiler:
                QMessageBox.warning(self, "Eksik bilgi", "Kişi adı boş olamaz.")
                return None
            if n == 2 and kisiler[0] == kisiler[1]:
                QMessageBox.warning(self, "Hatalı bilgi", "İki kişinin adı aynı olamaz.")
                return None
            kisi_ad = "-".join(kisiler)
        onek = f"{kisi_ad}_{mekan}_{'-'.join(durumlar)}_p{n}"
        return {"onek": onek, "kisiler": kisiler, "kombinasyonlar": durumlar, "kisi_sayisi": n, "mekan": mekan,
                "aralik": 1.0, "sira": sonraki_sira(onek)}

    def _form_kilit(self, kilit):
        for w in (self.kamera_sec, self.mekan, self.kisi_sayisi, self.kisi1, self.durum1, self.kisi2, self.durum2,
                  self.sure, self.poz_sure, self.ice_btn, self.tablo):
            w.setEnabled(not kilit)
        if not kilit:
            self._form_guncelle()
        self.kayit_durumu.emit(kilit)

    # --- kayıt
    def basla_dur(self):
        if self.aktarici is not None:
            return
        if self.bilgi or self.geri_sayim:
            self.kaydi_bitir()
            return
        if self.kamera is None or not self.kamera.isRunning():
            self._yaz("Kamera çalışmıyor. Kamerayı seçin ya da ↻ ile listeyi yenileyin.", KIRMIZI)
            return
        b = self._bilgi_olustur()
        if b is None:
            return
        self.bekleyen = b
        self.geri_sayim = 3
        self.bu_kayit = 0
        self._form_kilit(True)
        self.kayit_btn.setText("■  Durdur  (Boşluk)")
        self.saat.start(1000)

    def _tik(self):
        if self.geri_sayim:
            self.geri_sayim -= 1
            if self.geri_sayim == 0:
                b = self.bekleyen
                b["video_yol"] = VIDEO / f"{b['onek']}_{time.strftime('%Y%m%d_%H%M%S')}.mp4"
                b["kaynak"] = b["video_yol"].name
                b["sira"] = sonraki_sira(b["onek"])
                self.bilgi = b
                self.kayit_bas = time.monotonic()
                self.ipucu_bas = random.randrange(len(IPUCLARI))
                self.kamera.kayit = b
            return
        if self.bilgi and time.monotonic() - self.kayit_bas >= self.sure.value():
            self.kaydi_bitir()

    def kaydi_bitir(self):
        self.saat.stop()
        if self.kamera is not None:
            self.kamera.kayit = None
        bitti = self.bilgi is not None
        self.bilgi = self.bekleyen = None
        self.geri_sayim = 0
        self.kayit_btn.setText("●  Kaydı başlat  (Boşluk)")
        self._form_kilit(False)
        if bitti:
            self._yaz(f"Kayıt bitti · {self.bu_kayit} kare kaydedildi ve otomatik etiketlendi. "
                      f"Kontrol için '2 · Etiket kontrol' sekmesine geçin.", YESIL)
        self.ilerleme_guncelle()

    def _kaydedildi(self, ad, b, n):
        self.kayit.ekle(ad, b, n)
        self.kayit.kaydet()
        self.bu_kayit += 1
        self.ilerleme_guncelle()

    # --- içe aktarma
    def dosyadan_ekle(self):
        if self.bilgi or self.geri_sayim or self.aktarici is not None:
            return
        b = self._bilgi_olustur()
        if b is None:
            return
        uzanti = " ".join(f"*{u}" for u in sorted(GORSEL_UZANTI | VIDEO_UZANTI))
        yollar, _ = QFileDialog.getOpenFileNames(self, "Foto / video seç", str(Path.home()),
                                                 f"Foto ve video ({uzanti} {uzanti.upper()})")
        if not yollar:
            return
        self.bu_kayit = 0
        self.aktarici = IceAktar([Path(y) for y in yollar], b, self.model_yolu)
        self.aktarici.kaydedildi.connect(self._kaydedildi)
        self.aktarici.ilerleme.connect(lambda s: self._yaz(f"Ekleniyor · {s}", VURGU))
        self.aktarici.hata.connect(lambda s: self._yaz(s, KIRMIZI))
        self.aktarici.finished.connect(self._aktarma_bitti)
        self._form_kilit(True)
        self.kayit_btn.setEnabled(False)
        self.aktarici.start()

    def _aktarma_bitti(self):
        self.aktarici = None
        self.kayit_btn.setEnabled(True)
        self._form_kilit(False)
        self._yaz(f"Ekleme bitti · {self.bu_kayit} kare eklendi ve otomatik etiketlendi.", YESIL)
        self.ilerleme_guncelle()

    # --- önizleme
    def _goster(self, kare):
        img = bgr_qimage(kare)
        if self.aynala.isChecked():
            img = img.mirrored(True, False)
        pix = QPixmap.fromImage(img).scaled(self.onizleme.size(), Qt.KeepAspectRatio, Qt.FastTransformation)
        p = QPainter(pix)
        p.setRenderHint(QPainter.Antialiasing)
        if self.geri_sayim:
            p.fillRect(pix.rect(), QColor(0, 0, 0, 110))
            p.setPen(QColor(METIN))
            p.setFont(QFont(FONT, 96, QFont.Bold))
            p.drawText(pix.rect(), Qt.AlignCenter, str(self.geri_sayim))
            p.setFont(QFont(FONT, 18))
            b = self.bekleyen or {}
            durum = " + ".join(f"{k} · {DURUMLAR[k]['ad']}" for k in b.get("kombinasyonlar", []))
            p.drawText(pix.rect().adjusted(0, 0, 0, -40), Qt.AlignHCenter | Qt.AlignBottom,
                       f"Hazırlan  ·  {durum}  ·  yanlışsa Boşluk ile durdur")
        elif self.bilgi:
            gecen = time.monotonic() - self.kayit_bas
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 150))
            p.drawRoundedRect(QRectF(12, 12, 330, 40), 8, 8)
            p.setBrush(QColor(KIRMIZI))
            p.drawEllipse(QRectF(26, 24, 16, 16))
            p.setPen(QColor(METIN))
            p.setFont(QFont(FONT, 14, QFont.Bold))
            p.drawText(QRectF(52, 12, 290, 40), Qt.AlignVCenter,
                       f"KAYIT  {int(gecen)} / {self.sure.value()} sn  ·  {self.bu_kayit} kare")
            band = QRectF(0, pix.height() - 84, pix.width(), 84)
            p.fillRect(band, QColor(0, 0, 0, 170))
            if self.bilgi["kisi_sayisi"] == 0:
                p.setFont(QFont(FONT, 22, QFont.Bold))
                p.setPen(QColor(VURGU))
                p.drawText(band, Qt.AlignCenter, "Kadrajda kimse olmasın")
            else:
                poz = self.poz_sure.value()
                i = self.ipucu_bas + int(gecen // poz)
                kalan = poz - gecen % poz
                p.setFont(QFont(FONT, 22, QFont.Bold))
                p.setPen(QColor(VURGU))
                p.drawText(band.adjusted(0, 6, 0, -34), Qt.AlignCenter, IPUCLARI[i % len(IPUCLARI)])
                if gecen + kalan < self.sure.value():  # kayıt bitmeden bir poz daha gelecekse
                    p.setFont(QFont(FONT, 13))
                    p.setPen(QColor(SOLUK))
                    p.drawText(band.adjusted(0, 46, 0, -10), Qt.AlignCenter,
                               f"Sıradaki: {IPUCLARI[(i + 1) % len(IPUCLARI)]}  ·  {int(kalan) + 1} sn")
                # poz süresi çubuğu
                p.fillRect(QRectF(0, band.top(), pix.width() * (1 - kalan / poz), 4), QColor(VURGU))
        p.end()
        self.onizleme.setPixmap(pix)

    # --- ilerleme
    def ilerleme_guncelle(self):
        durum, kisi, toplam, kontrol = self.kayit.sayim()
        for satir, (kod, d) in enumerate(DURUMLAR.items()):
            say, ok = durum[kod]
            renk = QColor(YESIL if say >= d["hedef"] else METIN if say else SOLUK)
            for sutun, metin in enumerate([kod, d["ad"], f"{say} / {d['hedef']}", str(ok)]):
                it = QTableWidgetItem(metin)
                it.setForeground(renk if sutun != 3 else QColor(YESIL if ok and ok == say else SOLUK))
                if sutun >= 2:
                    it.setTextAlignment(Qt.AlignCenter)
                self.tablo.setItem(satir, sutun, it)
        kisili = kisi[1] + kisi[2]
        oran = (lambda x: f"%{round(100 * x / kisili)}" if kisili else "–")
        self.ozet.setText(
            f"<b style='font-size:18px; color:{VURGU}'>{toplam}</b> / {TOPLAM_HEDEF} kare &nbsp;·&nbsp; "
            f"kontrol edilen <b>{kontrol}</b><br>"
            f"<span style='color:{SOLUK}'>1 kişi {kisi[1]} ({oran(kisi[1])}, hedef %65) · "
            f"2 kişi {kisi[2]} ({oran(kisi[2])}, hedef %35) · boş {kisi[0]}</span>")

    def paketle(self):
        dosyalar = sorted(RESIM.glob("*.jpg"))
        if not dosyalar:
            QMessageBox.information(self, "Paketle", "Henüz kare yok.")
            return
        yol = KOK / "data" / f"kendi_v5_paket_{time.strftime('%Y%m%d_%H%M')}.zip"
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            with zipfile.ZipFile(yol, "w", zipfile.ZIP_DEFLATED) as z:
                for p in dosyalar:
                    z.write(p, f"kendi_v5/images/{p.name}", compress_type=zipfile.ZIP_STORED)
                    e = ETIKET / f"{p.stem}.txt"
                    if e.exists():
                        z.write(e, f"kendi_v5/labels/{e.name}")
                for e in (KAYIT_DOSYA, VERI / "classes.txt"):
                    if e.exists():
                        z.write(e, f"kendi_v5/{e.name}")
        finally:
            QApplication.restoreOverrideCursor()
        _, _, toplam, kontrol = self.kayit.sayim()
        uyari = f"\n\nDikkat: {toplam - kontrol} kare henüz kontrol edilmedi." if kontrol < toplam else ""
        QMessageBox.information(self, "Paketlendi",
                                f"{len(dosyalar)} kare paketlendi (videolar hariç):\n{yol}{uyari}")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(yol.parent)))


# ---------------------------------------------------------------- 2 · etiket kontrol

class Tuval(QWidget):
    """Kare ve kutuları gösterir. Sürükle: yeni kutu · tıkla: seç · köşeden sürükle: boyutlandır · sağ tık: sil."""
    degisti = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.ClickFocus)
        self.setMinimumSize(640, 400)
        self.pix = None
        self.kutular = []  # [sınıf, x1, y1, x2, y2] (resim pikseli)
        self.secili = -1
        self.aktif = "helmet"
        self.gizli = False
        self.kirli = False
        self.gecmis = []
        self._is = None
        self._once = None

    def yukle(self, pix, kutular):
        self.pix, self.kutular = pix, kutular
        self.secili, self.gecmis, self.kirli, self._is = -1, [], False, None
        self.update()
        self.degisti.emit()

    def _donusum(self):
        iw, ih = self.pix.width(), self.pix.height()
        s = min(self.width() / iw, self.height() / ih)
        return s, (self.width() - iw * s) / 2, (self.height() - ih * s) / 2

    def _resme(self, p):
        s, ox, oy = self._donusum()
        return (min(max((p.x() - ox) / s, 0), self.pix.width()), min(max((p.y() - oy) / s, 0), self.pix.height()))

    def _ekrana(self, x1, y1, x2, y2):
        s, ox, oy = self._donusum()
        return QRectF(ox + min(x1, x2) * s, oy + min(y1, y2) * s, abs(x2 - x1) * s, abs(y2 - y1) * s)

    def _kutu_bul(self, x, y):
        """Noktadaki kutular küçükten büyüğe; seçili olan da oradaysa bir sonrakine geçer (iç içe kutular için)."""
        aday = sorted((abs((k[3] - k[1]) * (k[4] - k[2])), i) for i, k in enumerate(self.kutular)
                      if min(k[1], k[3]) <= x <= max(k[1], k[3]) and min(k[2], k[4]) <= y <= max(k[2], k[4]))
        sira = [i for _, i in aday]
        if not sira:
            return -1
        return sira[(sira.index(self.secili) + 1) % len(sira)] if self.secili in sira else sira[0]

    def _kose_bul(self, pos):
        if self.secili < 0:
            return -1
        r = self._ekrana(*self.kutular[self.secili][1:])
        for i, c in enumerate([r.topLeft(), r.topRight(), r.bottomRight(), r.bottomLeft()]):
            if abs(c.x() - pos.x()) <= 9 and abs(c.y() - pos.y()) <= 9:
                return i
        return -1

    def _gecmise(self, durum=None):
        self.gecmis.append(copy.deepcopy(self.kutular) if durum is None else durum)
        del self.gecmis[:-100]

    def _degisti(self):
        self.kirli = True
        self.update()
        self.degisti.emit()

    def mousePressEvent(self, e):
        if self.pix is None or self.gizli:
            return
        x, y = self._resme(e.pos())
        if e.button() == Qt.RightButton:
            aday = [i for i, k in enumerate(self.kutular) if k[1] <= x <= k[3] and k[2] <= y <= k[4]]
            if aday:
                i = min(aday, key=lambda j: (self.kutular[j][3] - self.kutular[j][1]) * (self.kutular[j][4] - self.kutular[j][2]))
                self._gecmise()
                del self.kutular[i]
                self.secili = -1
                self._degisti()
            return
        if e.button() != Qt.LeftButton:
            return
        kose = self._kose_bul(e.pos())
        if kose >= 0:
            self._once = copy.deepcopy(self.kutular)
            self._is = ("boyut", kose)
        else:
            self._is = ("ciz", x, y, x, y)

    def mouseMoveEvent(self, e):
        if self.pix is None:
            return
        if self._is is None:
            kose = self._kose_bul(e.pos())
            self.setCursor(Qt.SizeFDiagCursor if kose in (0, 2) else Qt.SizeBDiagCursor if kose in (1, 3)
                           else Qt.CrossCursor)
            return
        x, y = self._resme(e.pos())
        if self._is[0] == "ciz":
            self._is = ("ciz", self._is[1], self._is[2], x, y)
        else:
            k, kose = self.kutular[self.secili], self._is[1]
            k[1 if kose in (0, 3) else 3] = x
            k[2 if kose in (0, 1) else 4] = y
        self.update()

    def mouseReleaseEvent(self, e):
        if self._is is None or e.button() != Qt.LeftButton:
            return
        tur, self._is = self._is, None
        if tur[0] == "ciz":
            _, x0, y0, x1, y1 = tur
            s, _, _ = self._donusum()
            if abs(x1 - x0) * s < 6 and abs(y1 - y0) * s < 6:  # tıklama: kutu seç
                self.secili = self._kutu_bul(x1, y1)
                self.update()
                self.degisti.emit()
                return
            if abs(x1 - x0) * s < 6 or abs(y1 - y0) * s < 6:  # resim dışına çizilip kenara ezilen kutu
                self.update()
                return
            self._gecmise()
            self.kutular.append([self.aktif, min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)])
            self.secili = len(self.kutular) - 1
            self._degisti()
        else:
            k = self.kutular[self.secili]
            k[1], k[3] = sorted((k[1], k[3]))
            k[2], k[4] = sorted((k[2], k[4]))
            if self._once != self.kutular:
                self._gecmise(self._once)
                self._degisti()
            else:
                self.update()

    def sinif_ata(self, ad):
        self.aktif = ad
        if 0 <= self.secili < len(self.kutular) and self.kutular[self.secili][0] != ad:
            self._gecmise()
            self.kutular[self.secili][0] = ad
            self._degisti()
        else:
            self.degisti.emit()

    def sil(self):
        if 0 <= self.secili < len(self.kutular):
            self._gecmise()
            del self.kutular[self.secili]
            self.secili = -1
            self._degisti()

    def geri_al(self):
        if self.gecmis:
            self.kutular = self.gecmis.pop()
            self.secili = -1
            self._degisti()

    def gizle_goster(self):
        self.gizli = not self.gizli
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(ZEMIN))
        if self.pix is None:
            p.setPen(QColor(SOLUK))
            p.drawText(self.rect(), Qt.AlignCenter, "Soldaki listeden bir kare seçin")
            return
        s, ox, oy = self._donusum()
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(QRectF(ox, oy, self.pix.width() * s, self.pix.height() * s), self.pix, QRectF(self.pix.rect()))
        if self.gizli:
            p.setPen(QColor(TURUNCU))
            p.drawText(self.rect().adjusted(10, 10, -10, -10), Qt.AlignTop | Qt.AlignRight, "Kutular gizli (H)")
            return
        p.setFont(QFont(FONT, 10, QFont.Bold))
        fm = p.fontMetrics()
        for i, k in enumerate(self.kutular):
            r = self._ekrana(*k[1:])
            renk = QColor(SINIF_RENK[k[0]])
            if i == self.secili:
                dolgu = QColor(renk)
                dolgu.setAlpha(60)
                p.fillRect(r, dolgu)
            p.setPen(QPen(renk, 3 if i == self.secili else 2))
            p.setBrush(Qt.NoBrush)
            p.drawRect(r)
            metin = SINIF_AD[k[0]]
            tw, th = fm.horizontalAdvance(metin) + 10, fm.height() + 2
            ty = r.top() - th if r.top() - th >= oy else r.top()
            p.fillRect(QRectF(r.left(), ty, tw, th), renk)
            p.setPen(QColor(ZEMIN))
            p.drawText(QRectF(r.left(), ty, tw, th), Qt.AlignCenter, metin)
            if i == self.secili:
                for c in (r.topLeft(), r.topRight(), r.bottomRight(), r.bottomLeft()):
                    p.fillRect(QRectF(c.x() - 5, c.y() - 5, 10, 10), renk)
        if self._is and self._is[0] == "ciz":
            p.setPen(QPen(QColor(SINIF_RENK[self.aktif]), 2, Qt.DashLine))
            p.drawRect(self._ekrana(*self._is[1:]))


class KontrolSekmesi(QWidget):
    def __init__(self, kayit):
        super().__init__()
        self.kayit = kayit
        self.mevcut = None
        self.boyut = (1, 1)

        ana = QHBoxLayout(self)
        ana.setContentsMargins(14, 14, 14, 14)
        ana.setSpacing(14)

        # sol: liste
        sol = QVBoxLayout()
        a = arayuz_oku()
        self._ilk_secim = a.get("son")
        self._yenile_bekliyor = False
        self._kapali = set(a.get("kapali", []))  # kapatılmış gruplar ("gruplama:anahtar")
        self._dosya_ogeleri = []
        secim = QHBoxLayout()
        self.filtre = QComboBox()
        self.filtre.addItems(["Hepsi", "Kontrol edilmemiş", "Kontrol edilmiş"])
        self.filtre.setCurrentIndex(a.get("filtre", 0) if a.get("filtre") in (0, 1, 2) else 0)
        self.grupla = QComboBox()
        self.grupla.addItems(GRUPLAMA)
        self.grupla.setToolTip("Sınıfa göre: içinde o sınıftan kutu olan kareler · Videoya göre: her kayıt ayrı")
        self.grupla.setCurrentIndex(GRUPLAMA.index(a["grupla_ad"]) if a.get("grupla_ad") in GRUPLAMA else 0)
        secim.addWidget(self.filtre, 1)
        secim.addWidget(self.grupla, 1)
        sol.addLayout(secim)
        self.arama = QLineEdit()
        self.arama.setPlaceholderText("Süz: eralp, k04, 0032 …")
        sol.addWidget(self.arama)
        self.liste = QTreeWidget()
        self.liste.setHeaderHidden(True)
        self.liste.setFocusPolicy(Qt.NoFocus)
        self.liste.setMinimumWidth(320)
        self.liste.setIndentation(14)
        self.liste.currentItemChanged.connect(self._liste_secildi)
        self.liste.itemClicked.connect(self._grup_tiklandi)
        self.liste.itemExpanded.connect(lambda it: self._grup_ac_kapa(it, True))
        self.liste.itemCollapsed.connect(lambda it: self._grup_ac_kapa(it, False))
        sol.addWidget(self.liste, 1)
        ack = QHBoxLayout()
        for metin, acik in (("Hepsini aç", True), ("Hepsini kapat", False)):
            b = QPushButton(metin)
            b.setStyleSheet("padding:4px 8px; font-size:12px;")
            b.clicked.connect(lambda _, acik=acik: self._hepsini_ac_kapa(acik))
            ack.addWidget(b)
        sol.addLayout(ack)
        self.filtre.currentIndexChanged.connect(lambda _: self.yenile())
        self.grupla.currentIndexChanged.connect(lambda _: self.yenile())
        self.arama.textChanged.connect(lambda _: self.yenile())
        self.sayac = QLabel()
        self.sayac.setStyleSheet(f"color:{SOLUK};")
        sol.addWidget(self.sayac)
        self.kutu_ozet = QLabel()
        self.kutu_ozet.setWordWrap(True)
        self.kutu_ozet.setStyleSheet(f"color:{SOLUK}; font-size:12px;")
        sol.addWidget(self.kutu_ozet)
        ana.addLayout(sol, 0)

        # orta: tuval
        self.tuval = Tuval()
        self.tuval.degisti.connect(self._panel_guncelle)
        ana.addWidget(self.tuval, 1)

        # sağ: panel
        sag = QVBoxLayout()
        sag.setSpacing(12)
        sk, sv = kart("Sınıf · seçili kutu / yeni kutu")
        self.sinif_grup = QButtonGroup(self)
        self.sinif_btn = {}
        for i, ad in enumerate(TUS_SIRASI, 1):
            b = QPushButton(f"{i}   {SINIF_AD[ad]}")
            b.setCheckable(True)
            b.setStyleSheet(f"QPushButton {{ border-left:6px solid {SINIF_RENK[ad]}; text-align:left; }}"
                            f"QPushButton:checked {{ background:{SINIF_RENK[ad]}; color:{ZEMIN}; font-weight:700; }}")
            b.clicked.connect(lambda _, ad=ad: self.tuval.sinif_ata(ad))
            self.sinif_grup.addButton(b)
            self.sinif_btn[ad] = b
            sv.addWidget(b)
        sil = QPushButton("Seçili kutuyu sil  (Del)")
        sil.clicked.connect(self.tuval.sil)
        sv.addWidget(sil)
        sag.addWidget(sk)

        kk, kv = kart("Bu kare")
        self.dosya_yazi = QLabel()
        self.dosya_yazi.setWordWrap(True)
        self.dosya_yazi.setStyleSheet(f"color:{SOLUK}; font-size:12px;")
        kv.addWidget(self.dosya_yazi)
        # bu karedeki kutuların sınıf sınıf sayısı: kaç Kişi kutusu varsa o kadar kişi, kaç Kask kutusu varsa o kadar kask
        self.sayim_yazi = QLabel()
        self.sayim_yazi.setTextFormat(Qt.RichText)
        kv.addWidget(self.sayim_yazi)
        self.meta_yazi = QLabel()
        self.meta_yazi.setWordWrap(True)
        self.meta_yazi.setStyleSheet(f"color:{SOLUK}; font-size:12px;")
        kv.addWidget(self.meta_yazi)
        self.uyari = QLabel()
        self.uyari.setWordWrap(True)
        self.uyari.setTextFormat(Qt.RichText)
        kv.addWidget(self.uyari)
        self.kontrol_kutu = QCheckBox("Kontrol edildi")
        self.kontrol_kutu.clicked.connect(self._kontrol_degisti)
        kv.addWidget(self.kontrol_kutu)
        onay = QPushButton("✓  Doğru, sonraki  (Enter)")
        onay.setObjectName("buyuk")
        onay.clicked.connect(self.onayla_sonraki)
        kv.addWidget(onay)
        kare_sil = QPushButton("Kareyi sil (bulanık / işe yaramaz)")
        kare_sil.clicked.connect(self.kareyi_sil)
        kv.addWidget(kare_sil)
        sag.addWidget(kk)

        yk, yv = kart("Nasıl")
        yardim = QLabel(
            "<b>Sürükle</b>: yeni kutu (seçili sınıfla)<br><b>Tıkla</b>: kutu seç · tekrar tıkla: alttakine geç<br>"
            "<b>Köşeden sürükle</b>: boyutlandır<br><b>Sağ tık</b>: kutuyu sil<br>"
            "<b>1–6</b> sınıf · <b>Del</b> sil · <b>Ctrl+Z</b> geri al<br><b>H</b> kutuları gizle · "
            "<b>← →</b> önceki / sonraki<br><br>"
            f"<span style='color:{TURUNCU}'>Görünen <b>her el</b> kutulanır (Eldiven / Çıplak el).<br>"
            "Şapka kask değil · FFP2/kumaş maske etiketlenmez · turuncu tişört yelek değil · "
            "yarım görünen kişi de Kişi.</span>")
        yardim.setWordWrap(True)
        yardim.setTextFormat(Qt.RichText)
        yardim.setStyleSheet("font-size:13px;")
        yv.addWidget(yardim)
        sag.addWidget(yk)
        sag.addStretch()
        sag_w = QWidget()
        sag_w.setLayout(sag)
        kaydir = QScrollArea()
        kaydir.setWidget(sag_w)
        kaydir.setWidgetResizable(True)
        kaydir.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        kaydir.setFrameShape(QFrame.NoFrame)
        kaydir.setFixedWidth(336)
        ana.addWidget(kaydir)

        def kisa(tus, f):
            s = QShortcut(QKeySequence(tus), self)
            s.setContext(Qt.WidgetWithChildrenShortcut)
            s.activated.connect(f)

        for i, ad in enumerate(TUS_SIRASI, 1):
            kisa(str(i), lambda ad=ad: self.tuval.sinif_ata(ad))
        for tus in ("Delete", "Backspace"):
            kisa(tus, self.tuval.sil)
        kisa("Ctrl+Z", self.tuval.geri_al)
        kisa("H", self.tuval.gizle_goster)
        for tus in ("Return", "Enter"):
            kisa(tus, self.onayla_sonraki)
        for tus in ("Right", "D"):
            kisa(tus, lambda: self.git(1))
        for tus in ("Left", "A"):
            kisa(tus, lambda: self.git(-1))

    # --- liste (gruplu)
    def _sinif_modu(self):
        return self.grupla.currentText() == GRUPLAMA[0]

    def _gruplar(self, b, siniflar):
        if self._sinif_modu():
            return sorted(siniflar, key=TUS_SIRASI.index) or ["?"]
        return [b.get("kaynak") or "?"]

    def _grup_adi(self, g):
        if g == "?":
            return "Kutusuz kareler" if self._sinif_modu() else "Kaynağı bilinmeyen"
        return SINIF_AD.get(g, g) if self._sinif_modu() else g

    def _grup_sirasi(self, g):
        if self._sinif_modu():
            return (TUS_SIRASI.index(g) if g in TUS_SIRASI else 99, g)
        return (g == "?", g)

    def _anahtar(self, g):
        return f"{self.grupla.currentText()}:{g}"

    @staticmethod
    def _oge_yaz(it):
        ok = bool(it.data(0, Qt.UserRole + 2))
        it.setText(0, ("✓  " if ok else "·  ") + it.data(0, Qt.UserRole))
        it.setForeground(0, QColor(YESIL if ok else METIN))

    def _grup_yaz(self, ust):
        n = ust.childCount()
        ok = sum(bool(ust.child(i).data(0, Qt.UserRole + 2)) for i in range(n))
        ust.setText(0, f"{self._grup_adi(ust.data(0, Qt.UserRole + 1))}   ·   {ok}/{n} ✓")
        ust.setForeground(0, QColor(YESIL if ok == n else VURGU))
        f = ust.font(0)
        f.setBold(True)
        ust.setFont(0, f)

    def yenile(self, sec=None):
        """Listeyi baştan kurar; sec (ya da açık kare, ya da son oturumda kalınan kare) seçili gelir."""
        self.kaydet()
        f, q = self.filtre.currentIndex(), self.arama.text().strip().lower()
        hedef_ad = sec or self.mevcut or self._ilk_secim
        self._ilk_secim = None
        sinif_modu = self._sinif_modu()
        toplam_kutu = {ad: 0 for ad in SINIFLAR}  # kontrol edilmiş karelerdeki kutular
        gruplar = {}
        toplam = ok_say = 0
        for p in sorted(RESIM.glob("*.jpg")):
            b = self.kayit.bilgi(p.name)
            ok = bool(b.get("kontrol"))
            toplam += 1
            ok_say += ok
            if ok:
                for c, *_ in etiket_oku(ETIKET / f"{p.stem}.txt"):
                    if 0 <= c < len(SINIFLAR):
                        toplam_kutu[SINIFLAR[c]] += 1
            if p.name != hedef_ad and ((f == 1 and ok) or (f == 2 and not ok) or (q and q not in p.name.lower())):
                continue
            etiket = [SINIFLAR[c] for c, *_ in etiket_oku(ETIKET / f"{p.stem}.txt") if 0 <= c < len(SINIFLAR)]
            siniflar = set(etiket) if sinif_modu else set()
            for g in self._gruplar(b, siniflar):
                gruplar.setdefault(g, []).append((p.name, ok))
        self.liste.blockSignals(True)
        self.liste.clear()
        self._dosya_ogeleri = []
        hedef = None
        for g in sorted(gruplar, key=self._grup_sirasi):
            ust = QTreeWidgetItem(self.liste)
            ust.setData(0, Qt.UserRole + 1, g)
            ust.setFlags(Qt.ItemIsEnabled)
            for ad, ok in gruplar[g]:
                it = QTreeWidgetItem(ust)
                it.setData(0, Qt.UserRole, ad)
                it.setData(0, Qt.UserRole + 2, ok)
                self._oge_yaz(it)
                self._dosya_ogeleri.append(it)
                if ad == hedef_ad and hedef is None:
                    hedef = it
            self._grup_yaz(ust)
            ust.setExpanded(self._anahtar(g) not in self._kapali)
        self.liste.blockSignals(False)
        self.sayac.setText(f"Listede {len({it.data(0, Qt.UserRole) for it in self._dosya_ogeleri})} kare · "
                           f"kontrol edilen {ok_say} / {toplam}")
        self.kutu_ozet.setText("Kontrol edilenlerde: " + " · ".join(
            f"{SINIF_AD[ad]} {toplam_kutu[ad]}" for ad in ["human"] + [a for a in TUS_SIRASI if a != "human"]))
        arayuz_yaz(filtre=f, grupla_ad=self.grupla.currentText())
        if not self._dosya_ogeleri:
            self.mevcut = None
            self.tuval.yukle(None, [])
            return
        self._sec(hedef or self._dosya_ogeleri[0])

    def _sec(self, it):
        if not it.parent().isExpanded():
            it.parent().setExpanded(True)
        self.liste.setCurrentItem(it)
        self.liste.scrollToItem(it)
        self._ac(it.data(0, Qt.UserRole))

    def _liste_secildi(self, it, _onceki):
        if it is not None and it.data(0, Qt.UserRole):
            self._ac(it.data(0, Qt.UserRole))

    def _grup_tiklandi(self, it, _sutun):
        if it.parent() is None:
            it.setExpanded(not it.isExpanded())

    def _grup_ac_kapa(self, it, acik):
        if it.parent() is None:
            (self._kapali.discard if acik else self._kapali.add)(self._anahtar(it.data(0, Qt.UserRole + 1)))
            arayuz_yaz(kapali=sorted(self._kapali))

    def _hepsini_ac_kapa(self, acik):
        for i in range(self.liste.topLevelItemCount()):
            self.liste.topLevelItem(i).setExpanded(acik)

    def _kontrol_isaretle(self, ad, ok):
        for it in self._dosya_ogeleri:
            if it.data(0, Qt.UserRole) == ad:
                it.setData(0, Qt.UserRole + 2, ok)
                self._oge_yaz(it)
                self._grup_yaz(it.parent())
        _, _, toplam, kontrol = self.kayit.sayim()
        self.sayac.setText(self.sayac.text().split(" · ")[0] + f" · kontrol edilen {kontrol} / {toplam}")

    def _ac(self, dosya):
        if dosya == self.mevcut and self.tuval.pix is not None:
            return
        self.kaydet()
        self.mevcut = dosya
        if dosya is None:
            self.tuval.yukle(None, [])
            return
        arayuz_yaz(son=dosya)
        pix = QPixmap(str(RESIM / dosya))
        if pix.isNull():
            self.tuval.yukle(None, [])
            return
        w, h = pix.width(), pix.height()
        self.boyut = (w, h)
        kutular = [[SINIFLAR[c], (x - bw / 2) * w, (y - bh / 2) * h, (x + bw / 2) * w, (y + bh / 2) * h]
                   for c, x, y, bw, bh in etiket_oku(ETIKET / f"{Path(dosya).stem}.txt") if 0 <= c < len(SINIFLAR)]
        self.tuval.yukle(pix, kutular)

    def kaydet(self):
        if self.mevcut is None or not self.tuval.kirli:
            return
        w, h = self.boyut
        satirlar = []
        for ad, x1, y1, x2, y2 in self.tuval.kutular:
            x1, x2 = sorted((min(max(x1, 0), w), min(max(x2, 0), w)))
            y1, y2 = sorted((min(max(y1, 0), h), min(max(y2, 0), h)))
            if x2 - x1 >= 2 and y2 - y1 >= 2:
                satirlar.append((SINIFLAR.index(ad), (x1 + x2) / 2 / w, (y1 + y2) / 2 / h, (x2 - x1) / w, (y2 - y1) / h))
        yol = ETIKET / f"{Path(self.mevcut).stem}.txt"
        eski = {c for c, *_ in etiket_oku(yol)}
        etiket_yaz(yol, satirlar)
        self.tuval.kirli = False
        # Sınıf kümesi değiştiyse (ör. kask kutusu silindi) kare sol listede doğru gruba taşınsın
        if self._sinif_modu() and eski != {s[0] for s in satirlar} and not self._yenile_bekliyor:
            self._yenile_bekliyor = True
            QTimer.singleShot(0, self._gecikmeli_yenile)

    def _gecikmeli_yenile(self):
        self._yenile_bekliyor = False
        self.yenile()

    def _kayit_girdisi(self):
        return self.kayit.v.setdefault(self.mevcut, self.kayit.bilgi(self.mevcut))

    def git(self, adim):
        """Listede (gruplar arasında da) önceki/sonraki kareye geçer; geçebildiyse True."""
        it = self.liste.currentItem()
        i = next((j for j, o in enumerate(self._dosya_ogeleri) if o is it), -1)
        j = i + adim
        if 0 <= j < len(self._dosya_ogeleri):
            self._sec(self._dosya_ogeleri[j])
            return True
        return False

    def onayla_sonraki(self):
        if self.mevcut is None:
            return
        self.kaydet()
        self._kayit_girdisi()["kontrol"] = True
        self.kayit.kaydet()
        self._kontrol_isaretle(self.mevcut, True)
        if not self.git(1):
            self._panel_guncelle()
            self.sayac.setText(self.sayac.text() + " · listenin sonu")

    def _kontrol_degisti(self, durum):
        if self.mevcut is None:
            return
        self._kayit_girdisi()["kontrol"] = bool(durum)
        self.kayit.kaydet()
        self._kontrol_isaretle(self.mevcut, bool(durum))

    def kareyi_sil(self):
        if self.mevcut is None:
            return
        if QMessageBox.question(self, "Kareyi sil", f"{self.mevcut} ve etiketi silinsin mi?") != QMessageBox.Yes:
            return
        (RESIM / self.mevcut).unlink(missing_ok=True)
        (ETIKET / f"{Path(self.mevcut).stem}.txt").unlink(missing_ok=True)
        self.kayit.v.pop(self.mevcut, None)
        self.kayit.kaydet()
        adlar = [o.data(0, Qt.UserRole) for o in self._dosya_ogeleri]
        i = adlar.index(self.mevcut) if self.mevcut in adlar else 0
        sonraki = next((a for a in adlar[i + 1:] + adlar[:i][::-1] if a != self.mevcut), None)
        self.tuval.kirli = False
        self.mevcut = None
        self.yenile(sec=sonraki)

    def _panel_guncelle(self):
        t = self.tuval
        if 0 <= t.secili < len(t.kutular):
            self.sinif_btn[t.kutular[t.secili][0]].setChecked(True)
        else:
            self.sinif_btn[t.aktif].setChecked(True)
        if self.mevcut is None:
            self.dosya_yazi.setText("Kare yok")
            self.sayim_yazi.clear()
            self.meta_yazi.clear()
            self.uyari.clear()
            return
        b = self.kayit.bilgi(self.mevcut)
        self.dosya_yazi.setText(self.mevcut)
        self.meta_yazi.setText(f"Kaynak: {b.get('kaynak') or '–'}")
        self.kontrol_kutu.setChecked(bool(b.get("kontrol")))
        say = {ad: sum(k[0] == ad for k in t.kutular) for ad in SINIFLAR}
        self.sayim_yazi.setText("<table cellspacing='0' cellpadding='2'>" + "".join(
            f"<tr><td><span style='color:{SINIF_RENK[ad]}'>■</span>&nbsp;{SINIF_AD[ad]}</td>"
            f"<td align='right' style='color:{METIN if say[ad] else GRI}; padding-left:18px'><b>{say[ad]}</b></td></tr>"
            for ad in ["human"] + [a for a in TUS_SIRASI if a != "human"]) + "</table>")
        uyarilar = []
        for ad in SINIFLAR:  # aynı sınıftan üst üste binen kutular (v4 aynı kişiye 2-3 Kişi kutusu koyabiliyor)
            kutular = [k[1:] for k in t.kutular if k[0] == ad]
            if any(kesisim_orani(a, c) > 0.6 for i, a in enumerate(kutular) for c in kutular[i + 1:]):
                uyarilar.append(f"Üst üste binen iki {SINIF_AD[ad]} kutusu var; biri fazla olabilir")
        kisi, el = say["human"], say["gloves"] + say["no_gloves"]
        if kisi:
            if el == 0:
                uyarilar.append("El kutusu yok; görünen el varsa kutula")
            elif el > 2 * kisi:
                uyarilar.append(f"{el} el kutusu var, {kisi} kişi için fazla")
            for ad in ("helmet", "vest", "mask"):
                if say[ad] > kisi:
                    uyarilar.append(f"{say[ad]} {SINIF_AD[ad]} kutusu var, Kişi kutusu {kisi}")
        elif t.kutular:
            uyarilar.append("Kişi kutusu yok; karede kişi görünüyorsa kutula")
        self.uyari.setText("<br>".join(f"<span style='color:{TURUNCU}'>⚠ {u}</span>" for u in uyarilar))


# ---------------------------------------------------------------- pencere

def stil():
    return f"""
    QWidget {{ background:{ZEMIN}; color:{METIN}; font-family:'{FONT}'; font-size:14px; }}
    QLabel, QCheckBox {{ background:transparent; }}
    QTabWidget::pane {{ border:0; }}
    QTabBar::tab {{ background:{KART}; color:{SOLUK}; padding:10px 26px; border:1px solid {CIZGI}; border-bottom:0;
                    border-top-left-radius:8px; border-top-right-radius:8px; margin-right:4px; font-weight:600; }}
    QTabBar::tab:selected {{ background:{KART2}; color:{METIN}; border-color:{VURGU}; }}
    QTabBar::tab:disabled {{ color:{GRI}; }}
    QFrame#kart {{ background:{KART}; border:1px solid {CIZGI}; border-radius:10px; }}
    QCheckBox::indicator {{ width:16px; height:16px; border:1px solid {SOLUK}; border-radius:4px; background:{KART2}; }}
    QCheckBox::indicator:checked {{ background:{YESIL}; border-color:{YESIL}; }}
    QLabel#baslik {{ color:{SOLUK}; font-size:12px; letter-spacing:2px; font-weight:600; }}
    QPushButton {{ background:{KART2}; border:1px solid {CIZGI}; border-radius:8px; padding:8px 14px; }}
    QPushButton:hover {{ border-color:{VURGU}; }}
    QPushButton:checked {{ background:{VURGU}; color:{ZEMIN}; }}
    QPushButton:disabled {{ color:{GRI}; }}
    QPushButton#buyuk {{ background:{VURGU}; color:{ZEMIN}; font-size:16px; font-weight:700; padding:12px; border:0; }}
    QPushButton#buyuk:disabled {{ background:{KART2}; color:{GRI}; }}
    QScrollArea {{ border:0; }}
    QComboBox, QLineEdit, QSpinBox {{ background:{KART2}; border:1px solid {CIZGI}; border-radius:6px; padding:5px 8px; }}
    QComboBox:disabled, QSpinBox:disabled {{ color:{GRI}; }}
    QComboBox QAbstractItemView {{ background:{KART2}; selection-background-color:{VURGU}; selection-color:{ZEMIN}; }}
    QTreeWidget, QTableWidget {{ background:{KART}; border:1px solid {CIZGI}; border-radius:8px; }}
    QTreeWidget::item {{ padding:3px; }}
    QTreeWidget::item:selected, QTableWidget::item:selected {{ background:{KART2}; color:{VURGU}; }}
    QHeaderView::section {{ background:{KART2}; color:{SOLUK}; border:0; padding:6px; }}
    QTableWidget {{ gridline-color:{CIZGI}; }}
    """


class Pencere(QMainWindow):
    def __init__(self, args):
        super().__init__()
        self.setWindowTitle("KKD v5 · Veri toplama ve etiket kontrol")
        for d in (RESIM, ETIKET, VIDEO):
            d.mkdir(parents=True, exist_ok=True)
        (VERI / "classes.txt").write_text("\n".join(SINIFLAR) + "\n")
        model = Path(args.model) if args.model else next((m for m in MODEL_ADAYLARI if m.exists()), None)
        self.kayit = Kayit()
        self.cekim = CekimSekmesi(self.kayit, args, model)
        self.kontrol = KontrolSekmesi(self.kayit)
        self.sekmeler = QTabWidget()
        self.sekmeler.addTab(self.cekim, "1 · Çekim")
        self.sekmeler.addTab(self.kontrol, "2 · Etiket kontrol")
        self.sekmeler.currentChanged.connect(self._sekme)
        self.cekim.kayit_durumu.connect(lambda kilit: self.sekmeler.setTabEnabled(1, not kilit))
        self.setCentralWidget(self.sekmeler)
        if model is None:
            self.cekim._yaz("Model bulunamadı (modeller/*.pt). Kareler etiketsiz kaydedilecek.", TURUNCU)
        if arayuz_oku().get("sekme") == 1:  # en son etiket kontroldeysen oradan aç
            self.sekmeler.setCurrentIndex(1)
        else:
            self.cekim.kamera_ac()

    def _sekme(self, i):
        arayuz_yaz(sekme=i)
        if i == 0:
            self.kontrol.kaydet()
            self.cekim.ilerleme_guncelle()
            self.cekim.kamera_ac()
        else:
            self.cekim.kamera_kapat()  # etiketlerken kamera ve GPU boşta kalsın
            self.kontrol.yenile()

    def closeEvent(self, e):
        self.kontrol.kaydet()
        self.cekim.kamera_kapat()
        if self.cekim.aktarici is not None:
            self.cekim.aktarici._dur = True
            self.cekim.aktarici.wait(5000)
        super().closeEvent(e)


def main():
    ap = argparse.ArgumentParser(description="KKD v5 veri toplama ve etiket kontrol aracı")
    ap.add_argument("--kaynak", help="kamera no ya da deneme için video dosyası (varsayılan: harici kamera)")
    ap.add_argument("--model", help="ön etiket modeli (varsayılan: v4)")
    ap.add_argument("--mekan", help="varsayılan mekân adı, ör. lab")
    ap.add_argument("--kisi", help="varsayılan kişi adı, ör. eralp")
    args = ap.parse_args()

    app = QApplication(sys.argv)
    for f in (UYG / "fontlar").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))
    app.setStyleSheet(stil())
    p = Pencere(args)
    p.resize(1500, 900)
    p.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
