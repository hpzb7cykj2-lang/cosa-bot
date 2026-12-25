"""Cosa Uniform stok takip botu (GitHub Actions).

Ayni renkte UST M + ALT M birlikte gelince haber verir.
Kahverengi UST M tek basina gelse de haber verir.
"""
import json
import os
import sys
import time
import urllib.request

NTFY_KANAL = os.environ.get("NTFY_KANAL", "").strip()
DURUM_DOSYASI = "durum.json"
BEDEN = "M"
SITE = "https://cosauniform.com/products/"
UST = "cosa-hakim-yaka-frmr-kadin-ust-"
ALT = "cosa-tktk-kadin-pantolon-"
RENKLER = {
    "Kahverengi": "kahverengi",
    "Açık Lacivert": "acik-lacivert",
    "Lacivert": "lacivert",
    "Siyah": "siyah",
}


def stokta_mi(urun):
    """Urunun M bedeni stokta mi? (Shopify urun verisi)"""
    istek = urllib.request.Request(SITE + urun + ".js", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=20) as cevap:
        veri = json.load(cevap)
    for v in veri["variants"]:
        if v["title"].strip().upper() == BEDEN:
            return bool(v["available"])
    raise ValueError(f"{urun}: {BEDEN} bedeni bulunamadi")


def telefona_gonder(baslik, mesaj, link=None):
    govde = {"topic": NTFY_KANAL, "title": baslik, "message": mesaj, "priority": 5}
    if link:
        govde["click"] = link
    istek = urllib.request.Request("https://ntfy.sh/", data=json.dumps(govde).encode("utf-8"))
    urllib.request.urlopen(istek, timeout=20).close()


def kontrol_et(bildirilen):
    """Tum renkleri kontrol eder. Hata alinan renk sayisini dondurur."""
    hata_sayisi = 0
    for renk, ek in RENKLER.items():
        try:
            ust = stokta_mi(UST + ek)
            alt = stokta_mi(ALT + ek)
        except Exception as hata:
            print(f"  {renk}: kontrol edilemedi ({hata})")
            hata_sayisi += 1
            continue

        print(f"  {renk:14} ust: {'VAR' if ust else 'yok'}   alt: {'VAR' if alt else 'yok'}")
        takim = "takim-" + ek
        tek_ust = "ust-" + ek

        if ust and alt:
            if takim not in bildirilen:
                telefona_gonder(f"{renk} takim M beden stokta!",
                                f"Ust: {SITE + UST + ek}\nAlt: {SITE + ALT + ek}",
                                SITE + UST + ek)
                bildirilen.add(takim)
                if renk == "Kahverengi":
                    bildirilen.add(tek_ust)
        else:
            bildirilen.discard(takim)
            if ust and renk == "Kahverengi" and tek_ust not in bildirilen:
                telefona_gonder("Kahverengi UST M beden stokta!", SITE + UST + ek, SITE + UST + ek)
                bildirilen.add(tek_ust)

        if not ust:
            bildirilen.discard(tek_ust)  # tekrar gelirse yine haber ver
        time.sleep(1)
    return hata_sayisi


def main():
    if not NTFY_KANAL:
        sys.exit("NTFY_KANAL ayarlanmamis (GitHub secret).")
    if "test" in sys.argv:
        telefona_gonder("Test", "Cosa botu bildirimi calisiyor.")

    try:
        with open(DURUM_DOSYASI, encoding="utf-8") as f:
            onceki = set(json.load(f))
    except FileNotFoundError:
        onceki = set()

    bildirilen = set(onceki)
    hata_sayisi = kontrol_et(bildirilen)

    if bildirilen != onceki:
        with open(DURUM_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(sorted(bildirilen), f)
    if hata_sayisi == len(RENKLER):
        sys.exit("Hicbir urun kontrol edilemedi.")  # GitHub hata e-postasi yollar


if __name__ == "__main__":
    main()
