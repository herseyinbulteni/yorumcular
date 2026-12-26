"""Konu sayfalarının metnini okur ve denetler: kaynak/konu/<slug>.txt. Biçimi README.md anlatıyor."""
import re
from pathlib import Path

KLASOR = Path(__file__).parent / "konu"
AN = re.compile(r"\s*<([\w-]{11})@(\d+)>")
GORUS = re.compile(r"([a-z0-9-]+): (.+)")


def kucult(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def oku(yol):
    bas, govde = yol.read_text("utf-8").split("\n---\n", 1)
    ust = {a.strip(): b.strip() for a, b in (s.split(":", 1) for s in bas.splitlines() if ":" in s)}
    giris, *bolumler = re.split(r"(?m)^## ", govde.strip())
    sorular = []
    for b in bolumler:
        soru, *satirlar = [s.strip() for s in b.splitlines() if s.strip()]
        gorusler = [(m[1], AN.sub("", m[2]).strip(), AN.findall(m[2])) for s in satirlar if (m := GORUS.fullmatch(s))]
        baglam = " ".join(s for s in satirlar if not GORUS.fullmatch(s))
        sorular.append({"soru": soru, "baglam": baglam, "gorusler": gorusler})
    return {"slug": yol.stem, "yol": f"konu/{yol.stem}/", "ust": ust, "giris": " ".join(giris.split()), "sorular": sorular}


def hepsi():
    """Bütün konular, dosyadaki `sira` alanına göre."""
    return sorted((oku(y) for y in KLASOR.glob("*.txt")), key=lambda k: (int(k["ust"].get("sira", 99)), k["slug"]))


def bolumler(govde):
    """Kişinin makalesini bölümlere ayırır: [(başlık, metin)]. Sıra, sayfadaki bolum-1, bolum-2 kimlikleriyle aynıdır."""
    parcalar = re.split(r"(?m)^## ", govde.strip())[1:]
    return [(b.split("\n", 1)[0].rpartition("|")[2].strip(), b) for b in parcalar]


def bagla(konular, govdeler):
    """Görüşlerdeki <video@saniye> işaretlerini kişinin makalesindeki etiket ve tarihle eşler, eksikleri döndürür.

    İşaretin o kişinin sayfasında da olması şart: görüş, sayfada anlatılmayan bir şeye dayanamaz.
    """
    sorunlar = []
    for konu in konular:
        for alan in ("ad", "baslik", "tez", "ozet", "ara"):
            if not konu["ust"].get(alan):
                sorunlar.append(f'konu/{konu["slug"]}: {alan} alanı yok')
        for s in konu["sorular"]:
            if len(s["gorusler"]) < 2 or len({g[0] for g in s["gorusler"]}) < len(s["gorusler"]):
                sorunlar.append(f'konu/{konu["slug"]}: “{s["soru"]}” altında en az iki farklı kişi olmalı, kimse iki kez geçmemeli')
            for n, (kim, metin, isaretler) in enumerate(s["gorusler"]):
                if kim not in govdeler:
                    sorunlar.append(f'konu/{konu["slug"]}: tanınmayan isim {kim}')
                    continue
                anlar, bolum = [], 0
                for vid, sn in isaretler:
                    m = re.search(rf"<([^|<>]+)\|(\d+)\.(\d+)\|{re.escape(vid)}@{sn}>", govdeler[kim])
                    if not m:
                        sorunlar.append(f'konu/{konu["slug"]}: {kim} sayfasında {vid}@{sn} anı artık yok, görüşü sayfadaki yeni metne göre düzeltin')
                        continue
                    anlar.append((m[1], m[2], m[3], vid, sn))
                    bolum = bolum or next((i for i, (_, b) in enumerate(bolumler(govdeler[kim]), 1) if m[0] in b), 0)
                s["gorusler"][n] = (kim, metin, anlar, bolum)
    return sorunlar


def degenler(konu, govdeler):
    """Konu sayfasında görüşü olmayan ama kendi makalesinde konudan söz edenler: [(slug, bölüm sırası, bölüm başlığı)].

    Yeni eklenen kişiler bu listeye kendiliğinden girer.
    """
    var = {g[0] for s in konu["sorular"] for g in s["gorusler"]}
    ara, sonuc = re.compile(konu["ust"]["ara"]), []
    for slug, govde in govdeler.items():
        if slug in var:
            continue
        sayilar = [(len(ara.findall(kucult(re.sub(r"<[^<>]*>", "", b)))), -i, ad) for i, (ad, b) in enumerate(bolumler(govde), 1)]
        if sayilar and max(sayilar)[0] >= 2:  # tek bir geçiş sayılmaz: çoğu zaman yalnızca bir isim ya da örnektir
            _, i, ad = max(sayilar)
            sonuc.append((slug, -i, ad))
    return sonuc
