# KKD tespit arayüzü (PyQt5)
# - Kişi bazlı kontrol: her kişinin ekipmanı kendi kutusuna göre değerlendirilir (kask başta, yelek gövdede, eldiven elde).
# - İhlal kaydı: ihlal anının fotoğrafı kayitlar/ihlaller/ altına, kaydı kayitlar/ihlaller.db (SQLite) içine yazılır.
# - Giriş kapısı modu: kameraya en yakın kişi için büyük "GEÇEBİLİRSİNİZ / GİRİŞ YOK" ekranı.
# - Ayarlar kalıcı: kayitlar/ayarlar.json. Ayarlar sağ üstteki "Superadmin" düğmesinden değiştirilir.
# - İhlalde "bip bip bip" uyarısı. uygulama/sesler/ihlal.wav varsa bip yerine o çalınır.
# Kullanım:
#   .venv/bin/python uygulama/kkd_arayuz.py
#   .venv/bin/python uygulama/kkd_arayuz.py --kaynak video.mp4 --zorunlu kask,yelek --otomatik
#   .venv/bin/python uygulama/kkd_arayuz.py --yonetici-sifre 1234
# Tuşlar: F11 tam ekran, Boşluk başlat/durdur, Esc tam ekrandan çık

import argparse
import csv
import json
import math
import os
import shutil
import sqlite3
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path

# PyQt5 cv2'den önce yüklenmeli; opencv-python kendi Qt eklenti yolunu ortam değişkenine yazıp çakışma yaratabiliyor
from PyQt5.QtCore import QObject, QRectF, Qt, QThread, QTimer, QUrl, pyqtSignal
from PyQt5.QtGui import (QColor, QDesktopServices, QFont, QFontDatabase, QFontMetrics, QImage, QPainter,
                         QPainterPath, QPen)
from PyQt5.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
                             QDoubleSpinBox, QFileDialog, QFormLayout, QFrame, QGridLayout, QHBoxLayout,
                             QHeaderView, QInputDialog, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                             QMainWindow, QMessageBox, QPushButton, QSizePolicy, QSpinBox, QStackedWidget,
                             QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

import cv2  # noqa: E402

os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)

KOK = Path(__file__).resolve().parent.parent
UYG = Path(__file__).resolve().parent
KAYIT = KOK / "kayitlar"
AYAR_DOSYA = KAYIT / "ayarlar.json"
IHLAL_DB = KAYIT / "ihlaller.db"
IHLAL_KLASOR = KAYIT / "ihlaller"
OZEL_SES = UYG / "sesler" / "ihlal.wav"
MODEL_ADAYLARI = [KOK / "modeller" / "kkd_yolo26s_yakin_eldiven_v5.pt",
                  KOK / "modeller" / "kkd_yolo26s_yakin_eldiven_v4.pt",
                  KOK / "modeller" / "kkd_yolo26s_yakin_eldiven_v3.pt",
                  KOK / "modeller" / "kkd_yolo26s_yakin_eldiven.pt"]
GORSEL_UZANTI = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

# Renk paleti
ZEMIN, KART, KART2, CIZGI = "#0b1016", "#131b24", "#1a2430", "#243241"
METIN, SOLUK = "#e7eef5", "#8597a8"
YESIL, KIRMIZI, TURUNCU, MAVI, GRI, VURGU = "#22c55e", "#ef4444", "#f59e0b", "#3b82f6", "#64748b", "#22d3ee"
FONT = "Chakra Petch"

# Sınıf (model.names) -> Türkçe ad, kutu rengi, varsayılan güven eşiği (v4 test F1-max; kişi/eldiven yanlış alarm için yukarı çekildi)
SINIF_BILGI = {
    "helmet": ("Kask", "#facc15", 0.41),
    "vest": ("Yelek", "#fb923c", 0.48),
    "gloves": ("Eldiven", "#c084fc", 0.40),
    "mask": ("Maske", "#38bdf8", 0.45),
    "no_gloves": ("Çıplak el", "#ef4444", 0.40),
    "human": ("Kişi", "#94a3b8", 0.50),
}
TUM_SINIFLAR = ["helmet", "vest", "gloves", "mask", "no_gloves", "human"]
EKIPMAN = ["helmet", "vest", "gloves", "mask"]           # zorunlu seçilebilen / panelde gösterilen
KISI_SINIFLARI = ["helmet", "vest", "gloves", "mask", "no_gloves"]  # kişiye atanan sınıflar

VARSAYILAN_AYAR = {
    "model": "", "kaynak": "0", "cihaz": "otomatik", "aynala": True, "zorunlu": ["helmet", "vest", "gloves", "mask"],
    "ses": True, "kapi_modu": False, "ihlal_kaydet": True, "ihlal_bekleme": 15,
    "esikler": {s: SINIF_BILGI[s][2] for s in TUM_SINIFLAR}, "n_var": 3, "m_yok": 8, "min_kisi_alan": 0.02,
}


def goreli(yol):
    """Yolu proje köküne göre kısaltır; kök dışındaysa olduğu gibi döndürür."""
    try:
        return str(Path(yol).relative_to(KOK))
    except ValueError:
        return str(yol)


def tr_ad(sinif):
    return SINIF_BILGI.get(sinif, (sinif, None, None))[0]


def stil():
    return f"""
QWidget {{ background:{ZEMIN}; color:{METIN}; font-family:'{FONT}','Lato','Noto Sans',sans-serif; font-size:15px; }}
QFrame#kart {{ background:{KART}; border:1px solid {CIZGI}; border-radius:12px; }}
QLabel {{ background:transparent; }}
QLabel#baslik {{ font-size:24px; font-weight:700; letter-spacing:1px; }}
QLabel#altbaslik {{ color:{SOLUK}; font-size:13px; }}
QLabel#bolum {{ color:{SOLUK}; font-size:12px; font-weight:600; letter-spacing:3px; }}
QLabel#rozet {{ color:{SOLUK}; border:1px solid {CIZGI}; border-radius:8px; padding:5px 10px; font-size:13px; }}
QPushButton {{ background:{KART2}; border:1px solid {CIZGI}; border-radius:9px; padding:9px 16px; font-weight:600; }}
QPushButton:hover {{ background:#223040; border-color:#33475b; }}
QPushButton:disabled {{ color:{SOLUK}; }}
QPushButton#ana {{ background:{VURGU}; color:#04222a; border:none; font-size:17px; font-weight:700;
                   padding:14px; letter-spacing:2px; }}
QPushButton#ana:hover {{ background:#67e8f9; }}
QPushButton#ana[calisiyor="true"] {{ background:#2a3a4b; color:{METIN}; }}
QPushButton#admin {{ background:transparent; border:1px solid {CIZGI}; color:{SOLUK}; padding:7px 14px; letter-spacing:1px; }}
QPushButton#admin:hover {{ color:{METIN}; border-color:{VURGU}; }}
QListWidget {{ background:transparent; border:none; outline:none; }}
QListWidget::item {{ padding:6px 2px; border-bottom:1px solid {CIZGI}; }}
QDialog {{ background:{KART}; }}
QTabWidget::pane {{ background:{KART}; border:1px solid {CIZGI}; border-radius:10px; top:-1px; }}
QTabBar::tab {{ background:transparent; color:{SOLUK}; padding:9px 20px; border:none; min-width:90px; }}
QTabBar::tab:selected {{ color:{METIN}; border-bottom:2px solid {VURGU}; }}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{ background:{ZEMIN}; border:1px solid {CIZGI}; border-radius:8px; padding:6px 8px; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border-color:{VURGU}; }}
QComboBox QAbstractItemView {{ background:{KART2}; selection-background-color:{MAVI}; }}
QTableWidget {{ background:{ZEMIN}; border:1px solid {CIZGI}; border-radius:8px; gridline-color:{CIZGI}; }}
QHeaderView::section {{ background:{KART2}; color:{SOLUK}; border:none; padding:6px; }}
QCheckBox::indicator {{ width:18px; height:18px; }}
QToolTip {{ background:{KART2}; color:{METIN}; border:1px solid {CIZGI}; }}
"""


