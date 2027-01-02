"""Günlük yorum kartlarını okur ve denetler: kaynak/gunluk/<YYYY-AA-GG>.txt. Biçimi README.md anlatıyor."""
import datetime
import re
from pathlib import Path

KLASOR = Path(__file__).parent / "gunluk"
BOLUM = {"siyaset": "Siyaset", "ekonomi": "Ekonomi", "dis-politika": "Dış politika", "savunma": "Savunma",
         "saglik": "Sağlık", "bilim": "Bilim ve teknoloji", "yasam": "Kültür ve yaşam"}
AN = re.compile(r"\s*<([^|<>]+)\|(\d+)\.(\d+)\|([\w-]{11})@(\d+)>")
YOK = re.compile(r"\s*<bağlantısız(?:\|(\d+)\.(\d+))?>")
GORUS = re.compile(r"([a-z0-9-]+): (.+)")
EN_AZ, EN_COK = 8, 80  # karttaki kelime sayısı
EN_UZUN_ALINTI = 13
PENCERE, ACILIR, KALIR = 7, 3, 2  # gündem: son 7 günde 3 ayrı kişi konuşunca konu açılır, 2 kişinin altına inince önceki konulara geçer. Ana sayfadaki kutuyu uret.py seçer: KUTU_KONU


def gorus_gunu(metin, gun):
    """Bir görüşün günü: bağlandığı videoların en yenisi, bağlantısızsa <bağlantısız|gün.ay> içindeki gün. Hiçbiri yoksa konunun günü."""
    tarih = [(a[1], a[2]) for a in AN.findall(metin)] + [a for a in YOK.findall(metin) if a[0]]
    return max((datetime.date(gun.year - (int(a) > gun.month), int(a), int(g)) for g, a in tarih), default=gun)


def oku(yol):
    gun = datetime.date.fromisoformat(yol.stem)
    konular, kartlar = [], []
    for blok in re.split(r"\n\s*\n", yol.read_text("utf-8").strip()):
        ilk, *satirlar = [s.strip() for s in blok.splitlines() if s.strip()]
        alan = [x.strip() for x in ilk[1:].split("|")]
        if ilk.startswith("@"):
            konular.append({"gun": gun, "soru": alan[0], "bolum": alan[1] if len(alan) > 1 else "", "konu": alan[2] if len(alan) > 2 else "",
                            "baglam": " ".join(s for s in satirlar if not GORUS.fullmatch(s)),
                            # En yeni görüş başta. Aynı günün görüşleri dosyadaki sırayla kalır.
                            "gorusler": sorted(((m[1], m[2]) for s in satirlar if (m := GORUS.fullmatch(s))),
                                               key=lambda x: gorus_gunu(x[1], gun), reverse=True)})
        elif ilk.startswith("#") and len(alan) in (3, 4):
            kartlar.append({"gun": gun, "kim": alan[0], "bolum": alan[1], "baslik": alan[2],
                            "konu": alan[3] if len(alan) > 3 else "", "metin": " ".join(s for s in satirlar if s[0] not in "+=!"),
                            "ek": " ".join(s[1:].strip() for s in satirlar if s.startswith("+")),
                            "neden": " ".join(s[1:].strip() for s in satirlar if s.startswith("!")),
                            "onemli": next((s[1:].strip() for s in satirlar if s.startswith("=")), "")})
        else:
            raise SystemExit(f"gunluk/{yol.name}: anlaşılmayan blok: {ilk[:80]}")
    konular.sort(key=lambda k: max((gorus_gunu(m, gun) for _, m in k["gorusler"]), default=gun), reverse=True)
    return {"gun": gun, "konular": konular, "kartlar": kartlar}


def en_onemli(kart):
    """Ana sayfadaki tek bağlantı: "= Etiket" satırının gösterdiği an, satır yoksa metindeki ilk an. Bağlantısız kartta boş döner."""
    anlar = {m[1]: m[0].strip() for m in reversed([*AN.finditer(kart["metin"])])}
    return anlar.get(kart["onemli"]) or next((m[0].strip() for m in AN.finditer(kart["metin"])), "")


def iki_isaret(kart):
    """Karttaki iki bağlantı: en önemli an ve metindeki sıradaki an. İkisi de metnin içinde, anlattığı cümlenin sonunda durur."""
    return [x for x in dict.fromkeys([en_onemli(kart), *(m[0].strip() for m in AN.finditer(kart["metin"]))]) if x][:2]


def hepsi():
    """Bütün günler, en yenisi başta."""
    return [oku(y) for y in sorted(KLASOR.glob("*.txt"), reverse=True)]


def gundem(gunler):
    """Gündemdeki konular. Gün gün sayılır, video değil kişi sayılır: (açık konular, {konu: penceredeki kişiler}, bir önceki güne göre açılanlar, düşenler)."""
    acik, onceki, kim = set(), set(), {}
    for gun in sorted(g["gun"] for g in gunler):
        bas, onceki, kim = gun - datetime.timedelta(days=PENCERE - 1), acik, {}
        for k in (k for g in gunler if bas <= g["gun"] <= gun for k in g["kartlar"] if k["konu"]):
            kim.setdefault(k["konu"], set()).add(k["kim"])
        for x in (x for g in gunler if bas <= g["gun"] <= gun for x in g["konular"] if x["konu"] in kim):  # "@" satırlarında yan yana konuşanlar
            kim[x["konu"]] |= {s for s, m in x["gorusler"] if bas <= gorus_gunu(m, x["gun"]) <= gun}
        acik = {x for x, y in kim.items() if len(y) >= (KALIR if x in onceki else ACILIR)}
    return acik, kim, acik - onceki, onceki - acik


