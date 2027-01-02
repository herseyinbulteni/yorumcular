"""Telif ve üslup sınırları. uret.py her çalıştığında bakar, sınır aşılırsa durur.

Tek başına: python3 kaynak/denetim.py
"""
import re
import sys
from pathlib import Path

ICERIK = Path(__file__).parent / "icerik"
HAFTALIK = Path(__file__).parent / "haftalik"
LISTE_DISI = Path(__file__).parent / "liste-disi"
KONU = Path(__file__).parent / "konu"
GUNLUK = Path(__file__).parent / "gunluk"
AN = re.compile(r"<[^<>]*\|\d+\.\d+\|[\w-]{11}@\d+>")

EN_COK_ALINTI = 13      # sayfa başına, metin içindeki tırnaklar dahil
EN_UZUN_ALINTI = 13     # kelime
EN_COK_PAY = 11         # sayfadaki kelimelerin yüzdesi
EN_COK_AYNI_VIDEO = 3   # bir videodan alınan alıntı

# Kim için söylenirse söylensin, alıntının içinde bile geçmez.
YASAK = re.compile(
    r"\b(aptal|salak|gerizek|geri zek|ahmak|budala|enayi|şerefsiz|soytarı|maskara|kepaze|rezil|utanmaz|"
    r"yüzsüz|zavallı|beceriksiz|çapsız|cahil|vatan haini(?! ilan)|satılmış|köpek gibi|it gibi|eşek|sapık|manyak|"
    r"palyaço|pislik|haydut|eşkıya|akbaba|canavarlaş|kötürüm|topal|cüce|lan\b|defol|geberi|sömürücü|yalaka)",
    re.I)


# Yasak bir sözcüğe benzeyen gerçek soyadları: yalnızca tam ad denetim dışıdır.
# İkincisi aynı tam adın sayfa adresi, kart ve konu satırlarının başında durur.
AD_ISTISNA = ("Selçuk Topal", "selcuk-topal:")


def kucult(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def denetle():
    sorunlar = []
    for yol in sorted([*ICERIK.glob("*.txt"), *HAFTALIK.glob("*.txt"), *LISTE_DISI.glob("*.txt"), *KONU.glob("*.txt"), *GUNLUK.glob("*.txt"), Path(__file__).parent / "harman.txt"]):
        ad, metin = yol.stem, yol.read_text(encoding="utf-8")
        denetlenen = metin
        for kisi in AD_ISTISNA:
            denetlenen = denetlenen.replace(kisi, "")
        for m in YASAK.finditer(kucult(denetlenen)):
            sorunlar.append(f"{ad}: uygunsuz ifade “{m[0]}”")
        # Bu söz, paylaşımların altına yorum yazanlar sanılıyor: sitede "YouTube yayıncısı" denir.
        if re.search(r"(?<!piyasa )yorumcu", kucult(metin)):
            sorunlar.append(f"{ad}: “yorumcu” yerine “YouTube yayıncısı” yazın")
        if ad.startswith("_") or "\n---\n" not in metin:
            continue
        govde = metin.split("\n---\n", 1)[1]
        satirlar = [s for s in govde.split("\n") if s.strip()]
        blok = [s for s in satirlar if s.startswith("> ")]
        alinti = [re.search(r'"(.*)"', s)[1] for s in blok]
        alinti += re.findall(r"“([^”]+)”", AN.sub("", re.sub(r"(?m)^> .*$", "", govde)))
        if len(alinti) > EN_COK_ALINTI:
            sorunlar.append(f"{ad}: {len(alinti)} alıntı, en çok {EN_COK_ALINTI}")
        for a in alinti:
            if len(a.split()) > EN_UZUN_ALINTI:
                sorunlar.append(f"{ad}: uzun alıntı “{a}”")
        pay = 100 * sum(len(a.split()) for a in alinti) / len(AN.sub("", govde).split())
        if pay > EN_COK_PAY:
            sorunlar.append(f"{ad}: alıntı payı yüzde {pay:.1f}, en çok {EN_COK_PAY}")
        for bir, iki in zip(satirlar, satirlar[1:]):
            if bir.startswith("> ") and iki.startswith("> "):
                sorunlar.append(f"{ad}: art arda iki alıntı, {iki[:60]}")
        videolar = [re.search(r"\|([\w-]{11})@", s)[1] for s in blok if AN.search(s)]
        if len(videolar) != len(blok):
            sorunlar.append(f"{ad}: bağlantısız alıntı var")
        for v in set(videolar):
            if videolar.count(v) > EN_COK_AYNI_VIDEO:
                sorunlar.append(f"{ad}: {v} videosundan {videolar.count(v)} alıntı")
    return sorunlar


if __name__ == "__main__":
    bulunan = denetle()
    print("\n".join(bulunan) or "Telif ve üslup denetimi temiz.")
    sys.exit(bool(bulunan))