# ---------------------------------------------------------------- ayarlar / kayıt / ses
def ayar_yukle():
    a = json.loads(json.dumps(VARSAYILAN_AYAR))
    if AYAR_DOSYA.exists():
        try:
            kayitli = json.loads(AYAR_DOSYA.read_text())
            for k, v in kayitli.items():
                if k == "esikler" and isinstance(v, dict):
                    a["esikler"].update({s: float(x) for s, x in v.items() if s in a["esikler"]})
                elif k in a:
                    a[k] = v
        except Exception:
            pass
    if not a["model"] or not Path(a["model"]).exists():
        a["model"] = str(next((p for p in MODEL_ADAYLARI if p.exists()), MODEL_ADAYLARI[-1]))
    return a


def ayar_kaydet(a):
    KAYIT.mkdir(exist_ok=True)
    AYAR_DOSYA.write_text(json.dumps(a, ensure_ascii=False, indent=2))


class IhlalKaydi:
    """İhlalleri SQLite'a, fotoğraflarını tarihli klasöre yazar."""

    def __init__(self):
        KAYIT.mkdir(exist_ok=True)
        self.db = sqlite3.connect(str(IHLAL_DB))
        self.db.execute("CREATE TABLE IF NOT EXISTS ihlal (id INTEGER PRIMARY KEY, zaman TEXT, kisi INTEGER,"
                        " eksik TEXT, foto TEXT)")
        self.db.commit()

    def ekle(self, kisi, eksik, goruntu):
        an = time.localtime()
        klasor = IHLAL_KLASOR / time.strftime("%Y-%m-%d", an)
        klasor.mkdir(parents=True, exist_ok=True)
        foto = klasor / f"{time.strftime('%H%M%S', an)}_{int(time.time() * 1000) % 1000:03d}_kisi{kisi}.jpg"
        goruntu.save(str(foto), "JPG", 90)
        self.db.execute("INSERT INTO ihlal (zaman, kisi, eksik, foto) VALUES (?,?,?,?)",
                        (time.strftime("%Y-%m-%d %H:%M:%S", an), kisi, ", ".join(eksik), goreli(foto)))
        self.db.commit()

    def son(self, n=300):
        return self.db.execute("SELECT zaman, kisi, eksik, foto FROM ihlal ORDER BY id DESC LIMIT ?", (n,)).fetchall()

    def bugun(self):
        return self.db.execute("SELECT COUNT(*) FROM ihlal WHERE zaman LIKE ?",
                               (time.strftime("%Y-%m-%d") + "%",)).fetchone()[0]

    def csv_yaz(self, yol):
        with open(yol, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["zaman", "kisi", "eksik", "foto"])
            w.writerows(self.db.execute("SELECT zaman, kisi, eksik, foto FROM ihlal ORDER BY id"))


