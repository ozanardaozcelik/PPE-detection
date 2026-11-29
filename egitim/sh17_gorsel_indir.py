# SH17 görsellerini Pexels'ten küçültülmüş (uzun kenar ~1280 px) olarak indirir
# Etiketler normalize YOLO formatında olduğu için boyut küçültmek etiketleri bozmaz
# Kullanım: python egitim/sh17_gorsel_indir.py [hedef_klasor] [genislik]

import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

URL_LISTESI = "https://raw.githubusercontent.com/ahmadmughees/SH17dataset/master/data/list_of_all_urls.csv"
HEDEF = Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw/sh17/pexels")
GENISLIK = int(sys.argv[2]) if len(sys.argv) > 2 else 1280
BASLIK = {"User-Agent": "Mozilla/5.0 (egitim amacli veri indirme)"}


def indir(url):
    hedef = HEDEF / url.rstrip("/").split("/")[-1]
    if hedef.exists() and hedef.stat().st_size > 0:
        return "var"
    for _ in range(3):
        try:
            istek = urllib.request.Request(f"{url}?w={GENISLIK}", headers=BASLIK)
            with urllib.request.urlopen(istek, timeout=30) as r:
                hedef.write_bytes(r.read())
            return "ok"
        except Exception:
            continue
    return f"HATA {url}"


def main():
    HEDEF.mkdir(parents=True, exist_ok=True)
    istek = urllib.request.Request(URL_LISTESI, headers=BASLIK)
    urller = [s.strip() for s in urllib.request.urlopen(istek).read().decode().splitlines() if s.strip()]
    print(f"{len(urller)} görsel indirilecek -> {HEDEF}")
    sayac = {"ok": 0, "var": 0, "hata": 0}
    with ThreadPoolExecutor(8) as havuz:
        for i, s in enumerate(havuz.map(indir, urller), 1):
            if s.startswith("HATA"):
                sayac["hata"] += 1
                print(s)
            else:
                sayac[s] += 1
            if i % 500 == 0:
                print(f"{i}/{len(urller)} {sayac}", flush=True)
    print("Bitti:", sayac)


if __name__ == "__main__":
    main()
