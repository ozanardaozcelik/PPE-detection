# v4 veri temizliği — kararlar dosyasını kkd_v3 / kkd_dis_test_v3 etiketlerine uygular
# Kararlar (sırayla uygulanır):
#   docs/sonuclar/veri_temizligi_2026-11-27/kararlar.json       (1. tur: pseudo-label + maske daraltma)
#   docs/sonuclar/veri_temizligi_2026-11-27/kararlar_tur2.json  (2. tur: model destekli denetim)
#   Her kayıt: set, bolum, dosya, sil (silinecek satırlar), sinif_degistir ([eski satır, yeni sınıf]), ekle (eklenecek satırlar, isteğe bağlı)
# Kararlar 2026-11-27'de elle (mozaik inceleme) ve kurallarla verildi; ayrıntı: docs/sonuclar/veri_temizligi_2026-11-27.md
# Kullanım:
#   python egitim/veri_temizle_v4.py            # iki turu da uygula (temizlik öncesi etiketlere)
#   python egitim/veri_temizle_v4.py --tur 2    # sadece 2. turu uygula (1. tur zaten uygulanmışsa)
#   python egitim/veri_temizle_v4.py --kontrol  # sadece kaç satırın eşleştiğini say, yazma
# Not: Etiketler kkd_v3 hazırlama çıktısıyla (temizlik öncesi) aynı olmalı. Zaten uygulanmışsa eşleşme 0 çıkar.

import argparse
import json
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
KARAR_KLASOR = KOK / "docs" / "sonuclar" / "veri_temizligi_2026-11-27"
KARARLAR = {1: KARAR_KLASOR / "kararlar.json", 2: KARAR_KLASOR / "kararlar_tur2.json"}
VERI = KOK / "data" / "processed"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kontrol", action="store_true")
    ap.add_argument("--tur", type=int, choices=[1, 2], help="sadece bu turu uygula")
    a = ap.parse_args()

    turlar = [a.tur] if a.tur else [1, 2]
    kararlar = [k for t in turlar for k in json.loads(KARARLAR[t].read_text())]
    sil_n = cev_n = ek_n = eksik = 0
    for k in kararlar:
        yol = VERI / k["set"] / "labels" / k["bolum"] / k["dosya"]
        satirlar = [s for s in yol.read_text().splitlines() if s.strip()]
        for s in k["sil"]:
            if s in satirlar:
                satirlar.remove(s)
                sil_n += 1
            else:
                eksik += 1
        for eski, yeni_sinif in k["sinif_degistir"]:
            if eski in satirlar:
                satirlar[satirlar.index(eski)] = " ".join([yeni_sinif] + eski.split()[1:])
                cev_n += 1
            else:
                eksik += 1
        for yeni in k.get("ekle", []):
            if yeni not in satirlar:
                satirlar.append(yeni)
                ek_n += 1
        if not a.kontrol:
            yol.write_text("\n".join(satirlar) + ("\n" if satirlar else ""))

    if not a.kontrol:
        for c in VERI.glob("kkd*_v3/labels/*.cache"):
            c.unlink()
    print(f"silinen: {sil_n}, sınıfı değişen: {cev_n}, eklenen: {ek_n}, eşleşmeyen: {eksik}"
          + (" (kontrol modu, yazılmadı)" if a.kontrol else ""))


if __name__ == "__main__":
    main()