class Uyarici:
    """İhlal sesi: uygulama/sesler/ihlal.wav varsa onu, yoksa üretilmiş 'bip bip bip' sesini çalar."""

    def __init__(self):
        self.bip = KAYIT / "bip.wav"
        if not self.bip.exists():
            KAYIT.mkdir(exist_ok=True)
            hz, oran = 1760, 44100
            ornek = []
            for _ in range(3):
                ornek += [int(12000 * math.sin(2 * math.pi * hz * i / oran) * min(1, (int(0.13 * oran) - i) / 400))
                          for i in range(int(0.13 * oran))]
                ornek += [0] * int(0.09 * oran)
            with wave.open(str(self.bip), "w") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(oran)
                w.writeframes(b"".join(struct.pack("<h", s) for s in ornek))
        self.oynatici = next((shutil.which(p) for p in ("pw-play", "paplay", "aplay") if shutil.which(p)), None)
        self.son = 0.0

    def cal(self):
        if time.time() - self.son < 1.5:  # üst üste çalmasın
            return
        self.son = time.time()
        dosya = OZEL_SES if OZEL_SES.exists() else self.bip
        if self.oynatici:
            try:
                subprocess.Popen([self.oynatici, str(dosya)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
            except OSError:
                pass
        for i in range(3):
            QTimer.singleShot(i * 220, QApplication.beep)


# ---------------------------------------------------------------- kişi takibi
def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    i = ix * iy
    u = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i
    return i / u if u > 0 else 0.0


class Kararlilastirici:
    """Titreşme önleyici: bir sınıf N ardışık karede görülünce 'var', M ardışık karede görülmeyince 'yok' olur."""

    def __init__(self, n_var=3, m_yok=8):
        self.n_var, self.m_yok = n_var, m_yok
        self.gor, self.kayip, self.durum = {}, {}, {}

    def guncelle(self, bulunan, siniflar):
        for s in siniflar:
            if s in bulunan:
                self.gor[s] = self.gor.get(s, 0) + 1; self.kayip[s] = 0
                if not self.durum.get(s) and self.gor[s] >= self.n_var:
                    self.durum[s] = True
            else:
                self.kayip[s] = self.kayip.get(s, 0) + 1; self.gor[s] = 0
                if self.durum.get(s) and self.kayip[s] >= self.m_yok:
                    self.durum[s] = False


class Iz:
    def __init__(self, no, kutu, n_var, m_yok):
        self.no, self.kutu = no, kutu
        self.yas, self.kayip = 1, 0
        self.aktif = self.ihlal = False
        self.eksik, self.ekipman = [], set()
        self.k = Kararlilastirici(n_var, m_yok)
        self.sanal = False
        self.son_kayit = 0.0


class KisiTakipci:
    """Kişi kutularını kareler arasında IoU ile eşler; ekipmanı kişilere atar; kişi başına ihlal durumunu tutar."""

    def __init__(self, n_var, m_yok):
        self.n_var, self.m_yok = n_var, m_yok
        self.sifirla()

    def sifirla(self):
        self.izler = []

    @staticmethod
    def _ata(kutu, sinif, izler):
        x1, y1, x2, y2 = kutu
        alan = max(1, (x2 - x1) * (y2 - y1))
        cy = (y1 + y2) / 2
        en_iyi, skor = None, 0.0
        for iz in izler:
            a1, b1, a2, b2 = iz.kutu
            w, h = a2 - a1, b2 - b1
            gen = (a1 - 0.15 * w, b1 - 0.2 * h, a2 + 0.15 * w, b2 + 0.05 * h)
            ix = max(0, min(x2, gen[2]) - max(x1, gen[0])); iy = max(0, min(y2, gen[3]) - max(y1, gen[1]))
            oran = ix * iy / alan
            goreli = (cy - b1) / max(h, 1)
            if not iz.sanal:
                if sinif == "helmet" and goreli > 0.45:
                    continue
                if sinif == "mask" and goreli > 0.55:
                    continue
                if sinif == "vest" and not -0.05 <= goreli <= 0.9:
                    continue
            if oran > skor:
                en_iyi, skor = iz, oran
        if en_iyi is not None and (skor >= 0.5 or (len(izler) == 1 and skor >= 0.2)):
            return en_iyi
        return None

    def guncelle(self, tespitler, zorunlu):
        """Olayları [(tur, iz)] döndürür: geldi, ayrildi, ihlal, duzeldi."""
        olaylar = []
        kisiler = [b for ad, _, b in tespitler if ad == "human"]
        ekip = [(ad, b) for ad, _, b in tespitler if ad in KISI_SINIFLARI]
        sanal = False
        if not kisiler and ekip:
            # Yakın çekimde kişi kutusu çıkmayabilir: ekipman / el görülüyorsa kadrajda bir kişi vardır
            xs = [v for _, b in ekip for v in (b[0], b[2])]; ys = [v for _, b in ekip for v in (b[1], b[3])]
            kisiler, sanal = [(min(xs), min(ys), max(xs), max(ys))], True

        # Eşleme (açgözlü IoU)
        eslesen = {}
        if sanal and self.izler:
            eslesen[0] = max(self.izler, key=lambda z: z.yas)
        else:
            adaylar = sorted(((iou(k, z.kutu), i, z) for i, k in enumerate(kisiler) for z in self.izler),
                             key=lambda t: -t[0])
            kullanilan = set()
            for o, i, z in adaylar:
                if o < 0.25:
                    break
                if i in eslesen or id(z) in kullanilan:
                    continue
                eslesen[i] = z; kullanilan.add(id(z))
        for i, k in enumerate(kisiler):
            if i in eslesen:
                z = eslesen[i]
                z.kutu = k if sanal != z.sanal else tuple(0.6 * a + 0.4 * b for a, b in zip(k, z.kutu))
                z.yas += 1; z.kayip = 0; z.sanal = sanal
            else:
                # Kadrajdaki kişilere boştaki en küçük numara verilir (çıkan kişinin numarası yeniden kullanılır)
                dolu = {x.no for x in self.izler}
                no = next(i for i in range(1, len(dolu) + 2) if i not in dolu)
                z = Iz(no, k, self.n_var, self.m_yok); z.sanal = sanal
                self.izler.append(z); eslesen[i] = z
        gorulen = set(id(z) for z in eslesen.values())
        for z in list(self.izler):
            if id(z) not in gorulen:
                z.kayip += 1
                if z.kayip >= self.m_yok:
                    self.izler.remove(z)
                    if z.aktif:
                        olaylar.append(("ayrildi", z))

        # Ekipmanı kişilere ata
        guncel = list(eslesen.values())
        bulunan = {id(z): set() for z in guncel}
        for ad, b in ekip:
            z = self._ata(b, ad, guncel)
            if z is not None:
                bulunan[id(z)].add(ad)
        for z in guncel:
            z.k.n_var, z.k.m_yok = self.n_var, self.m_yok
            z.k.guncelle(bulunan[id(z)], KISI_SINIFLARI)
            if not z.aktif and z.yas >= self.n_var:
                z.aktif = True
                olaylar.append(("geldi", z))
            if z.aktif and z.yas >= self.n_var + 2:
                d = z.k.durum
                eksik = [s for s in zorunlu if not d.get(s)]
                if "gloves" in zorunlu and d.get("no_gloves") and "gloves" not in eksik:
                    eksik.append("gloves")
                z.eksik = eksik
                z.ekipman = {s for s in KISI_SINIFLARI if d.get(s)}
                yeni = bool(eksik)
                if yeni != z.ihlal:
                    z.ihlal = yeni
                    olaylar.append(("ihlal" if yeni else "duzeldi", z))
        return olaylar

    def aktifler(self):
        return [z for z in self.izler if z.aktif]


# ---------------------------------------------------------------- çizim
def cizim_yap(p, ox, oy, o, tespitler, kisiler, olcek=1.0):
    """Kutuları ve etiketleri p (QPainter) üzerine çizer. kisiler: [(kutu, etiket, renk, sanal)]."""
    f = QFont(FONT, max(9, int(11 * olcek)), QFont.DemiBold)
    p.setFont(f)
    fm = QFontMetrics(f)

    def etiket_ciz(r, metin, renk, alta=False):
        ew, eh = fm.horizontalAdvance(metin) + 14, fm.height() + 6
        if alta:
            ey = r.bottom() - eh - 4
        else:
            ey = r.top() - eh - 2 if r.top() - eh - 2 > oy else r.top() + 2
        er = QRectF(r.left(), ey, ew, eh)
        p.setPen(Qt.NoPen); p.setBrush(QColor(renk)); p.drawRoundedRect(er, 4, 4)
        p.setPen(QColor("#0b0f14")); p.drawText(er, Qt.AlignCenter, metin)

    for kutu, metin, renk, sanal in kisiler:
        if sanal:
            continue
        x1, y1, x2, y2 = kutu
        r = QRectF(ox + x1 * o, oy + y1 * o, (x2 - x1) * o, (y2 - y1) * o)
        p.setPen(QPen(QColor(renk), 3 * olcek, Qt.DashLine)); p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r, 8, 8)
        etiket_ciz(r, metin, renk, alta=True)
    for sinif, skor, (x1, y1, x2, y2) in tespitler:
        if sinif == "human":
            continue
        renk = SINIF_BILGI.get(sinif, (None, "#22c55e"))[1]
        r = QRectF(ox + x1 * o, oy + y1 * o, (x2 - x1) * o, (y2 - y1) * o)
        p.setPen(QPen(QColor(renk), 2.5 * olcek)); p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r, 5, 5)
        etiket_ciz(r, f"{tr_ad(sinif)}  {skor:.0%}", renk)


def bgr_qimage(kare):
    rgb = cv2.cvtColor(kare, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]
    return QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888).copy()


# ---------------------------------------------------------------- tespit iş parçacığı
class TespitIscisi(QObject):
    kare_hazir = pyqtSignal(object, object, float)   # kare (BGR), [(sinif, skor, (x1,y1,x2,y2))], fps
    model_hazir = pyqtSignal(object, str)             # model.names, kullanılan cihaz
    hata = pyqtSignal(str)
    bitti = pyqtSignal()

    def __init__(self, ayar):
        super().__init__()
        self.model_yolu, self.kaynak = ayar["model"], str(ayar["kaynak"])
        self.cihaz_tercih, self.aynala = ayar["cihaz"], ayar["aynala"]
        self.esikler = dict(ayar["esikler"])
        self.min_kisi_alan = ayar.get("min_kisi_alan", 0.02)
        self.son_ham = None
        self._dur = False

    def esikleri_ayarla(self, esikler):
        self.esikler = dict(esikler)

    def durdur(self):
        self._dur = True

    def _cihaz(self):
        import torch
        if self.cihaz_tercih == "cpu" or not torch.cuda.is_available():
            return "cpu"
        if self.cihaz_tercih == "cuda":
            return "cuda"
        # Otomatik: GPU'da yeterli boş bellek yoksa (ör. eğitim çalışıyorsa) CPU'ya geç
        try:
            bos, _ = torch.cuda.mem_get_info()
            return "cuda" if bos > 1.5e9 else "cpu"
        except Exception:
            return "cpu"

    def _tespit(self, model, kare):
        taban = min(self.esikler.values()) if self.esikler else 0.25
        r = model.predict(kare, conf=taban, iou=0.45, imgsz=640, device=self.cihaz, verbose=False)[0]
        h, w = kare.shape[:2]
        self.son_ham = (r.names, r.boxes.cls.tolist(), r.boxes.xywhn.tolist())  # veri toplama için
        sonuc = []
        for c, s, b in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.round().int().cpu().numpy()):
            ad = r.names[int(c)]
            if s < self.esikler.get(ad, 0.4):
                continue
            kutu = tuple(int(v) for v in b)
            # Çok küçük "kişi" kutuları çoğunlukla yanlış tespit
            if ad == "human" and (kutu[2] - kutu[0]) * (kutu[3] - kutu[1]) < self.min_kisi_alan * w * h:
                continue
            sonuc.append((ad, float(s), kutu))
        # Aynı ele hem eldiven hem çıplak el düştüyse güveni yüksek olan kalır
        eller = sorted((t for t in sonuc if t[0] in ("gloves", "no_gloves")), key=lambda t: -t[1])
        atilan = set()
        for i, a in enumerate(eller):
            if id(a) in atilan:
                continue
            for b in eller[i + 1:]:
                if b[0] != a[0] and iou(a[2], b[2]) > 0.4:
                    atilan.add(id(b))
        return [t for t in sonuc if id(t) not in atilan]

    def calistir(self):
        try:
            from ultralytics import YOLO
            self.cihaz = self._cihaz()
            model = YOLO(str(self.model_yolu))
            self.model_hazir.emit(dict(model.names), self.cihaz)
        except Exception as e:
            self.hata.emit(f"Model yüklenemedi: {e}")
            self.bitti.emit()
            return
        k = self.kaynak
        try:
            if Path(k).suffix.lower() in GORSEL_UZANTI:
                kare = cv2.imread(k)
                if kare is None:
                    raise RuntimeError(f"Görsel okunamadı: {k}")
                tespit = self._tespit(model, kare)
                while not self._dur:
                    self.kare_hazir.emit(kare, tespit, 0.0)
                    time.sleep(0.1)
                return
            kamera = k.isdigit()
            cap = cv2.VideoCapture(int(k) if kamera else k)
            if not cap.isOpened():
                raise RuntimeError(f"Kaynak açılamadı: {k}")
            if kamera:
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            fps, onceki = 0.0, time.time()
            while not self._dur:
                ok, kare = cap.read()
                if not ok:
                    break
                if kamera and self.aynala:
                    kare = cv2.flip(kare, 1)
                tespit = self._tespit(model, kare)
                simdi = time.time()
                fps = 0.9 * fps + 0.1 / max(simdi - onceki, 1e-6)
                onceki = simdi
                self.kare_hazir.emit(kare, tespit, fps)
            cap.release()
        except Exception as e:
            self.hata.emit(str(e))
        finally:
            self.bitti.emit()


