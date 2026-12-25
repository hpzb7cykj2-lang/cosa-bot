"""Gazi ODM duyurularinda 13.12.2026 ISG sinav sonucu cikinca haber verir."""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request

NTFY_KANAL = os.environ.get("NTFY_KANAL", "").strip()
SAYFA = "https://gaziodm.gazi.edu.tr/view/announcement-list"
DURUM_DOSYASI = "durum_sinav.json"


def sadelestir(metin):
    metin = metin.replace("İ", "i").lower()
    return metin.translate(str.maketrans("çğışöü", "cgisou")).replace(".", "").replace("-", " ")


def duyurulari_bul(sayfa):
    """[(link, aranacak metin)] listesi dondurur."""
    bulunan = []
    desen = r'<a\b[^>]*?href\s*=\s*["\']([^"\']*/view/announcement/\d+[^"\']*)["\'][^>]*>(.*?)</a>'
    for link, icerik in re.findall(desen, sayfa, re.S | re.I):
        link = urllib.parse.urljoin(SAYFA, html.unescape(link))
        yazi = html.unescape(re.sub(r"<[^>]+>", " ", icerik))
        bulunan.append((link, sadelestir(yazi + " " + urllib.parse.unquote(link))))
    return bulunan


def isg_mi(metin):
    return "13122026" in metin or "isg 2" in metin


def telefona_gonder(baslik, mesaj, link):
    govde = {"topic": NTFY_KANAL, "title": baslik, "message": mesaj, "priority": 5, "click": link}
    istek = urllib.request.Request("https://ntfy.sh/", data=json.dumps(govde).encode("utf-8"))
    urllib.request.urlopen(istek, timeout=20).close()


def main():
    if not NTFY_KANAL:
        sys.exit("NTFY_KANAL ayarlanmamis (GitHub secret).")
    istek = urllib.request.Request(SAYFA, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(istek, timeout=30) as cevap:
        duyurular = duyurulari_bul(cevap.read().decode("utf-8", "replace"))
    if not duyurular:
        sys.exit("Sayfada duyuru bulunamadi.")

    isg = {link: metin for link, metin in duyurular if isg_mi(metin)}
    print(f"{len(duyurular)} duyuru linki okundu, {len(isg)} tanesi ISG sinaviyla ilgili:")
    for link in isg:
        print(" ", link)

    if "test" in sys.argv:
        telefona_gonder("Test", f"Sinav botu calisiyor. {len(isg)} ISG duyurusu goruldu.", SAYFA)

    try:
        with open(DURUM_DOSYASI, encoding="utf-8") as f:
            bildirilen = set(json.load(f))
    except FileNotFoundError:
        bildirilen = set()

    yeni = [l for l, m in isg.items() if "sonuc" in m and l not in bildirilen]
    for link in yeni:
        telefona_gonder("ISG sinavi: sonuc duyurusu!", "Gazi ODM yeni bir sonuc duyurusu yayimladi.", link)
        bildirilen.add(link)
    if yeni:
        with open(DURUM_DOSYASI, "w", encoding="utf-8") as f:
            json.dump(sorted(bildirilen), f)


if __name__ == "__main__":
    main()
