"""Haftalık özetlerin metnini okur ve denetler: kaynak/haftalik/<haftanın pazarı>.txt

Sayfaları uret.py kurar. Biçim README.md dosyasında.
Listelenmeyen sayılar kaynak/liste-disi/ klasöründen okunur, o klasör depoya girmez.
"""
import datetime
import re
from pathlib import Path

KLASOR = Path(__file__).parent / "haftalik"
LISTE_DISI = Path(__file__).parent / "liste-disi"
AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
AN = re.compile(r"<([^|<>]+)\|(\d+)\.(\d+)\|([\w-]{11})@(\d+)>")
AD = re.compile(r"\{([\w-]+)\}")
KISILER = "\n# Kim ne konuştu\n"
BAGLANTISIZ = "<bağlantısız>"  # bilerek video bağlantısı verilmeyen kişi satırının sonuna yazılır


def hafta_adi(ilk, son, yil=True):
    """21-27 Aralık 2026, 28 Aralık 2026 - 3 Ocak 2027"""
    y = lambda t: f" {t.year}" if yil else ""
    if ilk.month == son.month:
        return f"{ilk.day}-{son.day} {AYLAR[son.month - 1]}{y(son)}"
    return f"{ilk.day} {AYLAR[ilk.month - 1]}{y(ilk) if ilk.year != son.year else ''} - {son.day} {AYLAR[son.month - 1]}{y(son)}"


def oku(yol):
    """Bir sayıyı okur. Haftanın dışında kalan bağlantı, bağlantısız kişi gibi hatalarda ValueError verir."""
    def hata(ne):
        raise ValueError(f"haftalik/{yol.name}: {ne}")

    son = datetime.date.fromisoformat(yol.stem)
    if son.weekday() != 6:
        hata("dosya adı haftanın pazar günü olmalı")
    ilk = son - datetime.timedelta(6)
    gunler = [ilk + datetime.timedelta(i) for i in range(7)]
    ham = yol.read_text("utf-8")
    if "\n---\n" not in ham or KISILER not in ham:
        hata("“---” ya da “# Kim ne konuştu” satırı yok")
    bas, govde = ham.split("\n---\n", 1)
    ust = {a.strip(): b.strip() for a, b in (s.split(":", 1) for s in bas.splitlines() if ":" in s)}
    if eksik := [a for a in ("baslik", "tez", "ozet") if not ust.get(a)]:
        hata("eksik alan: " + ", ".join(eksik))
    liste_disi = yol.parent == LISTE_DISI
    if liste_disi and not re.fullmatch(r"[a-z0-9]{16,}", ust.get("adres", "")):
        hata("listelenmeyen sayıda “adres” alanı en az 16 küçük harf ve rakam olmalı")
    konular, liste = govde.split(KISILER, 1)
    kisiler = []
    for satir in filter(None, map(str.strip, liste.splitlines())):
        slug, _, metin = satir.partition(":")
        if not AN.search(metin) and not metin.endswith(BAGLANTISIZ):
            hata(f"{slug} için bağlantı yok")
        metin = metin.removesuffix(BAGLANTISIZ)
        kisiler.append((slug.strip(), metin.strip()))
    if len({s for s, _ in kisiler}) != len(kisiler):
        hata("bir kişi iki kez yazılmış")
    for m in AN.finditer(govde):
        if not any((t.day, t.month) == (int(m[2]), int(m[3])) for t in gunler):
            hata(f"haftanın dışında bir gün: {m[0]}")
    for blok in re.findall(r"(?m)^> .*$", govde):
        if not AD.search(blok):
            hata(f"alıntıda söyleyen yok: {blok[:60]}")
    return {"son": son, "gunler": gunler, "ust": ust, "konular": konular.strip(), "kisiler": kisiler,
            "slug": f"haftalik-{yol.stem}", "yol": f"ozel/{ust['adres']}/" if liste_disi else f"haftalik/{yol.stem}/",
            "liste_disi": liste_disi,
            "ad": hafta_adi(ilk, son), "kisa": hafta_adi(ilk, son, False)}


def sayilar(klasor=KLASOR):
    """Klasördeki sayılar, en yenisi başta."""
    return [oku(y) for y in sorted(klasor.glob("*.txt"), reverse=True)]