# ---------------------------------------------------------------- görüntü alanı
class GoruntuAlani(QWidget):
    def __init__(self):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(640, 400)
        self.img, self.tespitler, self.kisiler = None, [], []
        self.cerceve = None           # kapı modunda kenar rengi
        self.bildirim = None
        self.bildirim_zaman = QTimer(self, singleShot=True, timeout=self._bildirim_kapat)
        self.bos_metin = "KAMERA KAPALI"

    def kare_ayarla(self, img, tespitler, kisiler):
        self.img, self.tespitler, self.kisiler = img, tespitler, kisiler
        self.update()

    def temizle(self, metin=None):
        self.img, self.tespitler, self.kisiler = None, [], []
        if metin:
            self.bos_metin = metin
        self.update()

    def bildir(self, metin, renk, sure=2600):
        self.bildirim = (metin, renk)
        self.bildirim_zaman.start(sure)
        self.update()

    def _bildirim_kapat(self):
        self.bildirim = None
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing); p.setRenderHint(QPainter.SmoothPixmapTransform)
        alan = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        yol = QPainterPath(); yol.addRoundedRect(alan, 14, 14)
        p.save(); p.setClipPath(yol)
        p.fillRect(alan, QColor("#05090d"))
        if self.img is None:
            # boş ekran: ince ızgara + metin
            p.setPen(QPen(QColor("#0f1a24"), 1))
            for x in range(0, int(alan.width()), 40):
                p.drawLine(x, 0, x, int(alan.height()))
            for y in range(0, int(alan.height()), 40):
                p.drawLine(0, y, int(alan.width()), y)
            p.setPen(QColor(SOLUK)); p.setFont(QFont(FONT, 16, QFont.Medium))
            p.drawText(alan, Qt.AlignCenter, self.bos_metin)
        else:
            iw, ih = self.img.width(), self.img.height()
            o = min(alan.width() / iw, alan.height() / ih)
            ox, oy = alan.left() + (alan.width() - iw * o) / 2, alan.top() + (alan.height() - ih * o) / 2
            p.drawImage(QRectF(ox, oy, iw * o, ih * o), self.img)
            cizim_yap(p, ox, oy, o, self.tespitler, self.kisiler)
        if self.bildirim:
            metin, renk = self.bildirim
            f = QFont(FONT, 17, QFont.Bold); p.setFont(f)
            fm = QFontMetrics(f)
            bw, bh = fm.horizontalAdvance(metin) + 56, fm.height() + 22
            br = QRectF(alan.left() + (alan.width() - bw) / 2, alan.top() + 20, bw, bh)
            c = QColor(renk); c.setAlpha(238)
            p.setPen(Qt.NoPen); p.setBrush(c); p.drawRoundedRect(br, 10, 10)
            p.setPen(QColor("white")); p.drawText(br, Qt.AlignCenter, metin)
        p.restore()
        p.setPen(QPen(QColor(self.cerceve or CIZGI), 4 if self.cerceve else 1)); p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(alan, 14, 14)
        p.end()


# ---------------------------------------------------------------- panel parçaları
class EkipmanKarti(QFrame):
    def __init__(self, sinif):
        super().__init__()
        self.setObjectName("kart")
        self.nokta = QLabel(); self.nokta.setFixedSize(12, 12)
        self.ad = QLabel(tr_ad(sinif).upper()); self.ad.setStyleSheet("font-size:16px; font-weight:600; letter-spacing:2px;")
        self.durum = QLabel("—"); self.durum.setMinimumWidth(150)
        self.durum.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lay = QHBoxLayout(self); lay.setContentsMargins(16, 11, 16, 11); lay.setSpacing(12)
        lay.addWidget(self.nokta); lay.addWidget(self.ad, 1); lay.addWidget(self.durum)
        self.ayarla("—", GRI, vurgu=False)

    def ayarla(self, metin, renk, vurgu=True):
        self.nokta.setStyleSheet(f"background:{renk}; border-radius:6px;")
        self.durum.setText(metin)
        self.durum.setStyleSheet(f"color:{renk if vurgu else SOLUK}; font-weight:600; font-size:14px;")
        kenar = renk if vurgu else CIZGI
        self.setStyleSheet(f"QFrame#kart {{ background:{KART}; border:1px solid {kenar}; border-radius:12px; }}")