def harman():
    """Konular kutusunun kısa metinleri: konu -> (gün, metin). Kaynak: kaynak/harman.txt"""
    satirlar = [x for x in (KLASOR.parent / "harman.txt").read_text("utf-8").splitlines() if x.strip() and not x.startswith("#")]
    return {k: (datetime.date.fromisoformat(g), m) for k, g, m in ([y.strip() for y in x.split("|", 2)] for x in satirlar)}


def harman_denetle(gunler, kisiler, acik):
    """Gündemdeki her konunun metni son kartı kadar yeni olmalı ve o konuda konuşan birini adıyla anmalı."""
    s, metinler, son, kartlar = [], harman(), {}, {}
    for k in (k for g in gunler for k in g["kartlar"] if k["konu"] in acik):
        son.setdefault(k["konu"], k)
        kartlar[k["konu"]] = kartlar.get(k["konu"], "") + k["metin"]
    for konu, k in son.items():
        gun, metin = metinler.get(konu, (None, ""))
        if gun != k["gun"]:
            s.append(f'harman.txt {konu}: metin {gun} tarihli, son kart {k["gun"]} ({k["kim"]}), yeniden yazılmalı')
        elif kisiler[k["kim"]]["ad"] not in metin:
            s.append(f'harman.txt {konu}: son konuşan {k["kim"]} metinde yok')
        elif len((duz := AN.sub("", metin)).split()) > 45 or re.search(r'[“”"<>]', duz):
            s.append(f"harman.txt {konu}: en çok 45 kelime, tırnaksız ve işaretsiz olmalı")
        s += [f"harman.txt {konu}: {m[1]} bu konunun kartlarında geçmiyor" for m in AN.finditer(metin) if m[0].strip() not in kartlar[konu]]
    return s


def denetle(gunler, kisiler, konular):
    s = []
    for g in gunler:
        yer, gorulen = f'gunluk/{g["gun"]}', set()
        for k in g["kartlar"]:
            ad = f'{yer} {k["kim"]}'
            if k["kim"] not in kisiler:
                s.append(f"{ad}: tanınmayan isim")
            if k["kim"] in gorulen:
                s.append(f"{ad}: bir kişiye günde tek kart")
            gorulen.add(k["kim"])
            if k["konu"] and k["konu"] not in konular:
                s.append(f'{ad}: konu sayfası yok, {k["konu"]}')
            if not EN_AZ <= (n := len(YOK.sub("", AN.sub("", k["metin"])).split())) <= EN_COK:
                s.append(f"{ad}: {n} kelime, {EN_AZ}-{EN_COK} arası olmalı")
            if k["onemli"] and not en_onemli(k).startswith(f'<{k["onemli"]}|'):
                s.append(f'{ad}: "= {k["onemli"]}" bu kartın anlarından birinin etiketi değil')
            if (iki := iki_isaret(k)) and k["ek"] != "tek":
                a, *b = [AN.search(x) for x in iki]
                if not b:
                    s.append(f'{ad}: ikinci an yok. Videonun öteki önemli yerini de metne, anlattığı cümlenin sonuna <Etiket|gün.ay|video@saniye> olarak yazın. Videoda tek önemli an varsa "+ tek" yazın')
                elif a[4] == b[0][4] and abs(int(a[5]) - int(b[0][5])) < 25:
                    s.append(f"{ad}: iki an birbirine çok yakın, {a[1]} ve {b[0][1]}")
            if k["ek"] not in ("", "tek"):
                s.append(f'{ad}: "+" satırında an olmaz, anı metnin içine yazın')
            if YOK.search(k["metin"]) and not re.match("(hakaret|küfür|suç): .+", k["neden"]):
                s.append(f'{ad}: sert başlık bağlantıya engel değil. Bağlantısız kalacaksa karta "! hakaret: …", "! küfür: …" ya da "! suç: …" satırıyla nedeni yazılır')
        for k in g["konular"]:
            kim = [x for x, _ in k["gorusler"]]
            s += [f'{yer} {k["soru"]}: {x} için <bağlantısız|gün.ay> yazılmalı, sıra tarihten kuruluyor' for x, m in k["gorusler"] if "<bağlantısız>" in m]
            if k["konu"] and k["konu"] not in konular:
                s.append(f'{yer} “{k["soru"]}”: konu sayfası yok, {k["konu"]}')
            if len(kim) < 2 or len(set(kim)) < len(kim) or set(kim) - set(kisiler):
                s.append(f'{yer} “{k["soru"]}”: en az iki farklı ve tanınan isim olmalı')
            if not k["baglam"]:
                s.append(f'{yer} “{k["soru"]}”: ne olduğunu anlatan cümle yok')
        for k in [*g["kartlar"], *g["konular"]]:
            if k["bolum"] not in BOLUM:
                s.append(f'{yer}: bilinmeyen bölüm “{k["bolum"]}”')
        metinler = [k["metin"] for k in g["kartlar"]] + [m for k in g["konular"] for _, m in k["gorusler"]]
        for m in metinler:
            if not AN.search(m) and not YOK.search(m):
                s.append(f"{yer}: ne video anı ne <bağlantısız> var, {m[:60]}")
            if "<" in YOK.sub("", AN.sub("", m)):
                s.append(f"{yer}: bozuk işaret, {m[:60]}")
            s += [f"{yer}: uzun alıntı “{a}”" for a in re.findall(r"“([^”]+)”", m) if len(a.split()) > EN_UZUN_ALINTI]
            for a in AN.findall(m):
                yil = g["gun"].year - (int(a[2]) > g["gun"].month)
                if datetime.date(yil, int(a[2]), int(a[1])) > g["gun"]:
                    s.append(f"{yer}: video günü karttan sonra, {a[0]}")
    return s