class YoneticiPenceresi(QDialog):
    def __init__(self, ana):
        super().__init__(ana)
        self.ana = ana
        a = ana.ayar
        self.setWindowTitle("Superadmin")
        self.setMinimumSize(640, 520)
        sekmeler = QTabWidget()

        # Genel
        g = QWidget(); gf = QFormLayout(g); gf.setSpacing(12); gf.setContentsMargins(18, 18, 18, 18)
        self.model_kutu = QComboBox()
        for p in sorted((KOK / "modeller").glob("*.pt"), reverse=True):
            self.model_kutu.addItem(p.name, str(p))
        i = self.model_kutu.findData(a["model"])
        if i < 0:
            self.model_kutu.addItem(Path(a["model"]).name, a["model"]); i = self.model_kutu.count() - 1
        self.model_kutu.setCurrentIndex(i)
        mb = QPushButton("Gözat…"); mb.clicked.connect(self._model_sec)
        mh = QHBoxLayout(); mh.addWidget(self.model_kutu, 1); mh.addWidget(mb)
        gf.addRow("Model", mh)
        self.kaynak_kutu = QLineEdit(str(a["kaynak"]))
        self.kaynak_kutu.setPlaceholderText("Kamera no (0, 1 …) veya dosya yolu")
        kb = QPushButton("Dosya…"); kb.clicked.connect(self._kaynak_sec)
        kh = QHBoxLayout(); kh.addWidget(self.kaynak_kutu, 1); kh.addWidget(kb)
        gf.addRow("Kaynak", kh)
        self.cihaz_kutu = QComboBox(); self.cihaz_kutu.addItems(["otomatik", "cuda", "cpu"])
        self.cihaz_kutu.setCurrentText(a["cihaz"])
        self.cihaz_kutu.setToolTip("otomatik: GPU'da yer varsa GPU, yoksa CPU")
        gf.addRow("Cihaz", self.cihaz_kutu)
        self.aynala = QCheckBox("Kamera görüntüsünü aynala (ayna gibi göster)"); self.aynala.setChecked(a["aynala"])
        gf.addRow("", self.aynala)
        zh = QHBoxLayout(); self.zorunlu = {}
        for s in EKIPMAN:
            cb = QCheckBox(tr_ad(s)); cb.setChecked(s in a["zorunlu"]); self.zorunlu[s] = cb; zh.addWidget(cb)
        zh.addStretch(1)
        gf.addRow("Zorunlu ekipman", zh)
        self.kapi = QCheckBox("Giriş kapısı modu (en yakın kişi için büyük geçiş ekranı)")
        self.kapi.setChecked(a["kapi_modu"])
        gf.addRow("", self.kapi)
        self.ses = QCheckBox("İhlalde sesli uyarı (bip bip bip)"); self.ses.setChecked(a["ses"])
        gf.addRow("", self.ses)
        sekmeler.addTab(g, "Genel")

        # Algılama
        al = QWidget(); af = QGridLayout(al); af.setHorizontalSpacing(16); af.setVerticalSpacing(10)
        af.setContentsMargins(18, 18, 18, 18)
        af.addWidget(QLabel("Sınıf başına güven eşiği"), 0, 0, 1, 4)
        self.esik = {}
        for i, s in enumerate(TUM_SINIFLAR):
            sp = QDoubleSpinBox(decimals=2, minimum=0.05, maximum=0.95, singleStep=0.02)
            sp.setValue(a["esikler"][s]); self.esik[s] = sp
            af.addWidget(QLabel(tr_ad(s)), 1 + i // 2, (i % 2) * 2); af.addWidget(sp, 1 + i // 2, (i % 2) * 2 + 1)
        self.n_var = QSpinBox(minimum=1, maximum=30, value=a["n_var"])
        self.m_yok = QSpinBox(minimum=1, maximum=60, value=a["m_yok"])
        self.bekleme = QSpinBox(minimum=0, maximum=3600, value=a["ihlal_bekleme"], suffix=" sn")
        self.kaydet_kutu = QCheckBox("İhlalleri kaydet (fotoğraf + kayıt)"); self.kaydet_kutu.setChecked(a["ihlal_kaydet"])
        af.addWidget(QLabel("'Var' için ardışık kare"), 5, 0, 1, 3); af.addWidget(self.n_var, 5, 3)
        af.addWidget(QLabel("'Yok' için ardışık kare"), 6, 0, 1, 3); af.addWidget(self.m_yok, 6, 3)
        af.addWidget(QLabel("Aynı kişi için kayıt aralığı"), 7, 0, 1, 3); af.addWidget(self.bekleme, 7, 3)
        af.addWidget(self.kaydet_kutu, 8, 0, 1, 4)
        varsay = QPushButton("Varsayılan eşikler"); varsay.clicked.connect(self._varsayilan)
        af.addWidget(varsay, 9, 0, 1, 2)
        af.setRowStretch(10, 1)
        sekmeler.addTab(al, "Algılama")

        # İhlaller
        ih = QWidget(); il = QVBoxLayout(ih); il.setContentsMargins(14, 14, 14, 14)
        self.tablo = QTableWidget(0, 3)
        self.tablo.setHorizontalHeaderLabels(["Zaman", "Kişi", "Eksik"])
        self.tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.tablo.verticalHeader().setVisible(False)
        self.tablo.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tablo.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tablo.cellDoubleClicked.connect(self._foto_ac)
        self.ozet = QLabel(); self.ozet.setObjectName("altbaslik")
        ib = QHBoxLayout()
        for metin, fn in (("Yenile", self._tablo_doldur), ("Klasörü aç", self._klasor_ac), ("CSV dışa aktar", self._csv)):
            b = QPushButton(metin); b.clicked.connect(fn); ib.addWidget(b)
        ib.addStretch(1)
        il.addWidget(self.ozet); il.addWidget(self.tablo, 1); il.addLayout(ib)
        sekmeler.addTab(ih, "İhlaller")
        self._tablo_doldur()

        # Araçlar
        t = QWidget(); tl = QVBoxLayout(t); tl.setSpacing(10); tl.setContentsMargins(18, 18, 18, 18)
        ek = QPushButton("Ekran görüntüsü kaydet"); ek.clicked.connect(ana.ekran_kaydet)
        tm = QPushButton("Olay listesini temizle"); tm.clicked.connect(ana.olaylar.clear)
        ts = QPushButton("Sesi dene"); ts.clicked.connect(ana.uyarici.cal)
        vt = QPushButton("Bu kareyi veri toplama için kaydet  (K)"); vt.clicked.connect(ana.kare_topla)
        bilgi = QLabel(ana.bilgi_metni()); bilgi.setObjectName("altbaslik"); bilgi.setWordWrap(True)
        for w in (ek, tm, ts, vt):
            tl.addWidget(w)
        tl.addSpacing(8); tl.addWidget(bilgi); tl.addStretch(1)
        sekmeler.addTab(t, "Araçlar")

        dugmeler = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        dugmeler.button(QDialogButtonBox.Save).setText("Kaydet")
        dugmeler.button(QDialogButtonBox.Cancel).setText("Vazgeç")
        dugmeler.accepted.connect(self.accept); dugmeler.rejected.connect(self.reject)
        lay = QVBoxLayout(self); lay.setContentsMargins(16, 16, 16, 16)
        lay.addWidget(sekmeler); lay.addWidget(dugmeler)

    def _tablo_doldur(self):
        satirlar = self.ana.kayit.son()
        self.satirlar = satirlar
        self.tablo.setRowCount(len(satirlar))
        for r, (zaman, kisi, eksik, _) in enumerate(satirlar):
            for c, v in enumerate((zaman, f"Kişi {kisi}", eksik)):
                self.tablo.setItem(r, c, QTableWidgetItem(v))
        self.tablo.resizeColumnsToContents()
        self.tablo.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.ozet.setText(f"Bugün {self.ana.kayit.bugun()} ihlal · son {len(satirlar)} kayıt gösteriliyor · "
                          "fotoğrafı açmak için satıra çift tıklayın")

    def _foto_ac(self, r, _):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(KOK / self.satirlar[r][3]) if not Path(self.satirlar[r][3]).is_absolute() else self.satirlar[r][3]))

    def _klasor_ac(self):
        IHLAL_KLASOR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(IHLAL_KLASOR)))

    def _csv(self):
        yol, _ = QFileDialog.getSaveFileName(self, "CSV kaydet", str(KAYIT / "ihlaller.csv"), "CSV (*.csv)")
        if yol:
            self.ana.kayit.csv_yaz(yol)

    def _model_sec(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Model seç", str(KOK / "modeller"), "YOLO modeli (*.pt)")
        if yol:
            self.model_kutu.addItem(Path(yol).name, yol); self.model_kutu.setCurrentIndex(self.model_kutu.count() - 1)

    def _kaynak_sec(self):
        yol, _ = QFileDialog.getOpenFileName(self, "Video / fotoğraf seç", str(Path.home()),
                                             "Medya (*.mp4 *.avi *.mkv *.mov *.jpg *.jpeg *.png *.bmp *.webp)")
        if yol:
            self.kaynak_kutu.setText(yol)

    def _varsayilan(self):
        for s, sp in self.esik.items():
            sp.setValue(SINIF_BILGI[s][2])

    def ayarlar(self):
        return {"model": self.model_kutu.currentData(), "kaynak": self.kaynak_kutu.text().strip() or "0",
                "cihaz": self.cihaz_kutu.currentText(), "aynala": self.aynala.isChecked(),
                "zorunlu": [s for s, cb in self.zorunlu.items() if cb.isChecked()],
                "kapi_modu": self.kapi.isChecked(), "ses": self.ses.isChecked(),
                "ihlal_kaydet": self.kaydet_kutu.isChecked(), "ihlal_bekleme": self.bekleme.value(),
                "esikler": {s: sp.value() for s, sp in self.esik.items()},
                "n_var": self.n_var.value(), "m_yok": self.m_yok.value()}


# ---------------------------------------------------------------- ana pencere
class AnaPencere(QMainWindow):
    def __init__(self, ayar, yonetici_sifre=None):
        super().__init__()
        self.setWindowTitle("KKD Kontrol")
        self.resize(1460, 880)
        self.ayar = ayar
        self.yonetici_sifre = yonetici_sifre
        self.takip = KisiTakipci(ayar["n_var"], ayar["m_yok"])
        self.kayit = IhlalKaydi()
        self.uyarici = Uyarici()
        self.model_siniflari = set(SINIF_BILGI)
        self.iplik = self.isci = None
        self.fps, self.cihaz = 0.0, "-"
        self.son_kare = None
        self._yeniden_baslat = False

        # Üst bar
        baslik = QLabel("KKD KONTROL"); baslik.setObjectName("baslik")
        alt = QLabel("Kişisel koruyucu donanım izleme sistemi"); alt.setObjectName("altbaslik")
        bk = QVBoxLayout(); bk.setSpacing(0); bk.addWidget(baslik); bk.addWidget(alt)
        self.canli = QLabel("● BEKLEMEDE"); self.canli.setObjectName("rozet")
        self.bugun = QLabel(); self.bugun.setObjectName("rozet")
        self.saat = QLabel(); self.saat.setObjectName("rozet")
        admin = QPushButton("⚙  SUPERADMIN"); admin.setObjectName("admin"); admin.setCursor(Qt.PointingHandCursor)
        admin.clicked.connect(self.yonetici_ac)
        ust = QHBoxLayout(); ust.setSpacing(10); ust.addLayout(bk); ust.addStretch(1)
        for w in (self.canli, self.bugun, self.saat):
            ust.addWidget(w)
        ust.addSpacing(6); ust.addWidget(admin)

        self.goruntu = GoruntuAlani()

        # Sağ panel — normal mod
        self.durum_kart = QFrame(); self.durum_kart.setObjectName("kart")
        self.durum_baslik = QLabel(); self.durum_baslik.setWordWrap(True)
        self.durum_alt = QLabel(); self.durum_alt.setObjectName("altbaslik"); self.durum_alt.setWordWrap(True)
        dk = QVBoxLayout(self.durum_kart); dk.setContentsMargins(22, 18, 22, 18); dk.setSpacing(4)
        etk0 = QLabel("DURUM"); etk0.setObjectName("bolum")
        dk.addWidget(etk0); dk.addWidget(self.durum_baslik); dk.addWidget(self.durum_alt)
        etk = QLabel("EKİPMAN"); etk.setObjectName("bolum")
        self.kartlar = {s: EkipmanKarti(s) for s in EKIPMAN}
        oly = QLabel("SON OLAYLAR"); oly.setObjectName("bolum")
        self.olaylar = QListWidget(); self.olaylar.setFocusPolicy(Qt.NoFocus)
        olay_kart = QFrame(); olay_kart.setObjectName("kart")
        okl = QVBoxLayout(olay_kart); okl.setContentsMargins(12, 6, 12, 6); okl.addWidget(self.olaylar)
        normal = QWidget(); nl = QVBoxLayout(normal); nl.setContentsMargins(0, 0, 0, 0); nl.setSpacing(10)
        nl.addWidget(self.durum_kart); nl.addSpacing(4); nl.addWidget(etk)
        for s in EKIPMAN:
            nl.addWidget(self.kartlar[s])
        nl.addSpacing(4); nl.addWidget(oly); nl.addWidget(olay_kart, 1)

        # Sağ panel — kapı modu
        self.kapi_kart = QFrame(); self.kapi_kart.setObjectName("kart")
        self.kapi_ikon = QLabel(); self.kapi_ikon.setAlignment(Qt.AlignCenter)
        self.kapi_baslik = QLabel(); self.kapi_baslik.setAlignment(Qt.AlignCenter); self.kapi_baslik.setWordWrap(True)
        self.kapi_alt = QLabel(); self.kapi_alt.setAlignment(Qt.AlignCenter); self.kapi_alt.setWordWrap(True)
        kl = QVBoxLayout(self.kapi_kart); kl.setContentsMargins(24, 24, 24, 24)
        kl.addStretch(1); kl.addWidget(self.kapi_ikon); kl.addSpacing(10); kl.addWidget(self.kapi_baslik)
        kl.addWidget(self.kapi_alt); kl.addStretch(1)

        self.yigin = QStackedWidget(); self.yigin.addWidget(normal); self.yigin.addWidget(self.kapi_kart)
        self.baslat = QPushButton("▶  BAŞLAT"); self.baslat.setObjectName("ana")
        self.baslat.setCursor(Qt.PointingHandCursor); self.baslat.clicked.connect(self.baslat_durdur)
        sag = QVBoxLayout(); sag.setSpacing(10); sag.addWidget(self.yigin, 1); sag.addWidget(self.baslat)
        sag_w = QWidget(); sag_w.setLayout(sag); sag_w.setFixedWidth(400)

        govde = QHBoxLayout(); govde.setSpacing(18); govde.addWidget(self.goruntu, 1); govde.addWidget(sag_w)
        self.alt_bilgi = QLabel(); self.alt_bilgi.setObjectName("altbaslik")
        ana = QVBoxLayout(); ana.setContentsMargins(22, 16, 22, 12); ana.setSpacing(14)
        ana.addLayout(ust); ana.addLayout(govde, 1); ana.addWidget(self.alt_bilgi)
        merkez = QWidget(); merkez.setLayout(ana); self.setCentralWidget(merkez)

        self.saat_zaman = QTimer(self, timeout=self._saat); self.saat_zaman.start(1000); self._saat()
        self._mod_uygula()
        self._paneli_yenile(); self._alt_bilgi()

    # ---------- yardımcılar
    def _saat(self):
        self.saat.setText(time.strftime("%d.%m.%Y  %H:%M:%S"))
        self.bugun.setText(f"BUGÜN {self.kayit.bugun()} İHLAL")

    def bilgi_metni(self):
        return (f"Model: {Path(self.ayar['model']).name}\nKaynak: {self.ayar['kaynak']}\n"
                f"Cihaz: {self.ayar['cihaz']} (şu an: {self.cihaz})\nAyar dosyası: {goreli(AYAR_DOSYA)}\n"
                f"İhlal kayıtları: {goreli(IHLAL_KLASOR)}/\n"
                f"Özel ihlal sesi: {goreli(OZEL_SES)} {'(var)' if OZEL_SES.exists() else '(yok, bip kullanılıyor)'}")

    def _alt_bilgi(self):
        durum = (f"{self.fps:.1f} FPS · {self.cihaz.upper()}" if self.iplik and self.fps
                 else ("Çalışıyor" if self.iplik else "Durduruldu"))
        self.alt_bilgi.setText(f"{durum}   ·   Model: {Path(self.ayar['model']).name}   ·   "
                               f"Kaynak: {self.ayar['kaynak']}   ·   Zorunlu: "
                               f"{', '.join(tr_ad(s) for s in self.ayar['zorunlu']) or '—'}")

    def _olay(self, metin, renk, bildirim=True):
        oge = QListWidgetItem(f"{time.strftime('%H:%M:%S')}   {metin}")
        oge.setForeground(QColor(renk))
        self.olaylar.insertItem(0, oge)
        while self.olaylar.count() > 200:
            self.olaylar.takeItem(self.olaylar.count() - 1)
        if bildirim:
            self.goruntu.bildir(metin, renk)

    def _zorunlu(self):
        return [s for s in self.ayar["zorunlu"] if s in self.model_siniflari]

    def _mod_uygula(self):
        self.yigin.setCurrentIndex(1 if self.ayar["kapi_modu"] else 0)
        if not self.ayar["kapi_modu"]:
            self.goruntu.cerceve = None

    # ---------- superadmin
    def yonetici_ac(self):
        if self.yonetici_sifre:
            sifre, ok = QInputDialog.getText(self, "Superadmin", "Şifre:", QLineEdit.Password)
            if not ok:
                return
            if sifre != self.yonetici_sifre:
                QMessageBox.warning(self, "Superadmin", "Şifre yanlış.")
                return
        d = YoneticiPenceresi(self)
        if d.exec_() != QDialog.Accepted:
            return
        yeni = d.ayarlar()
        yeniden = any(yeni[k] != self.ayar[k] for k in ("model", "kaynak", "cihaz", "aynala"))
        self.ayar.update(yeni)
        ayar_kaydet(self.ayar)
        self.takip.n_var, self.takip.m_yok = yeni["n_var"], yeni["m_yok"]
        if self.isci is not None:
            self.isci.esikleri_ayarla(yeni["esikler"])
        self._mod_uygula(); self._paneli_yenile(); self._alt_bilgi()
        self._olay("Ayarlar kaydedildi", MAVI, bildirim=False)
        if yeniden and self.iplik is not None:
            self._yeniden_baslat = True
            self.isci.durdur()

    # ---------- çalıştırma
    def baslat_durdur(self):
        if self.iplik is not None:
            self._yeniden_baslat = False
            self.isci.durdur()
            self.baslat.setEnabled(False)
            return
        self.takip.sifirla()
        self.iplik = QThread()
        self.isci = TespitIscisi(self.ayar)
        self.isci.moveToThread(self.iplik)
        self.iplik.started.connect(self.isci.calistir)
        self.isci.kare_hazir.connect(self.kare_al)
        self.isci.model_hazir.connect(self.model_yuklendi)
        self.isci.hata.connect(lambda m: self._olay(m, KIRMIZI))
        self.isci.bitti.connect(self.iplik.quit)
        self.iplik.finished.connect(self._durdu)
        self.iplik.start()
        self._dugme(True)
        self.canli.setText("● YÜKLENİYOR"); self.canli.setStyleSheet(f"color:{TURUNCU};")
        self.goruntu.temizle("MODEL YÜKLENİYOR…")
        self._paneli_yenile(); self._alt_bilgi()

    def _dugme(self, calisiyor):
        self.baslat.setText("■  DURDUR" if calisiyor else "▶  BAŞLAT")
        self.baslat.setProperty("calisiyor", calisiyor)
        self.baslat.style().unpolish(self.baslat); self.baslat.style().polish(self.baslat)

    def _durdu(self):
        self.iplik.deleteLater(); self.isci.deleteLater()
        self.iplik = self.isci = None
        self.fps = 0.0
        self.baslat.setEnabled(True); self._dugme(False)
        self.canli.setText("● BEKLEMEDE"); self.canli.setStyleSheet("")
        self.takip.sifirla(); self.goruntu.cerceve = None
        self._paneli_yenile(); self._alt_bilgi()
        if self._yeniden_baslat:
            self._yeniden_baslat = False
            QTimer.singleShot(50, self.baslat_durdur)
        else:
            self.goruntu.temizle("KAMERA KAPALI")

    def model_yuklendi(self, isimler, cihaz):
        self.model_siniflari = set(isimler.values())
        self.cihaz = cihaz
        self.canli.setText("● CANLI"); self.canli.setStyleSheet(f"color:{KIRMIZI}; border-color:{KIRMIZI};")
        self._olay(f"Model hazır · {len(isimler)} sınıf · {cihaz.upper()}", MAVI, bildirim=False)
        self._paneli_yenile()

    def _kisi_cizimleri(self):
        cizim = []
        for z in self.takip.aktifler():
            if z.ihlal:
                renk, metin = KIRMIZI, f"KİŞİ {z.no} · " + ", ".join(tr_ad(s) for s in z.eksik) + " eksik"
            elif z.yas >= self.takip.n_var + 2:
                renk, metin = YESIL, f"KİŞİ {z.no} · Tam korumalı"
            else:
                renk, metin = GRI, f"KİŞİ {z.no}"
            cizim.append((z.kutu, metin, renk, z.sanal))
        return cizim

    def kare_al(self, kare, tespitler, fps):
        self.fps = fps
        self.son_kare = kare
        for tur, z in self.takip.guncelle(tespitler, self._zorunlu()):
            if tur == "geldi":
                self._olay(f"Kişi {z.no} algılandı", MAVI, bildirim=False)
            elif tur == "ayrildi":
                self._olay(f"Kişi {z.no} ayrıldı", GRI, bildirim=False)
            elif tur == "ihlal":
                eksik = ", ".join(tr_ad(s) for s in z.eksik)
                self._olay(f"Kişi {z.no}: {eksik} eksik", KIRMIZI)
                if self.ayar["ses"]:
                    self.uyarici.cal()
                self._ihlal_kaydet(z, kare, tespitler)
            elif tur == "duzeldi":
                self._olay(f"Kişi {z.no}: tam korumalı", YESIL)
        self.goruntu.kare_ayarla(bgr_qimage(kare), tespitler, self._kisi_cizimleri())
        self._paneli_yenile()
        self._alt_bilgi()

    def _ihlal_kaydet(self, z, kare, tespitler):
        if not self.ayar["ihlal_kaydet"] or time.time() - z.son_kayit < self.ayar["ihlal_bekleme"]:
            return
        z.son_kayit = time.time()
        img = bgr_qimage(kare)
        p = QPainter(img); p.setRenderHint(QPainter.Antialiasing)
        cizim_yap(p, 0, 0, 1.0, tespitler, self._kisi_cizimleri(), olcek=max(1.0, img.width() / 900))
        p.end()
        try:
            self.kayit.ekle(z.no, [tr_ad(s) for s in z.eksik], img)
        except Exception as e:
            self._olay(f"İhlal kaydedilemedi: {e}", KIRMIZI, bildirim=False)
        self._saat()

    def _paneli_yenile(self):
        aktif = [z for z in self.takip.aktifler()]
        degerli = [z for z in aktif if z.yas >= self.takip.n_var + 2]
        zorunlu = self._zorunlu()
        n = len(degerli)

        # Ekipman kartları
        for s, kart in self.kartlar.items():
            if s not in self.model_siniflari:
                kart.ayarla("Modelde yok", GRI, vurgu=False); continue
            if not n:
                kart.ayarla("Bekleniyor" if (s in zorunlu and self.iplik) else ("—" if s in zorunlu else "Zorunlu değil"), GRI, vurgu=False); continue
            takan = [z for z in degerli if s in z.ekipman and not (s == "gloves" and "no_gloves" in z.ekipman)]
            ciplak = s == "gloves" and any("no_gloves" in z.ekipman for z in degerli)
            sayi = f" {len(takan)}/{n}" if n > 1 else ""
            if len(takan) == n:
                kart.ayarla("Takılı" + sayi, YESIL)
            elif s in zorunlu:
                kart.ayarla(("Eksik · çıplak el" if ciplak else "Eksik") + sayi, KIRMIZI)
            else:
                kart.ayarla(("Zorunlu değil" if not takan else "Takılı") + sayi, GRI, vurgu=False)

        # Durum kartı
        ihlalli = [z for z in degerli if z.ihlal]
        if self.iplik is None:
            b, a_, renk = "Durduruldu", "İzlemeyi başlatmak için BAŞLAT'a basın", GRI
        elif not aktif:
            b, a_, renk = "Kişi bekleniyor", "Kameranın görüş alanına girin", GRI
        elif not degerli:
            b, a_, renk = "Kontrol ediliyor…", "Lütfen kameraya bakın", MAVI
        elif ihlalli:
            eksik = []
            for z in ihlalli:
                eksik += [s for s in z.eksik if s not in eksik]
            b = ", ".join(tr_ad(s) for s in eksik) + " eksik"
            if n > 1:
                a_ = "  ·  ".join(f"Kişi {z.no}: " + ", ".join(tr_ad(s) for s in z.eksik) for z in ihlalli[:3])
                if len(ihlalli) > 3:
                    a_ += f"  ·  +{len(ihlalli) - 3} kişi"
            else:
                a_ = "Lütfen eksik ekipmanı takın"
            renk = KIRMIZI
        else:
            b, a_, renk = "Tam korumalı", (f"{n} kişi · " if n > 1 else "") + "Tüm zorunlu ekipman takılı", YESIL
        self.durum_baslik.setText(b)
        self.durum_baslik.setStyleSheet(f"font-size:28px; font-weight:700; color:{METIN if renk == GRI else renk};")
        self.durum_alt.setText(a_)
        self.durum_kart.setStyleSheet(
            f"QFrame#kart {{ background:{KART}; border:1px solid {CIZGI}; border-left:5px solid {renk}; border-radius:12px; }}")

        # Kapı modu: kameraya en yakın (en büyük kutulu) kişi
        if self.ayar["kapi_modu"]:
            yakin = max(degerli, key=lambda z: (z.kutu[2] - z.kutu[0]) * (z.kutu[3] - z.kutu[1]), default=None)
            if self.iplik is None:
                ikon, bas, alt, renk = "■", "KAPALI", "Sistem durduruldu", GRI
            elif yakin is None:
                ikon, bas, alt, renk = "◎", "YAKLAŞIN", "Lütfen kameranın önüne geçin", GRI
            elif yakin.ihlal:
                ikon, bas, renk = "✕", "GİRİŞ YOK", KIRMIZI
                alt = "Lütfen takın: " + ", ".join(tr_ad(s) for s in yakin.eksik)
            else:
                ikon, bas, alt, renk = "✓", "GEÇEBİLİRSİNİZ", "Tüm ekipman takılı", YESIL
            self.kapi_ikon.setText(ikon)
            self.kapi_ikon.setStyleSheet(f"font-size:120px; font-weight:700; color:{renk};")
            self.kapi_baslik.setText(bas)
            self.kapi_baslik.setStyleSheet(f"font-size:40px; font-weight:700; letter-spacing:3px; color:{renk};")
            self.kapi_alt.setText(alt)
            self.kapi_alt.setStyleSheet(f"font-size:20px; color:{METIN};")
            self.kapi_kart.setStyleSheet(f"QFrame#kart {{ background:{KART}; border:2px solid {renk}; border-radius:12px; }}")
            self.goruntu.cerceve = renk if self.iplik and yakin is not None else None

    def kare_topla(self):
        """Yanlış tespit görülen kareyi + modelin ham tahminlerini (YOLO formatı) yeniden etiketleme için kaydeder."""
        if self.son_kare is None or self.isci is None or self.isci.son_ham is None:
            self._olay("Kaydedilecek kare yok", GRI, bildirim=False)
            return
        kok = KAYIT / "veri_toplama"
        (kok / "images").mkdir(parents=True, exist_ok=True); (kok / "labels").mkdir(exist_ok=True)
        ad = time.strftime("%Y%m%d_%H%M%S") + f"_{int(time.time() * 1000) % 1000:03d}"
        cv2.imwrite(str(kok / "images" / f"{ad}.jpg"), self.son_kare)
        isimler, siniflar, kutular = self.isci.son_ham
        (kok / "labels" / f"{ad}.txt").write_text("".join(
            f"{int(c)} " + " ".join(f"{v:.6f}" for v in b) + "\n" for c, b in zip(siniflar, kutular)))
        (kok / "classes.txt").write_text("\n".join(isimler[i] for i in sorted(isimler)) + "\n")
        sayi = len(list((kok / "images").glob("*.jpg")))
        self._olay(f"Kare kaydedildi (toplam {sayi}) → {goreli(kok)}", VURGU)

    def ekran_kaydet(self):
        KAYIT.mkdir(exist_ok=True)
        yol = KAYIT / f"ekran_{time.strftime('%Y%m%d_%H%M%S')}.png"
        self.grab().save(str(yol))
        self._olay(f"Kaydedildi: {goreli(yol)}", GRI, bildirim=False)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_F11:
            self.showNormal() if self.isFullScreen() else self.showFullScreen()
        elif e.key() == Qt.Key_Escape and self.isFullScreen():
            self.showNormal()
        elif e.key() == Qt.Key_K:
            self.kare_topla()
        elif e.key() == Qt.Key_Space:
            self.baslat_durdur()
        else:
            super().keyPressEvent(e)

    def closeEvent(self, e):
        ayar_kaydet(self.ayar)
        if self.iplik is not None:
            self._yeniden_baslat = False
            self.isci.durdur()
            self.iplik.quit()
            self.iplik.wait(3000)
        super().closeEvent(e)


def fontlari_yukle():
    for f in sorted((UYG / "fontlar").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(f))


def main():
    ap = argparse.ArgumentParser(description="KKD tespit arayüzü (komut satırı değerleri kayıtlı ayarları bu oturum için ezer)")
    ap.add_argument("--kaynak", help="kamera no, video ya da fotoğraf")
    ap.add_argument("--model", help="model dosyası (.pt)")
    ap.add_argument("--zorunlu", help="kask,yelek,eldiven,maske")
    ap.add_argument("--cihaz", choices=["otomatik", "cuda", "cpu"])
    ap.add_argument("--kapi", action="store_true", help="giriş kapısı modunda aç")
    ap.add_argument("--sessiz", action="store_true", help="uyarı sesini kapat")
    ap.add_argument("--otomatik", action="store_true", help="açılışta hemen başlat")
    ap.add_argument("--yonetici-sifre", default=os.environ.get("KKD_YONETICI_SIFRE"),
                    help="Superadmin paneli için şifre (boşsa şifresiz açılır)")
    a = ap.parse_args()

    ayar = ayar_yukle()
    if a.kaynak is not None:
        ayar["kaynak"] = a.kaynak
    if a.model:
        ayar["model"] = str(Path(a.model).resolve())
    if a.zorunlu:
        kod = {"kask": "helmet", "yelek": "vest", "eldiven": "gloves", "maske": "mask"}
        ayar["zorunlu"] = [kod[k.strip()] for k in a.zorunlu.split(",") if k.strip() in kod]
    if a.cihaz:
        ayar["cihaz"] = a.cihaz
    if a.kapi:
        ayar["kapi_modu"] = True
    if a.sessiz:
        ayar["ses"] = False

    app = QApplication(sys.argv)
    fontlari_yukle()
    app.setStyle("Fusion")
    app.setFont(QFont(FONT, 11))
    app.setStyleSheet(stil())
    p = AnaPencere(ayar, a.yonetici_sifre)
    p.show()
    if a.otomatik:
        QTimer.singleShot(100, p.baslat_durdur)
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
