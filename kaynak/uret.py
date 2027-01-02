#!/usr/bin/env python3
"""Siteyi üretir: kaynak/kisiler.json + kaynak/icerik/*.txt -> HTML sayfaları.

Kullanım (depo kökünde):  python3 kaynak/uret.py
İçerik biçimi README.md dosyasında anlatılıyor.
"""
import collections, datetime
import hashlib
import html
import json
import pathlib
import re
import shutil
import sys

import denetim
import gunluk
import haftalik
import konular

KOK = pathlib.Path(__file__).resolve().parent.parent
KAYNAK = KOK / "kaynak"
VERI = json.loads((KAYNAK / "kisiler.json").read_text("utf-8"))
HARF_YOLU = KAYNAK / "harf.json"
HARF = json.loads(HARF_YOLU.read_text("utf-8")) if HARF_YOLU.exists() else {}
SITE = VERI["site"]
ABONE = SITE["kanal"] + "?sub_confirmation=1"
AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
HAFTALAR = haftalik.sayilar()  # haftalık özetler, en yenisi başta. Hiç sayı yoksa bölüm sitede görünmez
KONULAR = konular.hepsi()  # konu sayfaları: kaynak/konu/*.txt
GUNLER = gunluk.hepsi()  # günlük yorum kartları, en yeni gün başta: kaynak/gunluk/*.txt
KENDI = next((k["slug"] for k in VERI["yorumcular"] if k.get("kendi")), "")  # sitenin kendi kanalı: bulunduğu her listede ilk sırada
basta = lambda liste, kim: sorted(liste, key=lambda x: kim(x) != KENDI)  # geri kalanların sırası değişmez
for _g in GUNLER:
    _g["kartlar"] = basta(_g["kartlar"], lambda c: c["kim"])
    for _x in _g["konular"]:
        _x["gorusler"] = basta(_x["gorusler"], lambda y: y[0])
KARTLAR = [k for g in GUNLER for k in g["kartlar"]]
ACIK, KONUSANLAR, ACILAN, DUSEN = gunluk.gundem(GUNLER)  # gündem: son günlerde yeterince kişinin konuştuğu konular, her üretimde yeniden sayılır
KONUSANLAR = collections.defaultdict(set, KONUSANLAR)
KUTU_KONU = 12  # #trend konular kutusunda hep en çok konuşulan bu kadar konu durur
_ilk = {}
for _n, _c in enumerate(KARTLAR):
    _ilk.setdefault(_c["konu"], _n)
KONULAR.sort(key=lambda x: (-len(KONUSANLAR[x["slug"]]), _ilk.get(x["slug"], len(KARTLAR))))  # en çok kişinin konuştuğu önce, eşitse en yeni konuşulan
KUTUDA = [x["slug"] for x in KONULAR if x["slug"] in _ilk][:KUTU_KONU]  # puanı azalan konu, yerine daha çok konuşulan gelene kadar kalır
ACIK |= set(KUTUDA)
# Ana sayfada videoların sırası: önce gün, aynı günün içinde kutudaki 12 konudan birine girenler, sonra kalanlar. Sitenin kendi kanalı gününün başında, eşitlikte dosyadaki sıra.
ANA_SIRA = sorted(KARTLAR, key=lambda c: (-c["gun"].toordinal(), c["kim"] != KENDI, c["konu"] not in KUTUDA))
KENDI_SON = next((c for c in KARTLAR if c["kim"] == KENDI), None)
KAYITLAR = []  # içeriği hazır olan kişiler ve kanallar, main() doldurur
SURUM = hashlib.sha1(b"".join((KOK / "varlik" / a).read_bytes() for a in ("site.css", "site.js"))).hexdigest()[:8]
TARIH_YOLU = KAYNAK / "tarih.json"  # her sayfanın yayın ve son değişiklik günü, metin değişince kendiliğinden güncellenir
TARIH = json.loads(TARIH_YOLU.read_text("utf-8")) if TARIH_YOLU.exists() else {}
BUGUN = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3))).date().isoformat()

# Ölçüm kimliği kisiler.json içindeki site.analitik alanından gelir. Kod sayfaya baştan konmaz,
# varlik/site.js her sayfada yükler, yalnızca eski düzende "Reddediyorum" demiş olanlarda yüklemez. Alan boşsa hiç yüklenmez.
GA = SITE.get("analitik", "")
# Search Console sahipliği bu etiketle doğrulanır. Ana sayfadan silinirse doğrulama düşer.
DOGRULAMA = f'<meta name="google-site-verification" content="{SITE["dogrulama"]}">' if SITE.get("dogrulama") else ""

AN = re.compile(r"\s*<([^|<>]+)\|(\d+)\.(\d+)\|([\w-]{11})@(\d+)>")
e = lambda s: html.escape(s, quote=True)


def gun(g, a, yil=2026):
    """2026 dışındaki günlerde yıl da yazılır, yoksa yıl şeridindeki aynı güne karışır."""
    return f"{int(g)} {AYLAR[int(a) - 1]}" + (f" {yil}" if yil != 2026 else "")


def dakika(sn):
    sn = int(sn)
    s, d, k = sn // 3600, sn % 3600 // 60, sn % 60
    return f"{s}:{d:02}:{k:02}" if s else f"{d}:{k:02}"


def an_nitelik(ad, g, a, vid, sn, yil=2026):
    return (f'href="https://www.youtube.com/watch?v={vid}&amp;t={sn}s" data-v="{vid}" '
            f'data-s="{sn}" data-g="{gun(g, a, yil)}" data-t="{e(ad)}"')


def satir_ici(metin, anlar):
    """Paragraftaki <ad|gün.ay|video@saniye> işaretlerini oynat bağlantısına çevirir."""
    cikti, son = [], 0
    for m in AN.finditer(metin):
        cikti.append(e(metin[son:m.start()]))
        anlar.append(m.groups())
        ad, g, a, vid, sn = m.groups()
        cikti.append(f'&nbsp;<a class="an" {an_nitelik(*m.groups())} '
                     f'aria-label="{e(ad)}: {gun(g, a)} videosunu bu andan izleyin">{gun(g, a)}</a>')
        son = m.end()
    cikti.append(e(metin[son:]))
    return "".join(cikti)


def oku(yol):
    ham = yol.read_text("utf-8")
    bas, govde = ham.split("\n---\n", 1)
    ust = dict(s.split(":", 1) for s in bas.splitlines() if ":" in s)
    return {k.strip(): v.strip() for k, v in ust.items()}, govde


def makale(govde, k):
    kim = k["ad"]
    anlar, parca = [], []
    bolumler = govde.count("\n## ") + govde.startswith("## ")
    abone_yeri, sira = max(2, round(bolumler * 0.45)), 0
    for blok in re.split(r"\n\s*\n", govde.strip()):
        blok = " ".join(blok.split())
        if blok.startswith("## "):
            sira += 1
            if sira == abone_yeri + 1 and "tur" in k:
                parca.append(abone_ara(k))
            ay, _, baslik = blok[3:].rpartition("|")
            ay = f'<span class="ay">{e(ay.strip())}</span> ' if ay else ""
            parca.append(f'<h2 id="bolum-{sira}">{ay}{e(baslik.strip())}</h2>')
        elif blok.startswith("> "):
            m = AN.search(blok)
            soz = blok[2:m.start()].strip().strip('"“”')
            _, g, a, vid, sn = m.groups()
            anlar.append(("Alıntı", g, a, vid, sn))
            kisa = soz if len(soz) < 64 else soz[:60].rsplit(" ", 1)[0] + "…"
            soyleyen = blok[m.end():].strip() or kim
            parca.append(
                f'<figure class="soz"><a class="oyna" {an_nitelik(kisa, g, a, vid, sn)} '
                f'aria-label="Bu sözü videodan izleyin, {gun(g, a)}"></a>'
                f"<blockquote>{e(soz)}</blockquote>"
                f"<figcaption>{e(soyleyen)}, {gun(g, a)}. Videoda {dakika(sn)}</figcaption></figure>")
        elif blok.startswith("- "):
            ogeler = re.split(r"(?:^| )- (?=[A-ZÇĞİÖŞÜ0-9])", blok)
            parca.append("<ul>" + "".join(f"<li>{satir_ici(o.strip(), anlar)}</li>" for o in ogeler if o.strip()) + "</ul>")
        else:
            parca.append(f"<p>{satir_ici(blok, anlar)}</p>")
    return "\n".join(parca), anlar


def serit(anlar, sinif="", hafta=None):
    """Yıl şeridi: her çizgi bir gün, boyu o günden alınan an sayısı. hafta verilirse yalnızca o yedi gün çizilir."""
    gunler = {}
    for ad, g, a, vid, sn in anlar:
        gunler.setdefault((int(a), int(g)), []).append((ad, g, a, vid, sn))
    en = max(map(len, gunler.values()))
    cizgi = []
    sira = {(t.month, t.day): n for n, t in enumerate(hafta or [])}
    for (a, g), ogeler in sorted(gunler.items()):
        yuzde = (sira[a, g] + 0.5) / 7 * 100 if hafta else (datetime.date(2026, a, g).timetuple().tm_yday - 0.5) / 365 * 100
        ad, *_, vid, sn = ogeler[0]
        ad = next((o[0] for o in ogeler if o[0] != "Alıntı"), "Alıntı")
        cizgi.append(f'<i style="left:{yuzde:.2f}%;--k:{len(ogeler) / en:.2f}" data-v="{vid}" data-s="{sn}" '
                     f'data-g="{gun(g, a)}" data-t="{e(ad)}"></i>')
    aylar = "".join(f"<b>{x[:3]}</b>" for x in AYLAR)
    if hafta:
        sinif += " yedi"
        aylar = "".join(f"<b>{ad} {t.day}</b>" for ad, t in zip("Pzt Sal Çar Per Cum Cmt Paz".split(), hafta))
    return (f'<div class="serit {sinif}" aria-hidden="true"><div class="cizgiler">{"".join(cizgi)}</div>'
            f'<div class="aylar">{aylar}</div></div>')


def renk(r):
    return ";".join(f"--{k}:{v}" for k, v in r.items())


def iyelik(ad):
    """Can Ataklı -> Can Ataklı’nın, Mete Yarar -> Mete Yarar’ın, GZT -> GZT’nin"""
    if re.search(r"[BCÇDGPTV]$", ad):  # GZT, gdh TV gibi harf harf okunan adlar
        return ad + "’nin"
    if ad.lower().endswith("alp"):  # ince l: Gökalp’in, Kocaalp’in
        return f"{ad}’in"
    unluler = [h for h in ad.replace("I", "ı").replace("İ", "i").lower() if h in "aıoueiöü"]
    ek = {"a": "ın", "ı": "ın", "o": "un", "u": "un", "e": "in", "i": "in", "ö": "ün", "ü": "ün"}[unluler[-1]]
    return f'{ad}’{"n" if ad[-1].lower() in "aıoueiöü" else ""}{ek}'


# Düğmede her zaman gidilen kanalın adı yazar. "Kanala git", "kanalımız" gibi kimin olduğu belirsiz ifade kullanılmaz.
def abone(yer, metin="Her Şeyin Bülteni YouTube kanalı"):
    """Bizim kanalımız. Yalnızca ana sayfada ve sayfa altında durur."""
    return f'<a class="abone" href="{ABONE}" target="_blank" rel="noopener" data-yer="{yer}">{metin}</a>'


def kaynak_kanal(k):
    """Sayfanın anlattığı videoların kanalı: kişinin kendi kanalı, yoksa programının yayımlandığı kanal."""
    if k["tur"] == "yorumcular" and k.get("yt"):
        return k["yt"], f'{k["kanal_adi"] if k.get("kanal_adi") else iyelik(k["ad"])} YouTube kanalı'
    kanal = k if k.get("yt") else next(x for x in VERI["kanallar"] if x["slug"] == k["kanal"])
    return kanal["yt"], f'{kanal["ad"]} YouTube kanalı'


def kaynak_dugme(k, yer):
    adres, metin = kaynak_kanal(k)
    return f'<a class="abone" href="{e(adres)}" target="_blank" rel="noopener" data-yer="{yer}" data-kaynak="{k["slug"]}">{e(metin)}</a>'


def abone_ara(k):
    return ('<aside class="ara"><p>Bu özeti Her Şeyin Bülteni yapay zekâ ile hazırladı. '
            f'Videoların aslı bu kanalda.</p>{kaynak_dugme(k, "makale-ortasi")}</aside>')


def ad_h1(k):
    h = HARF.get(k["slug"], {})
    tek, iki = h.get("tek", [100, 12]), h.get("iki", [[100, 16]] * len(k["satir"]))
    genis = f'<span class="tek" style="--w:{tek[0]};--f:{tek[1]}">{e(k["ad"])}</span>'
    dar = "".join(f'<span style="--w:{w};--f:{f}" data-ad="{e(s)}"></span>' for s, (w, f) in zip(k["satir"], iki))
    return f'<h1 class="dev"><span>{genis}<span class="iki" aria-hidden="true">{dar}</span></span></h1>'


def duvar_satiri(k, d, kok):
    w = HARF.get(k["slug"], {}).get("duvar", [100, 5.1])
    return (f'<li class="kisi" style="{renk(k["renk"])}"><a class="git" href="{kok}{k["yol"]}">'
            f'<span class="isim" style="--w:{w[0]};--f:{w[1]}">{e(k["ad"])}</span><span class="tez">{e(d["ust"]["tez"])}</span></a>'
            f'{"" if k.get("tanitim") else serit(d["anlar"])}</li>')


# Siteden bir sayfaya gidip dönen okur üstteki iki kutuyu kaldığı karede bulur. Yer, kişinin ya da konunun adresiyle hatırlanır, sıra değişse de şaşmaz.
# Site yeni açılınca ya da yenilenince ilk kareden başlar. Kareyi site.js saklar, burada sayfa çizilmeden açılır ki ilk kare görünüp kaybolmasın.
KALDIGI = """<script>try{var n=performance.getEntriesByType("navigation")[0],t=n&&n.type;
if(t=="back_forward"||t=="navigate"&&document.referrer.indexOf(location.origin+"/")==0)["kisi","konu"].forEach(function(b){
var s=JSON.parse(sessionStorage.getItem("hsb-"+b)),k=document.querySelector(".kutu-"+b);if(!s)return;
[].forEach.call(k.querySelectorAll(".sahne li"),function(x){if(x.querySelector("a").getAttribute("href")==s[0]){k.querySelector(".sahne .acik").classList.remove("acik");x.classList.add("acik")}})})}catch(e){}</script>"""

# Ana sayfa her açılışta aşağıdaki yorumcu listesini yeni bir rastgele sırayla dizer, sitenin kendi kanalı hep başta kalır. Üstteki kutu tarih sırasındadır, karışmaz.
# Sayfa çizilmeden çalışsın diye HTML'nin içinde durur. Geri tuşuyla dönünce sıra korunur, okur yerini kaybetmez.
KARISTIR = """<script>function diz(s){var u=document.querySelector(s),l=[].slice.call(u.children),y=function(x){return x.querySelector("a").getAttribute("href")};
if(!window.sira){try{var n=performance.getEntriesByType("navigation")[0];if(n&&n.type=="back_forward")sira=JSON.parse(sessionStorage.getItem("hsb-sira"))}catch(e){}
if(!window.sira){sira=l.map(y);for(var i=sira.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1)),t=sira[i];sira[i]=sira[j];sira[j]=t}}
try{sessionStorage.setItem("hsb-sira",JSON.stringify(sira))}catch(e){}}
l.sort(function(a,b){return (y(b)=="her-seyin-bulteni/")-(y(a)=="her-seyin-bulteni/")||sira.indexOf(y(a))-sira.indexOf(y(b))}).forEach(function(x){u.appendChild(x)})}
diz("#yorumcular .duvar")</script>"""


# Ana sayfanın üstündeki büyük kutu: "kutu-kisi" ya da "kutu-konu". Öteki yanında küçük kalır. Yer değiştirmek için bu satır yeter.
ANA_KUTU = "kutu-kisi"
NUMARA = 20  # Kutuların altındaki numaralar, ilk bu kadar kişiye ya da konuya doğrudan götürür
# Ekranın kısa olup olmadığı sayfa açılırken bir kez ölçülür, yalnız ekran eni değişince (telefon çevrilince) yenilenir.
EKRAN = """<script>(function(){var k=document.documentElement,en=0;function o(){if(Math.abs(innerWidth-en)<50)return;en=innerWidth;k.classList.toggle("kisa",innerHeight<=780);k.classList.toggle("cok-kisa",innerHeight<=720)}k.classList.add("js");o();addEventListener("resize",o)})()</script>
"""


def trend(slug):
    """Konunun trend puanı: son 7 günde o konuda konuşan ayrı kişi sayısı. Kutudaki sıra da buna göredir."""
    return f"{len(KONUSANLAR[slug])}🔥"


def kutu(kimlik, baslik, ne, secenekler, kareler):
    """Ana sayfanın üstündeki kutu. Kendiliğinden geçmez, okur iki yandaki oklarla, numaralarla ya da listeden ilerler. Kareler üst üste durur, bu yüzden geçişte boyu değişmez. Seçim ve düğmeler site.js çalışınca görünür."""
    liste = "".join(f'<li role="option" id="{kimlik}-{n}" data-yol="{adres}"{r.get("trend", "")} style="--h:{r["h"]}">{e(ad)}</li>' for n, (ad, adres, r) in enumerate(secenekler))
    adlar = re.findall(r'<(?:a class="s-ad"|h3[^>]*><a)[^>]*>(.*?)</a>', kareler)[:NUMARA]
    numaralar = f'<ol class="s-no" style="--adet:{len(adlar)}" aria-label="İlk {len(adlar)} {ne}" hidden>' + "".join(f'<li><button type="button" aria-label="{n}, {ad}" title="{ad}">{n}</button></li>' for n, ad in enumerate(adlar, 1)) + "</ol>" if adlar else ""
    ipucu = "İsim yazın" if kimlik == "kutu-kisi" else "Konu yazın"
    return f"""<section class="kutu {kimlik} {"buyuk" if kimlik == ANA_KUTU else "kucuk"}" aria-label="{baslik}"><div class="kutu-ust"><h2>{'<span class="hashtag">#trend</span> konular' if kimlik == "kutu-konu" else baslik}</h2>
<input hidden type="text" role="combobox" aria-label="{baslik} listesinde arayın" aria-expanded="false" aria-autocomplete="list" aria-controls="{kimlik}-liste" placeholder="Arayın, seçin" data-ipucu="{ipucu}" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="go">
<div class="secenek" hidden><ul role="listbox" id="{kimlik}-liste" aria-label="{baslik}">{liste}</ul><p role="status"></p><button type="button" class="talep-ac" hidden></button></div></div>
<button type="button" class="s-ok" data-adim="-1" aria-label="Önceki {ne}" hidden><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M12.5 3 5.5 10l7 7"/></svg></button>
<div class="sahne"><ul>{kareler}</ul><span class="sayac" hidden></span></div>
<button type="button" class="s-ok" data-adim="1" aria-label="Sonraki {ne}" hidden><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M7.5 3l7 7-7 7"/></svg></button>{numaralar}</section>"""


def kutu_ozeti(c, ad):
    """Kartın kutuya sığan ilk cümlesi, kısaysa ikincisiyle. Bağlantı cümlenin sonunda, metnin içinde durur, en çok ikidir."""
    anlar = [m[0].strip() for m in gunluk.AN.finditer(c["metin"])]
    duz = re.sub(r"\s+", " ", gunluk.AN.sub("\x00", gunluk.YOK.sub("", c["metin"]))).strip()
    cumle = re.split(r"(?<!\bDr\.)(?<!\bProf\.)(?<!\bDoç\.)(?<=[.!?”\x00])\s+(?=[A-ZÇĞİÖŞÜ“])", duz)
    iki = " ".join(cumle[:2])
    metin = iki if len(iki.split()) <= 26 else cumle[0]
    sayi = metin.count("\x00")
    for a in anlar[:sayi or 1]:  # seçilen cümlede an yoksa hemen sonrakinin anı konur
        metin = metin.replace("\x00", " " + a, 1) if sayi else metin + " " + a
    return kart_metni(metin, c["gun"], ad)


def ozet_ani(slug, veriler, kisiler):
    """"2026 özeti" karesinin bağlantısı, videonun gerçek tarihiyle. Kaynak: kaynak/ozet-an.txt"""
    for x in (KOK / "kaynak/ozet-an.txt").read_text("utf-8").splitlines():
        alan = [y.strip() for y in x.split("|")]
        if alan[0] != slug:
            continue
        if "@" not in alan[-1]:  # sondaki konu, ozet_konusu() okur
            alan.pop()
        kim, (vid, sn) = alan[-2], alan[-1].split("@")
        a = next((a for a in veriler[kim]["anlar"] if (a[3], str(a[4])) == (vid, sn)), None)
        if not a:
            sys.exit(f"ozet-an.txt {slug}: {vid}@{sn} {kim} sayfasında yok")
        ad = kisiler[kim]["ad"]
        bosluk = " " if len(alan) == 3 else "&nbsp;"  # adlı bağlantı uzundur, satıra kendi başına geçebilsin
        return (f'{bosluk}<a class="an" {an_nitelik(f"{ad}: {a[0]}", *a[1:])} aria-label="{e(ad)}: {e(a[0])}, videoyu bu andan izleyin">'
                f'{e(ad) + ", " if len(alan) == 3 else ""}{gun(a[1], a[2])}</a>')
    sys.exit(f"ozet-an.txt: {slug} için satır yok")


def ozet_konusu(slug):
    """"2026 özeti" karesindeki videonun konusu: kaynak/ozet-an.txt satırının sonu, yoksa boş."""
    return next((a[2] for a in ([y.strip() for y in x.split("|")] for x in (KOK / "kaynak/ozet-an.txt").read_text("utf-8").splitlines()) if a[0] == slug and len(a) == 3 and "@" in a[1]), "")


def konu_etiketi(slug, r):
    """Yorumcunun adının yanındaki etiket. Yalnızca Konular kutusundaki bir konu, oradaki adıyla. Konusu olmayan videoda etiket çıkmaz."""
    if not slug:
        return ""
    x = next((x for x in KONULAR if x["slug"] == slug), None) or sys.exit(f"ozet-an.txt: konu sayfası yok, {slug}")
    if slug not in KUTUDA:
        return ""
    return f' <a class="s-kon{" ters" if r["a"] == r["o"] else ""}" href="{x["yol"]}" aria-label="Konusu: {e(x["ust"]["ad"])}">{e(x["ust"]["ad"])}</a>'


def kutu_gunu(g):
    return f'<time datetime="{g.isoformat()}">{gun_adi(g, g.year != GUNLER[0]["gun"].year)}</time>'


def sahne(kisiler, veriler):
    """Yorumcuların en son yorumu, başta sitenin kendi kanalı, sonra en yeniden en eskiye. Aynı günün içinde kutudaki 12 konudan birine giren videolar öndedir (ANA_SIRA). Hiç kartı olmayanlar 2026 özetiyle en sondadır."""
    son = {}
    for n, c in enumerate(ANA_SIRA):
        son.setdefault(c["kim"], (n, c))
    li = ""
    for i, k in enumerate(sorted(kisiler, key=lambda k: (k["slug"] != KENDI, son[k["slug"]][0] if k["slug"] in son else len(KARTLAR)))):
        if k["slug"] in son:
            c = son[k["slug"]][1]
            orta = (f'<span class="s-gun">{kutu_gunu(c["gun"])}<span{" class=dar-yok" if k["slug"] == KENDI else ""}>, {gunluk.BOLUM[c["bolum"]]}</span>{", sitenin kendi kanalı" if k["slug"] == KENDI else ""}</span><span class="s-tez">{e(c["baslik"])}</span>'
                    f'<span class="s-ozet">{kutu_ozeti(c, k["ad"])}</span>')
            oku, konu = "Son videolarını okuyun", c["konu"]
        else:
            orta = f'<span class="s-gun">2026 özeti</span><span class="s-tez uzun">{e(veriler[k["slug"]]["ust"]["tez"])}{ozet_ani(k["slug"], veriler, {k["slug"]: k})}</span>'
            oku, konu = "Özetin tamamı", ozet_konusu(k["slug"])
        li += (f'<li style="{renk(k["renk"])}"{" class=acik" if i == 0 else ""}><div class="s-ic"><div class="s-ust"><a class="s-ad" href="{k["yol"]}">{e(k["ad"])}</a>{konu_etiketi(konu, k["renk"])}</div>'
               f'<span class="s-orta">{orta}</span><span class="s-oku">{oku}</span></div></li>')
    return kutu("kutu-kisi", "YouTube Yayıncıları", "yayıncı", [(k["ad"], k["yol"], k["renk"]) for k in sorted(kisiler, key=kisi_sirasi)], li)


def tarih(slug, metin):
    oz = hashlib.sha1(metin.encode()).hexdigest()[:12]
    t = TARIH.setdefault(slug, {"yayin": BUGUN, "degisim": BUGUN, "oz": oz})
    if t["oz"] != oz:
        t.update(degisim=BUGUN, oz=oz)
    return t


def tarih_yazi(iso):
    y, a, g = iso.split("-")
    return f"{gun(g, a)} {y}"


YAYINCI = {"@type": "Organization", "@id": SITE["kok"] + "#yayinci", "name": "Her Şeyin Bülteni", "url": SITE["kok"],
           "logo": {"@type": "ImageObject", "url": SITE["kok"] + "varlik/simge-192.png", "width": 192, "height": 192},
           "sameAs": [SITE["kanal"]]}


def yapisal(*ogeler):
    """Arama motorları için schema.org verisi."""
    veri = json.dumps({"@context": "https://schema.org", "@graph": ogeler}, ensure_ascii=False, separators=(",", ":"))
    return f'<script type="application/ld+json">{veri.replace("</", "<\\/")}</script>'


def paylasim(slug):
    """Paylaşım görseli. Yeni açılan sayfanınki kart.js çalışana kadar ana sayfanınkidir."""
    return f'varlik/kart/{slug if (KOK / "varlik/kart" / f"{slug}.jpg").exists() else "ana"}.jpg'


def makale_verisi(k, ust, t, kisiler):
    adres = SITE["kok"] + k["yol"]
    tur = "Organization" if k["tur"] == "kanallar" else "TVSeries" if k.get("program") else "Person"
    konu = {"@type": tur, "name": k["ad"]}
    if k.get("yt"):
        konu["sameAs"] = [k["yt"]]
    return yapisal(
        {"@type": "Article", "@id": adres + "#makale", "headline": (f'{k["ad"]}: son videoları' if k.get("tanitim") else f'{k["ad"]} 2026 değerlendirmesi: {ust["baslik"]}')[:110],
         "description": ust["ozet"], "inLanguage": "tr", "mainEntityOfPage": adres, "about": konu,
         "image": [f'{SITE["kok"]}{paylasim(k["slug"])}'], "datePublished": t["yayin"], "dateModified": t["degisim"],
         "author": {"@id": YAYINCI["@id"]}, "publisher": {"@id": YAYINCI["@id"]}},
        YAYINCI,
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Ana sayfa", "item": SITE["kok"]},
            {"@type": "ListItem", "position": 2, "name": k["ad"], "item": adres}]})


def sira_adi(ad):
    return ["aâbcçdefgğhıiîjklmnoöpqrsştuüvwxyz ".find(h) for h in ad.replace("I", "ı").replace("İ", "i").lower()]


def kisi_sirasi(k):
    """İsim listelerinin sırası: sitenin kendi kanalı, sonra alfabe."""
    return k["slug"] != KENDI, sira_adi(k["ad"])


# Konu araması: <article> içeren her sayfa ve konu sayfaları (main.konu-govde) sayfa() içinden geçerken dizine kendiliğinden girer.
# "sayfa": [yol, ad, zemin rengi, yazı rengi], "parca": [sayfa sırası, id, başlık, metin]. dizin_yaz() bunları varlik/arama/ içine böler, site.js arama açılınca yükler.
DIZIN = {"sayfa": [], "parca": []}


def dizinle(yol, ad, icerik, r):
    """Makalenin paragraf, madde ve alıntılarına id verir, metinlerini arama dizinine ekler."""
    no, bas = len(DIZIN["sayfa"]), ""
    once = len(DIZIN["parca"])

    def duz(x):
        x = re.sub(r'(?:&nbsp;|\s)*<a class="(?:an|oyna|devam)".*?</a>|<span class="etiket">.*?</span>', "", x, flags=re.S)
        x = x.replace("</h4>", ". </h4>")
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip()

    def isle(m):
        nonlocal bas
        x, etiket = m.group(0), m.group(1)
        if etiket == "aside" or 'class="tarih"' in x or 'class="konu-not"' in x:
            return x
        if etiket in ("h2", "h3"):
            bas = duz(re.sub(r'<span class="ay">.*?</span>', "", x))
            return x
        ic_bas = re.search(r"<h3>(.*?)</h3>", x, re.S) if etiket == "li" else None  # haftalık sayfada madde başlığı kişinin adı
        metin = duz(x.replace(ic_bas.group(0), "") if ic_bas else x)
        if etiket == "figure":
            soz = re.search(r"<blockquote>(.*?)</blockquote>", x, re.S)
            metin = f"“{duz(soz.group(1))}”" if soz else metin
        if not metin:
            return x
        var = re.match(r'<\w+[^>]*\sid="([^"]+)"', x)
        kimlik = var.group(1) if var else f"m{len(DIZIN['parca']) - once + 1}"
        DIZIN["parca"].append([no, kimlik, duz(ic_bas.group(1)) if ic_bas else bas, metin])
        return x if var else x.replace(f"<{etiket}", f'<{etiket} id="{kimlik}"', 1)

    yeni = re.sub(r'<article\b.*?</article>|<main [^>]*class="konu-govde[^"]*".*?</main>', lambda a: re.sub(r"<(aside|h2|h3|figure|li|p)\b.*?</\1>", isle, a.group(0), flags=re.S), icerik, flags=re.S)
    if len(DIZIN["parca"]) > once:
        DIZIN["sayfa"].append([yol, ad, r["h"], r["o"]])
    return yeni


def dizin_yaz():
    """Dizini parçalara böler: kişi ve konu sayfaları birkaç genel dosyada, günlük yorumlar ay ay ayrı dosyada.

    Site büyüdükçe ilk aramada inen veri büyümesin diye site.js genel parçaları ve son iki ayı yükler, eskiler düğmeyle gelir.
    """
    kume, toplam = {}, 0
    parcalar = {}
    for no, *geri in DIZIN["parca"]:
        parcalar.setdefault(no, []).append(geri)
    for no, s in enumerate(DIZIN["sayfa"]):
        if no not in parcalar:
            continue
        m = re.match(r"arsiv/(\d{4})/(\d\d)/\d\d/$", s[0])
        ad = f"gunluk-{m[1]}-{m[2]}" if m else f"genel-{toplam // 220_000 + 1}"
        if not m:
            toplam += sum(len(x[-1]) for x in parcalar[no])
        kume.setdefault(ad, []).append((s, parcalar[no]))
    klasor = KOK / "varlik" / "arama"
    shutil.rmtree(klasor, ignore_errors=True)
    klasor.mkdir()
    satir = lambda l: ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in l)
    for ad, l in kume.items():
        (klasor / f"{ad}.json").write_text(f'{{"sayfa":[\n{satir(s for s, _ in l)}\n],"parca":[\n{satir([n, *x] for n, (_, p) in enumerate(l) for x in p)}\n]}}\n', "utf-8")
    liste = {"genel": [a for a in kume if a.startswith("genel")], "gunluk": sorted((a for a in kume if a.startswith("gunluk")), reverse=True)}
    (klasor / "liste.json").write_text(json.dumps(liste) + "\n", "utf-8")


def arama(kok):
    """Arama penceresi. İsim listesi HTML'de hazır durur, konu sonuçlarını site.js varlik/arama/ dizininden getirir."""
    adlar = {k["slug"]: k["ad"] for k in VERI["kanallar"]}
    oge = []
    for k in KAYITLAR:
        alt = "Kanal" if k["tur"] == "kanallar" else adlar.get(k.get("kanal"), "")
        ek = f'<span>{e(alt)}</span>' if alt else ""
        oge.append(f'<li style="{renk(k["renk"])}"><a href="{kok}{k["yol"]}"><b>{e(k["ad"])}</b>{ek}</a></li>')
    return f"""<dialog class="arama" aria-label="Arama" data-kok="{kok or "./"}"><form method="dialog"><input type="search" placeholder="İsim ya da konu" aria-label="YouTube yayıncısı adı ya da konu" autocomplete="off" spellcheck="false" enterkeyhint="go"><button type="submit" value="kapat" formnovalidate>Kapatın</button></form>
<p class="yok" role="status"></p><button type="button" class="talep-ac" hidden>Yeni kişi eklenmesini talep edin</button><div class="liste"><ul class="adlar">{"".join(oge)}</ul><ul class="konular" aria-label="Sayfalarda geçen yerler"></ul><button type="button" class="eski-ara" hidden>Daha eski günlerde de arayın</button></div></dialog>"""


BULTEN_AC = '<button type="button" class="bulten-ac" hidden>Haftalık bülten</button>' if SITE.get("bulten") else ""


def onay_seridi(kok):
    """İlk ziyarette altta çıkan bilgilendirme. "Anladım" denince bir daha görünmez, ölçümü açıp kapatmaz."""
    olcum = " Bu site ziyaretleri ölçmek için Google Analytics kullanır." if GA else ""
    return f"""<section class="onay" aria-label="Bilgilendirme" hidden><p><b>Bu site bağımsızdır.</b> İçerikler, herkese açık videolardan hazırlanmış özet ve değerlendirmelerdir. Adı geçen kişilerle resmî bağı yoktur.{olcum} <a href="{kok}yasal-uyari/">Yasal uyarı</a></p><div><button type="button">Anladım</button></div></section>"""


def bulten(kok):
    """Haftalık bülten kaydı. Bülten henüz çıkmıyor, metin bunu açıkça söylemeli. Ne zaman açılacağına site.js karar verir."""
    f = SITE.get("bulten")
    if not f:
        return ""
    return f"""<dialog class="bulten" aria-labelledby="bulten-ad" data-form="{f["adres"].split("/")[-2]}"><div class="bulten-ust"><h2 id="bulten-ad">Haftalık bülten yakında başlıyor</h2><button type="button" data-kapat aria-label="Pencereyi kapatın"><svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="M3 3l14 14M17 3L3 17" stroke="currentColor" stroke-width="3" fill="none"/></svg></button></div>
<form novalidate><p>YouTube yayıncılarının o hafta konuştuklarını kısa özetlerle e-postanıza göndereceğiz. Bülten henüz çıkmıyor. Adresinizi bırakırsanız başladığında size de göndeririz.</p>
<label>E-posta adresiniz<input type="email" name="{f["eposta"]}" autocomplete="email" inputmode="email" maxlength="254" spellcheck="false" required></label>
<label class="izin"><input type="checkbox" name="{f["onay"]}" value="Haftalık bülteni e-postayla almak istiyorum." required><span>Haftalık bülteni e-postayla almak istiyorum.</span></label>
<div class="tuzak" aria-hidden="true"><label>Boş bırakın<input data-tuzak tabindex="-1" autocomplete="off"></label></div>
<div class="bulten-dugme"><button type="submit">Kaydolun</button><button type="button" data-kapat>Şimdi değil</button></div>
<p class="bulten-durum" role="status"></p>
<p class="bulten-not">Kayıt zorunlu değil. Adresinizi yalnızca bu bülten için kullanırız, istediğiniz zaman sildirebilirsiniz. <a href="{kok}yasal-uyari/#bulten">Ayrıntılar</a></p></form></dialog>"""


def talep():
    """Aranan kişi ya da konu bulunamayınca açılan pencere. Görüş kutusuyla aynı forma yazar, sayfa alanında "Yeni kişi talebi" görünür."""
    f = SITE.get("form")
    if not f:
        return ""
    return f"""<dialog class="bulten talep" aria-labelledby="talep-ad" data-form="{f["adres"].split("/")[-2]}"><div class="bulten-ust"><h2 id="talep-ad" tabindex="-1" autofocus>Yeni kişi talebi</h2><button type="button" data-kapat aria-label="Pencereyi kapatın"><svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true"><path d="M3 3l14 14M17 3L3 17" stroke="currentColor" stroke-width="3" fill="none"/></svg></button></div>
<form novalidate><input type="hidden" name="{f["sayfa"]}" data-sayfa>
<label><span data-etiket>Kimi ekleyelim?</span><input name="{f["siradaki"]}" data-aranan maxlength="200" autocomplete="off" required></label>
<label>Eklemek istedikleriniz (isteğe bağlı)<textarea name="{f["gorus"]}" rows="3" maxlength="2000"></textarea></label>
<label>Adınız (isteğe bağlı)<input name="{f["ad"]}" maxlength="100" autocomplete="name"></label>
<div class="tuzak" aria-hidden="true"><label>Boş bırakın<input data-tuzak tabindex="-1" autocomplete="off"></label></div>
<label class="izin"><input type="checkbox" required><span>Robot değilim</span></label>
<div class="bulten-dugme"><button type="submit">Gönderin</button><button type="button" data-kapat>Vazgeçin</button></div>
<p class="bulten-durum" role="status"></p>
<p class="bulten-not">Talebiniz yalnızca Her Şeyin Bülteni’ne gelir. Hepsini okuruz ama her talebi ekleyemeyebiliriz. Talepler Google Forms ile kaydedilir.</p></form></dialog>"""


def yasal_uyari():
    kayit = """<h2 id="bulten">Haftalık bülten</h2>
<p>Bülten penceresine adresinizi yazmanız isteğe bağlıdır, yazmazsanız site aynı şekilde çalışır. Bülten henüz yayımlanmıyor, şimdilik yalnızca başladığında almak isteyenlerin adreslerini topluyoruz.</p>
<p>Kaydolduğunuzda e-posta adresinizi, verdiğiniz onayı ve kayıt zamanını saklarız. Bunları yalnızca haftalık bülteni göndermek için kullanırız, kimseyle paylaşmaz ve sitede yayımlamayız. Kayıtlar Google Forms ile alınır ve Google’ın yurt dışında da bulunabilen sunucularında, yalnızca bizim açabildiğimiz bir hesapta tutulur.</p>
<p>Onayınızı istediğiniz zaman geri alabilirsiniz. Bunun için <a href="../#gorus">ana sayfadaki formdan</a> silinmesini istediğiniz adresi yazın, kaydınızı sileriz. Bülten başladığında her e-postada abonelikten çıkma bağlantısı da olacak. Bülteni başlatmaktan vazgeçersek bütün adresleri sileriz.</p>
<p>Pencereyi kapattığınız ya da kaydolduğunuz bilgisi yalnızca kendi tarayıcınızda saklanır, böylece pencere her sayfada yeniden açılmaz.</p>""" if SITE.get("bulten") else ""
    cerez = f"""<h2 id="cerezler">Çerezler ve ölçüm</h2>
<p>Hangi sayfaların okunduğunu görmek ve siteyi geliştirmek için Google Analytics kullanıyoruz. Bu araç siteyi açtığınızda çalışır ve tarayıcınıza “_ga” ile başlayan çerezler bırakır. Ziyaret ettiğiniz sayfalar, cihaz ve tarayıcı türünüz, yaklaşık konumunuz gibi bilgiler Google tarafından işlenir. Alttaki şeritte yer alan “Anladım” düğmesi yalnızca bilgilendirmeyi kapatır, ölçümü açıp kapatmaz.</p>
<p>Ölçülmek istemiyorsanız tarayıcınızın ayarlarından bu sitenin çerezlerini engelleyebilir ya da <a href="https://tools.google.com/dlpage/gaoptout?hl=tr" target="_blank" rel="noopener">Google Analytics devre dışı bırakma eklentisini</a> kurabilirsiniz. Site aynı şekilde çalışır.</p>
<p>Daha önce bu sitede “Reddediyorum” dediyseniz kararınız geçerlidir. Aynı tarayıcıda, site verilerini silmediğiniz sürece Analytics yüklenmez.</p>
<p>Bir sayfadan ana sayfaya döndüğünüzde kutular kaldığınız yerden açılsın diye son gördüğünüz YouTube yayıncısı ve konu yalnızca kendi tarayıcınızda, sekme açık kaldığı sürece tutulur.</p>""" if GA else ""
    return f"""<main id="icerik" class="yasal"><h1>Yasal uyarı</h1>
<h2>Bu site bağımsızdır</h2>
<p>Her Şeyin Bülteni, adı geçen kişi ve kanallardan bağımsız hazırlanır. Onlarla resmî bir bağı, ortaklığı ya da temsil ilişkisi yoktur. Sayfalar onlar tarafından hazırlanmadı ya da onaylanmadı. Kişi ve kanal adları yalnızca kimin sözünden bahsedildiğini belirtmek için geçer.</p>
<h2 id="yapay-zeka">İçerikler nasıl hazırlandı?</h2>
<p>Makaleler, YouTube’da herkese açık olarak yayımlanmış videolardan yararlanılarak yapay zekâ ile oluşturuldu. Aktarılan görüşler ilgili YouTube yayıncısına, özetler bize aittir. Bir görüşün burada yer alması ona katıldığımız anlamına gelmez.</p>
<p>Yapay zekâ hata yapabilir. Bu yüzden metinlerde yanlış ya da eksik aktarılmış bir bilgi veya söz bulunabilir. Metin ile video arasında fark varsa video esas alınmalıdır. Kaynağa ulaşabilmeniz için anlatılan anların yanında videonun ilgili saniyesine giden bir bağlantı bulunur.</p>
<h2>Alıntılar ve haklar</h2>
<p>Alıntıları kısa ve az tutuyor, sahibinin adıyla ve kaynak videosuyla birlikte veriyoruz. Videolar sitemize kopyalanmaz, YouTube’un kendi oynatıcısında açılır. Videoların, kapak görsellerinin ve sözlerin hakları sahiplerine aittir.</p>
<h2>Tavsiye değildir</h2>
<p>Sayfalar bilgilendirme amaçlıdır. Yatırım, hukuk ya da sağlık tavsiyesi olarak kullanılmamalıdır. Süren soruşturma ve davalardan söz eden bölümler yalnızca YouTube yayıncısının görüşünü aktarır, kimse hakkında suçluluk yargısı içermez.</p>
<h2>Düzeltme ve kaldırma talebi</h2>
<p>Hakkında yazılan ya da hak sahibi olan herkes bir içeriğin düzeltilmesini veya kaldırılmasını isteyebilir. <a href="../#gorus">Ana sayfadaki formdan yazın</a>, ilgili sayfanın adını, talebinizi ve size ulaşabileceğimiz bir adresi ekleyin. Talebi inceler, gerekli düzeltmeyi ya da kaldırmayı yaparız.</p>
{kayit}
{cerez}
<h2>Başka hizmetler</h2>
<p><b>YouTube:</b> Sayfalardaki kapak görselleri YouTube sunucularından gelir. Bir videoyu başlattığınızda YouTube’un oynatıcısı yüklenir ve YouTube kendi çerezlerini kullanabilir. Video açmadığınız sürece oynatıcı yüklenmez.</p>
<p><b>Google Forms:</b> Görüş formuna yazdıklarınız Google Forms ile kaydedilir, yalnızca bize gelir ve sitede yayımlanmaz. Ad vermek zorunlu değildir.</p>
<p><b>GitHub Pages:</b> Site GitHub üzerinde barındırılır. GitHub, güvenlik amacıyla ziyaretçilerin IP adreslerini kaydedebilir.</p>
<p>Bu hizmetler verileri kendi gizlilik kurallarına göre işler: <a href="https://policies.google.com/privacy?hl=tr" target="_blank" rel="noopener">Google ve YouTube</a>, <a href="https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement" target="_blank" rel="noopener">GitHub</a>.</p>
</main>"""


def konu_bag(kok):
    return f'<a href="{kok}konu/">Konular</a>' if KONULAR else ""


def arsiv_bag(kok):
    return f'<a href="{kok}arsiv/">Arşiv</a>' if GUNLER else ""


def haftalik_bag(kok):
    return f'<a href="{kok}haftalik/">Haftalık özet</a>' if HAFTALAR else ""


def sayfa(yol, baslik, ozet, icerik, r, kok, sinif, slug, veri="", t=None, liste_disi=False):
    adres = SITE["kok"] + yol
    if not liste_disi:
        icerik = dizinle(yol, next((k["ad"] for k in KAYITLAR if k["yol"] == yol), baslik.split(": " if yol.startswith("arsiv/") else " | ")[0]), icerik, r)
    kart = paylasim(slug)
    return f"""<!doctype html>
<html lang="tr" style="{renk(r)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(baslik)}</title>
<meta name="description" content="{e(ozet)}">
{'' if yol == "404.html" or liste_disi else f'<link rel="canonical" href="{adres}">'}
<meta property="og:type" content="{'website' if slug == 'ana' else 'article'}"><meta property="og:locale" content="tr_TR">
<meta property="og:site_name" content="Her Şeyin Bülteni"><meta property="og:title" content="{e(baslik)}">
<meta property="og:description" content="{e(ozet)}"><meta property="og:url" content="{adres}">
<meta property="og:image" content="{SITE['kok']}{kart}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="{e(baslik)}">
<meta name="twitter:card" content="summary_large_image"><meta name="robots" content="{"noindex, nofollow" if liste_disi else "max-image-preview:large"}">
{f'<meta property="article:published_time" content="{t["yayin"]}"><meta property="article:modified_time" content="{t["degisim"]}">' if t else ""}
<meta name="theme-color" content="{r['h']}">
<link rel="icon" href="{kok}favicon.ico" sizes="48x48"><link rel="icon" href="{kok}varlik/simge-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="{kok}varlik/simge-telefon.png">
<link rel="preload" href="{kok}varlik/yazi/anybody-latin-standard-normal.woff2" as="font" type="font/woff2" crossorigin>
{EKRAN if 'class="kutular"' in icerik else ""}<link rel="stylesheet" href="{kok}varlik/site.css?{SURUM}">
{DOGRULAMA}
{veri}
</head>
<body class="{sinif}">
<a class="atla" href="#icerik">İçeriğe geçin</a>
{onay_seridi(kok)}
<header class="tepe"><a class="marka" href="{kok or './'}">Her Şeyin Bülteni</a>
<nav aria-label="Ana">{f'<a href="{kok}">Ana sayfa</a>' if sinif == "sayfa" else ""}<a href="{kok}#yorumcular">YouTube yayıncıları</a><a class="n-kanal" href="{kok}#kanallar">Kanallar</a>{konu_bag(kok)}{haftalik_bag(kok)}{arsiv_bag(kok)}</nav><button type="button" class="ara-ac" aria-label="Arama" aria-haspopup="dialog"><svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8" cy="8" r="5.5"/><path d="M12 12l6 6"/></svg>Arama</button>{abone("ust", "Her Şeyin Bülteni kanalı") if sinif == "anasayfa" else ""}</header>
{icerik}
<footer class="dip"><div><p class="buyuk">Her Şeyin Bülteni</p>{abone("dip")}{eve(kok) if sinif == "sayfa" else ""}</div>
<div><p><b>Bu site bağımsızdır.</b> Burada adı geçen kişi ve kanallarla resmî bir bağı yoktur, sayfalar onlar tarafından hazırlanmadı ya da onaylanmadı. Görüşler ilgili YouTube yayıncısına aittir, özetler bizimdir. <b>İçerikler yapay zekâ ile oluşturuldu,</b> hata ya da eksik içerebilir. Alıntılar videolardan derlendi, videoların hakları sahiplerinindir.</p>
<p><b>Düzeltme ya da kaldırma talebi:</b> Bir içeriğin düzeltilmesini ya da kaldırılmasını istiyorsanız <a href="{"" if 'id="gorus"' in icerik else "/"}#gorus">formdan yazın</a>. Sayfanın adını ve size ulaşabileceğimiz bir adresi ekleyin.</p>
<p class="dip-yasal">{konu_bag(kok)}{haftalik_bag(kok)}{arsiv_bag(kok)}<a href="{kok}yasal-uyari/">Yasal uyarı ve çerezler</a>{BULTEN_AC}</p></div></footer>
{arama(kok)}
{bulten(kok)}{talep()}
{eve(kok, "yuzen") if sinif == "sayfa" else ""}
<script src="{kok}varlik/site.js?{SURUM}" data-analitik="{GA}" defer></script>
</body></html>
"""


def gorus_kutusu(konu):
    """Google Forms'a yazan görüş kutusu. kisiler.json içinde site.form yoksa hiç basılmaz."""
    f = SITE.get("form")
    if not f:
        return ""
    return f"""<section class="gorus" id="gorus"><div class="gorus-ust"><h2>Siz ne düşünüyorsunuz?</h2>
<p>Yazdıklarınız yalnızca Her Şeyin Bülteni’ne gelir. YouTube yayıncısına iletilmez, sitede yayımlanmaz.</p></div>
<form method="post" data-form="{e(f["adres"].split("/e/")[1].split("/")[0])}">
<input type="hidden" name="{f["sayfa"]}" value="{e(konu)}">
<label class="genis">Görüşünüz<textarea name="{f["gorus"]}" rows="4" maxlength="4000" required></textarea></label>
<label>Sıradaki YouTube yayıncısı kim olsun?<input name="{f["siradaki"]}" maxlength="200" autocomplete="off"></label>
<label>Adınız (isteğe bağlı)<input name="{f["ad"]}" maxlength="100" autocomplete="name"></label>
<div class="tuzak" aria-hidden="true"><label>Bu alanı boş bırakın<input data-tuzak tabindex="-1" autocomplete="off"></label></div>
<label class="genis robot"><input type="checkbox" required><span>Robot değilim</span></label>
<button type="submit">Gönderin</button><p class="gorus-durum" role="status"></p>
<p class="gorus-not">Görüşler Google Forms ile kaydedilir.<noscript> Göndermek için tarayıcınızda JavaScript açık olmalı.</noscript></p></form></section>"""


def eve(kok, sinif=""):
    return (f'<a class="eve {sinif}" href="{kok}"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M9 3 2 10l7 7M2.5 10H19"/></svg>Ana sayfa</a>')


def oynatici(anlar, dock=False, kok="", k=None, hafta=None, ilk=None):
    ilk = ilk or next((a for a in anlar if a[0] != "Alıntı"), anlar[0]) if anlar else None
    alt = "" if dock or k and k.get("tanitim") else serit(anlar, "ufak", hafta)  # yalnız günlük yorumu olanlarda yıl şeridi yok
    if k:
        alt += '<div class="cagri"><p>Videonun yayımlandığı kanal</p>' + kaynak_dugme(k, "video-alti") + "</div>"
    ad, g, a, vid, sn, *yil = ilk or ("", 1, 1, "", 0)
    ev = "" if dock else eve(kok)
    return f"""<div class="sabit" id="oynatici" data-v="{vid}" data-s="{sn}" data-g="{gun(g, a, *yil)}" data-t="{e(ad)}">
{ev}<div class="ekran"><button class="baslat" type="button" aria-label="Videoyu bu andan oynat"><span></span></button><div id="yt"></div><p class="hata" hidden></p></div>
<div class="kunye"><p aria-live="polite"><strong class="k-ad">{e(ad)}</strong><span class="k-gun">{gun(g, a, *yil)}, {dakika(sn)}</span></p>
<div class="dugmeler"><button type="button" class="geri" aria-label="Önceki an">Önceki</button><button type="button" class="ileri" aria-label="Sonraki an">Sonraki</button><a class="disari" target="_blank" rel="noopener" href="https://www.youtube.com/watch?v={vid}&amp;t={sn}s">YouTube’da açın</a><button type="button" class="kapat">Kapatın</button></div></div>
{alt}</div>"""


def yaz(yol, metin):
    hedef = KOK / yol / "index.html"
    hedef.parent.mkdir(parents=True, exist_ok=True)
    hedef.write_text(metin, "utf-8")


def olaylar(kisiler, kok=""):
    ham = (KAYNAK / "icerik" / "_olaylar.txt")
    if not ham.exists():
        return ""
    parca = []
    for blok in ham.read_text("utf-8").strip().split("\n# "):
        ust, *sozler = [s for s in blok.lstrip("# ").splitlines() if s.strip()]
        baslik, aciklama = (x.strip() for x in ust.split("|"))
        sozler = sorted((s for s in sozler if AN.search(s)[1] in kisiler), key=lambda s: kisi_sirasi(kisiler[AN.search(s)[1]]))
        li = []
        for s in sozler:
            m = AN.search(s)
            slug, g, a, vid, sn = m.groups()
            k = kisiler[slug]
            soz = s[2:m.start()].strip().strip('"')
            li.append(f'<li style="{renk(k["renk"])}"><a class="oyna" {an_nitelik(k["ad"] + ", " + baslik, g, a, vid, sn)} aria-label="{e(k["ad"])}, bu sözü videodan izleyin"></a>'
                      f'<blockquote>{e(soz)}</blockquote><p><a href="{kok}{k["yol"]}">{e(k["ad"])}</a>, {gun(g, a)}</p></li>')
        parca.append(f'<section class="olay"><h3>{e(baslik)}</h3><p class="ac">{e(aciklama)}</p><ul>{"".join(li)}</ul></section>')
    return "".join(parca)


def farklar(kisiler):
    """Kişi sayfalarının altındaki üçer kart: aynı olaya farklı bakan isimler (_farklar.txt)."""
    metin = re.sub(r"\A(#.*\n)+", "", (KAYNAK / "icerik" / "_farklar.txt").read_text("utf-8"))
    sonuc = {}
    for blok in re.split(r"\n\s*\n", metin.strip()):
        konu, olay, *gorusler = [x.strip() for x in blok.splitlines()]
        gorusler = [tuple(x.strip() for x in g.split(":", 1)) for g in gorusler]
        if len(gorusler) != 2 or any(slug not in kisiler for slug, _ in gorusler):
            sys.exit(f"_farklar.txt: iki tanınan isim bekleniyor, {konu}")
        bir, iki = gorusler
        for ben, oteki in ((bir, iki), (iki, bir)):
            sonuc.setdefault(ben[0], []).append((konu.lstrip("# "), olay, ben[1], *oteki))
    return sonuc


def fark_kutusu(k, uclu, kisiler, kok):
    li = "".join(
        f'<li style="{renk(kisiler[slug]["renk"])}"><h3>{e(konu)}</h3><p>{e(olay)}</p>'
        f'<div><h4>{e(k["ad"])}</h4><p>{e(benim)}</p></div>'
        f'<div><h4>{e(kisiler[slug]["ad"])}</h4><p>{e(onun)}</p></div>'
        f'<a href="{kok}{kisiler[slug]["yol"]}">{e(kisiler[slug]["ad"])} özetini okuyun</a></li>'
        for konu, olay, benim, slug, onun in uclu)
    return f'<section class="farklar"><h2>Aynı yıla farklı bakanlar</h2><ul>{li}</ul></section>'


HAFTA_RENK = {"h": "#ff3b30", "o": "#1b0000", "a": "#1b0000", "b": "#ffffff", "p": "#fff5f3", "i": "#1f0806", "l": "#b3140b"}


def hafta_ana():
    """Ana sayfada en yeni haftalık özete giden bölüm."""
    if not HAFTALAR:
        return ""
    s = HAFTALAR[0]
    return (f'<section class="hafta-ana" style="{renk(HAFTA_RENK)}"><a href="{s["yol"]}"><p>Haftalık özet, {e(s["kisa"])}</p>'
            f'<h2>{e(s["ust"]["baslik"])}</h2><p class="tez">{e(s["ust"]["tez"])}</p><span>Kim ne konuştu, okuyun</span></a></section>')


def hafta_sayfasi(s, kisiler, onceki=None, sonraki=None):
    """Bir haftanın sayfasını yazar, tarihlerini döndürür. Listelenmeyen sayı dizine, aramaya, sitemap'e ve tarih.json'a girmez."""
    kok, ust = "../../", s["ust"]
    if bilinmeyen := {*haftalik.AD.findall(s["konular"]), *(x for x, _ in s["kisiler"])} - kisiler.keys():
        sys.exit(f'{s["slug"]}: tanınmayan isim {", ".join(sorted(bilinmeyen))}')
    metin, anlar = makale(s["konular"], {"ad": ""})
    metin = haftalik.AD.sub(lambda m: f'<a class="kim" href="{kok}{kisiler[m[1]]["yol"]}">{e(kisiler[m[1]]["ad"])}</a>', metin)
    satirlar = []
    for slug, yazi in sorted(s["kisiler"], key=lambda x: kisi_sirasi(kisiler[x[0]])):
        k = kisiler[slug]
        yazi = haftalik.AN.sub(lambda m: f'<{k["ad"]}: {m[0][1:]}', yazi)  # oynatıcıda kimin konuştuğu görünsün
        satirlar.append(f'<li id="{slug}" style="{renk(k["renk"])}"><h3><a href="{kok}{k["yol"]}">{e(k["ad"])}</a></h3><p>{satir_ici(yazi, anlar)}</p></li>')
    t = {"yayin": ust.get("yayin", BUGUN), "degisim": BUGUN} if s["liste_disi"] else tarih(s["slug"], json.dumps([ust, metin, satirlar], ensure_ascii=False))
    gecis = "".join(f'<a href="{kok}{x["yol"]}">{ad}: {e(x["kisa"])}</a>' for ad, x in (("Önceki hafta", onceki), ("Sonraki hafta", sonraki)) if x)
    baslik = f'Haftalık özet, {s["ad"]}'
    ic = f"""<div class="giris haftalik"><h1 style="--f:{min(12, 128 / len(s["kisa"])):.2f}">{e(s["kisa"])}</h1>
<div class="ozet"><div><p class="tez">{e(ust["tez"])}</p><p class="bizden">Bu özeti Her Şeyin Bülteni yapay zekâ ile hazırladı. Cümleler bizim, görüşler YouTube yayıncılarının.</p></div>
<p class="kapsam">Bu hafta yayımlanan videolardan derlendi.{"" if s["liste_disi"] else ' <a href="../">Bütün haftalar</a>'}</p></div>
{serit(anlar, hafta=s["gunler"])}<p class="ipucu" aria-hidden="true">Her çizgi bir gün. Dokunun, o günün videosu açılsın.</p></div>
<main class="govde" id="icerik"><aside class="video" aria-label="Video">{oynatici(anlar, kok=kok, hafta=s["gunler"])}</aside>
<article><h2 class="baslik">{e(ust["baslik"])}</h2>
{metin}
<h2 id="kim-ne-konustu">Kim ne konuştu?</h2>
<ul class="hafta-kisiler">{"".join(satirlar)}</ul>
<p class="tarih">Yayın: <time datetime="{t["yayin"]}">{tarih_yazi(t["yayin"])}</time>{f', güncelleme: <time datetime="{t["degisim"]}">{tarih_yazi(t["degisim"])}</time>' if t["degisim"] != t["yayin"] else ""}</p>
{f'<nav class="gecis" aria-label="Haftalar">{gecis}</nav>' if gecis else ""}</article></main>
{gorus_kutusu(baslik)}"""
    if s["liste_disi"]:
        yaz(s["yol"], sayfa(s["yol"], baslik + " | Her Şeyin Bülteni", ust["ozet"], ic, HAFTA_RENK, kok, "sayfa", "ana", t=t, liste_disi=True))
        return t
    adres = SITE["kok"] + s["yol"]
    veri = yapisal(
        {"@type": "Article", "@id": adres + "#makale", "headline": f'{baslik}: {ust["baslik"]}'[:110], "description": ust["ozet"],
         "inLanguage": "tr", "mainEntityOfPage": adres, "image": [f'{SITE["kok"]}varlik/kart/{s["slug"]}.jpg'],
         "about": [{"@type": "Person" if kisiler[x]["tur"] == "yorumcular" and not kisiler[x].get("program") else "Organization", "name": kisiler[x]["ad"]} for x, _ in s["kisiler"]],
         "datePublished": t["yayin"], "dateModified": t["degisim"], "author": {"@id": YAYINCI["@id"]}, "publisher": {"@id": YAYINCI["@id"]}},
        YAYINCI,
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i, "name": ad, "item": SITE["kok"] + y}
            for i, (ad, y) in enumerate((("Ana sayfa", ""), ("Haftalık özetler", "haftalik/"), (s["ad"], s["yol"])), 1)]})
    yaz(s["yol"], sayfa(s["yol"], baslik + " | Her Şeyin Bülteni", ust["ozet"], ic, HAFTA_RENK, kok, "sayfa", s["slug"], veri, t))
    return t


def haftalar(kisiler):
    """haftalik/ dizinini ve her haftanın sayfasını yazar, sitemap için (yol, değişiklik günü) listesi döndürür."""
    for s in haftalik.sayilar(haftalik.LISTE_DISI):
        hafta_sayfasi(s, kisiler)
    if not HAFTALAR:
        return []
    adresler = []
    for n, s in enumerate(HAFTALAR):
        t = hafta_sayfasi(s, kisiler, HAFTALAR[n + 1] if n + 1 < len(HAFTALAR) else None, HAFTALAR[n - 1] if n else None)
        adresler.append((s["yol"], t["degisim"]))
    li = "".join(f'<li><a href="../{s["yol"]}"><span>{e(s["ad"])}</span><b>{e(s["ust"]["baslik"])}</b><p>{e(s["ust"]["tez"])}</p></a></li>' for s in HAFTALAR)
    ic = f"""<main id="icerik"><div class="giris haftalik"><h1 style="--f:10.5">Hafta hafta</h1>
<div class="ozet"><p class="tez">YouTube yayıncıları o hafta ne konuştu? Her haftanın kısa özeti burada, anlatılan anlar videolarına bağlı.</p></div></div>
<ul class="haftalar">{li}</ul></main>"""
    yaz("haftalik/", sayfa("haftalik/", "Haftalık özetler | Her Şeyin Bülteni", "YouTube yayıncıları bu hafta ne konuştu? Hafta hafta kısa özetler ve o ana açılan videolar.",
                          ic, HAFTA_RENK, "../", "sayfa", HAFTALAR[0]["slug"]))
    return [("haftalik/", max(g for _, g in adresler)), *adresler]


KONU_RENK = {"h": "#111214", "o": "#ffffff", "a": "#ff3b30", "b": "#1b0000", "p": "#f3f4f6", "i": "#111214", "l": "#c4160c"}


def konusanlar(x):
    """Konuda görüşü olan herkes: sayfadaki sorularda ya da günlük kartlarda."""
    return list(dict.fromkeys([*(g[0] for s in x["sorular"] for g in s["gorusler"]), *(c["kim"] for c in KARTLAR if c["konu"] == x["slug"])]))


def konu_seridi(x, kisiler):
    """Konuda görüşü olanların renkleri. Siyah zeminde kaybolacak kadar koyu olanlarda kişinin vurgu rengi kullanılır."""
    renkler = [kisiler[g]["renk"] for g in konusanlar(x)]
    acik = lambda h: sum(int(h[i:i + 2], 16) * a for i, a in ((1, .3), (3, .59), (5, .11))) > 45
    return "".join(f'<i style="background:{r["h"] if acik(r["h"]) else r["a"]}"></i>' for r in renkler)


def konu_kutulari(liste, kisiler, kok, capa=""):
    """Konu adı, altında o konuda konuşanların renkleri."""
    return "".join(f'<li><a href="{kok}{x["yol"]}{capa}"><b>{e(x["ust"]["ad"])}</b>'
                   f'<span aria-hidden="true">{konu_seridi(x, kisiler)}</span></a></li>' for x in liste)


KONU_KUTU = {"h": "#f3f4f6", "o": "#111214", "a": "#111214", "b": "#ffffff"}


def konu_sirasi(acik=True):
    """Gündemdeki konular (acik=False: önceki konular), KONULAR düzeninde: en çok konuşulan önce. İlk KUTU_KONU tanesi ana sayfadaki kutudadır."""
    return sorted((x for x in KONULAR if (x["slug"] in ACIK) == acik), key=lambda x: x["slug"] not in KUTUDA)


def konu_ana(kisiler, veriler):
    """Ana sayfadaki #trend konular kutusu: en çok konuşulan KUTU_KONU konu. Kutuya girmeyenler kutunun listesinde durur, gündemde olmayanlar arşiv diye."""
    if not KUTUDA:
        return ""
    son = {x["slug"]: [(n, c) for n, c in enumerate(KARTLAR) if c["konu"] == x["slug"]] for x in KONULAR}
    kutular = ""
    for i, x in enumerate(konu_sirasi()[:len(KUTUDA)]):
        kartlar = [c for _, c in son[x["slug"]]]
        c, kim = kartlar[0], {}
        for y in kartlar:
            kim.setdefault(y["kim"], y)
        ust = f'<span class="s-gun"><span class="on">Son video </span>{kutu_gunu(c["gun"])}</span>'
        ham = gunluk.harman()[x["slug"]][1]
        metin = e(gunluk.AN.sub("\x00", ham))
        for g in kim:  # konuşanların adı kalın yazılır
            metin = metin.replace(e(kisiler[g]["ad"]), f'<b>{e(kisiler[g]["ad"])}</b>', 1)
        for m in list(gunluk.AN.finditer(ham))[:2]:  # sözün söylendiği an, yalnız dakikasıyla
            sahip = next(y for y in kartlar if m[0].strip() in y["metin"])
            a = kart_anlari(m[0], sahip["gun"])[0]
            etiket = f'{kisiler[sahip["kim"]]["ad"]}: {a[0]}'
            metin = metin.replace("\x00", f'&nbsp;<a class="an" {an_nitelik(etiket, *a[1:])} aria-label="{e(etiket)}, videoyu bu andan izleyin">{dakika(a[4])}</a>', 1)
        metin = f'<p class="harman">{metin.replace(chr(0), "")}</p>'
        secilen, baslik = [(g, gun_yolu(y["gun"])) for g, y in basta(kim.items(), lambda y: y[0])[:3]], "En son konuşanlar"
        adlar = "".join(f'<a style="{renk(kisiler[g]["renk"])}" href="{yol}#{g}">{e(kisiler[g]["ad"])}</a>' for g, yol in secilen)
        kutular += (f'<li style="{renk(KONU_KUTU)}"{" class=acik" if i == 0 else ""}><h3{" class=uzun" if len(x["ust"]["ad"]) > 20 else ""}><a href="{x["yol"]}">{e(x["ust"]["ad"])}</a> <span class="trend" role="img" aria-label="Trend puanı {len(KONUSANLAR[x["slug"]])}: son 7 günde bu konuda konuşan kişi sayısı" title="Son 7 günde {len(KONUSANLAR[x["slug"]])} kişi konuştu">{trend(x["slug"])}</span></h3>'
                    f'<div class="s-orta">{ust}{metin}</div><div class="konusan"><span>{baslik}</span>{adlar}</div>'
                    f'<span class="s-oku">Görüşleri okuyun</span><div class="renkler" aria-hidden="true">{konu_seridi(x, kisiler)}</div></li>')
    return kutu("kutu-konu", "Trend Konular", "konu", [(x["ust"]["ad"] + ("" if x["slug"] in ACIK else " (arşiv)"), x["yol"], {"h": KONU_RENK["a"], "trend": f' data-trend="{trend(x["slug"])}"' if x["slug"] in ACIK else ""}) for x in konu_sirasi() + konu_sirasi(False)], kutular)


def kisi_konulari(k, kisiler, kok):
    """Kişi sayfasının altında, o kişinin görüşünün geçtiği konular."""
    liste = [x for x in konu_sirasi() + konu_sirasi(False) if k["slug"] in konusanlar(x)]
    return (f'<section class="konu-bag"><h2>{e(iyelik(k["ad"]))} görüşünün geçtiği konular</h2>'
            f'<ul>{konu_kutulari(liste, kisiler, kok, "#" + k["slug"])}</ul></section>') if liste else ""


def konu_karti(gorus, kisiler, kok, kimlik):
    kim, metin, anlar, bolum = gorus
    k = kisiler[kim]
    tek = len({(a[1], a[2]) for a in anlar})  # aynı günden iki an varsa dakikaları da yazılır, yoksa ayırt edilmez
    baglar = "".join(
        f'<a class="an" {an_nitelik(k["ad"] + ": " + a[0], *a[1:])} aria-label="{e(k["ad"])}, {e(a[0])}: {gun(a[1], a[2])} videosunu bu andan izleyin">{gun(a[1], a[2])}{", " + dakika(a[4]) if tek < len(anlar) else ""}</a>'
        for a in anlar)
    return (f'<li{kimlik} style="{renk(k["renk"])}"><h3>{e(k["ad"])}</h3><p>{e(metin)}</p>'
            f'<div>{f"<span>{baglar}</span>" if baglar else ""}<a class="devam" href="{kok}{k["yol"]}{f"#bolum-{bolum}" if bolum else ""}">Sayfasında okuyun</a></div></li>')


def konu_sayfalari(kisiler, govdeler):
    """konu/ dizinini ve konu sayfalarını yazar, sitemap için (yol, değişiklik günü) listesi döndürür."""
    adresler, kok = [], "../../"
    for x in KONULAR:
        ust, gorulen, sorular = x["ust"], set(), []
        for n, s in enumerate(x["sorular"], 1):
            li = []
            for g in s["gorusler"]:
                li.append(konu_karti(g, kisiler, kok, "" if g[0] in gorulen else f' id="{g[0]}"'))
                gorulen.add(g[0])
            sorular.append(f'<section class="soru" id="soru-{n}"><h2>{e(s["soru"])}</h2><p class="ac">{e(s["baglam"])}</p>'
                           f'<ul class="s{len(li)}">{"".join(li)}</ul></section>')
        akis, kartli = konu_akisi(x["slug"], kisiler, kok, gorulen)
        t = tarih("konu-" + x["slug"], json.dumps([ust, x["giris"], x["sorular"], *(c for c in KARTLAR if c["konu"] == x["slug"])], ensure_ascii=False, default=str))
        adlar = "".join(f'<li style="{renk(kisiler[g]["renk"])}"><a href="#{g}">{e(kisiler[g]["ad"])}</a></li>'
                        for g in sorted(gorulen | kartli, key=lambda g: kisi_sirasi(kisiler[g])))
        diger = "".join(f'<li style="{renk(kisiler[g]["renk"])}"><a href="{kok}{kisiler[g]["yol"]}#bolum-{i}"><b>{e(kisiler[g]["ad"])}</b><span>{e(ad)}</span></a></li>'
                        for g, i, ad in sorted(konular.degenler(x, govdeler), key=lambda d: kisi_sirasi(kisiler[d[0]])))
        diger = f'<section class="degen"><h2>Bu konu şu sayfalarda da geçiyor</h2><ul>{diger}</ul></section>' if diger else ""
        icindekiler = "".join(f'<li><a href="#soru-{n}">{e(s["soru"])}</a></li>' for n, s in enumerate(x["sorular"], 1))
        guncel = f', güncelleme: <time datetime="{t["degisim"]}">{tarih_yazi(t["degisim"])}</time>' if t["degisim"] != t["yayin"] else ""
        icindekiler = f'<nav aria-label="Bu sayfadaki sorular"><ol>{icindekiler}</ol></nav>' if icindekiler else ""
        arsivde = "" if x["slug"] in ACIK else '<p class="bizden">Bu konu şu an gündemde değil, sayfası arşivde duruyor.</p>'
        giris = f'<div class="konu-giris"><h2>{e(ust["baslik"])}</h2><p>{e(x["giris"])}</p></div>'
        ic = f"""<div class="giris konu"><h1 style="--f:{min(10, 132 / len(ust["ad"])):.2f}">{e(ust["ad"])}</h1>
<div class="ozet"><div><p class="tez">{e(ust["tez"])}</p><p class="bizden">Bu sayfayı Her Şeyin Bülteni yapay zekâ ile hazırladı. Cümleler bizim, görüşler YouTube yayıncılarının.</p>{arsivde}</div>
{icindekiler}</div></div>
<nav class="adlar" aria-label="Bu sayfada görüşü olanlar"><ul>{adlar}</ul></nav>
<main id="icerik" class="konu-govde">{akis + giris if sorular else giris + akis}
{"".join(sorular)}
<p class="konu-not">{e(ust["not"] + " ") if ust.get("not") else ""}Yayın: <time datetime="{t["yayin"]}">{tarih_yazi(t["yayin"])}</time>{guncel}</p></main>
{diger}
<section class="konu-bag"><h2>Gündemdeki diğer konular</h2><ul>{konu_kutulari([y for y in konu_sirasi() if y is not x], kisiler, kok)}</ul></section>
{gorus_kutusu(ust["ad"])}
<aside class="dok" aria-label="Video" hidden>{oynatici([], True)}</aside>"""
        adres = SITE["kok"] + x["yol"]
        veri = yapisal(
            {"@type": "Article", "@id": adres + "#makale", "headline": f'{ust["ad"]}: {ust["baslik"]}'[:110], "description": ust["ozet"],
             "inLanguage": "tr", "mainEntityOfPage": adres, "image": [f'{SITE["kok"]}varlik/kart/konu-{x["slug"]}.jpg'],
             "about": {"@type": "Thing", "name": ust["ad"]},
             "mentions": [{"@type": "Person" if kisiler[g]["tur"] == "yorumcular" and not kisiler[g].get("program") else "Organization", "name": kisiler[g]["ad"]} for g in sorted(gorulen | kartli)],
             "datePublished": t["yayin"], "dateModified": t["degisim"], "author": {"@id": YAYINCI["@id"]}, "publisher": {"@id": YAYINCI["@id"]}},
            YAYINCI,
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i, "name": ad, "item": SITE["kok"] + y}
                for i, (ad, y) in enumerate((("Ana sayfa", ""), ("Konular", "konu/"), (ust["ad"], x["yol"])), 1)]})
        yaz(x["yol"], sayfa(x["yol"], f'{ust["ad"]}: YouTube yayıncıları ne diyor?', ust["ozet"], ic, KONU_RENK, kok, "sayfa", "konu-" + x["slug"], veri, t))
        # Konunun adı aranınca sayfanın kendisi en üstte çıkar (site.js "icerik" kaydına öncelik verir).
        DIZIN["sayfa"][-1][1] = f'Konu: {ust["ad"]}'
        DIZIN["parca"].append([len(DIZIN["sayfa"]) - 1, "icerik", ust["baslik"], f'{ust["ad"]}. {ust["tez"]}'])
        adresler.append((x["yol"], t["degisim"]))
    if not KONULAR:
        return []
    li = {True: "", False: ""}
    for x in konu_sirasi() + konu_sirasi(False):
        renkler = {g: kisiler[g]["renk"]["h"] for g in konusanlar(x)}
        serit_ = "".join(f'<i style="background:{r}"></i>' for r in renkler.values())
        li[x["slug"] in ACIK] += f'<li><a href="../{x["yol"]}"><b>{e(x["ust"]["ad"])}</b><p>{e(x["ust"]["tez"])}</p><span aria-hidden="true">{serit_}</span></a></li>'
    ic = f"""<main id="icerik"><div class="giris konu"><h1 style="--f:10">Konu konu</h1>
<div class="ozet"><p class="tez">Bir konu seçin, YouTube yayıncılarının o konudaki görüşlerini yan yana okuyun. En çok YouTube yayıncısının konuştuğu konular başta durur.</p></div></div>
<ul class="konular">{li[True]}</ul>{f'<h2 class="onceki-konular">Önceki konular</h2><ul class="konular">{li[False]}</ul>' if li[False] else ""}</main>"""
    yaz("konu/", sayfa("konu/", "Konular | Her Şeyin Bülteni", "Ekonomi, İran savaşı, Suriye, yapay zekâ ve daha fazlası: YouTube yayıncılarının görüşleri konu konu, yan yana.",
                       ic, KONU_RENK, "../", "sayfa", "ana"))
    return [("konu/", max(g for _, g in adresler)), *adresler]


def gun_yolu(g):
    return f"arsiv/{g:%Y/%m/%d}/"


def gun_adi(g, yil=False):
    return f"{g.day} {AYLAR[g.month - 1]}" + (f" {g.year}" if yil else "")


def kart_anlari(metin, g):
    """Metindeki video anları, yılıyla birlikte."""
    return [(*a, g.year - (int(a[2]) > g.month)) for a in gunluk.AN.findall(metin)]


def kart_metni(metin, g, ad, tarihli=False):
    """İşaretleri oynat bağlantısına çevirir. Kartın günü belli olduğu için dakika yazılır, başka günün videosunda tarih."""
    def bag(m):
        a = kart_anlari(m[0], g)[0]
        ayni = (int(a[1]), int(a[2])) == (g.day, g.month)
        etiket = f"{ad}: {a[0]}"
        return (f'&nbsp;<a class="an" {an_nitelik(etiket, *a[1:])} aria-label="{e(etiket)}, videoyu bu andan izleyin">'
                f'{gun(a[1], a[2]) if tarihli or not ayni else dakika(a[4])}</a>')
    cikti, son = [], 0
    metin = gunluk.YOK.sub("", metin)
    for m in gunluk.AN.finditer(metin):
        cikti += [e(metin[son:m.start()]), bag(m)]
        son = m.end()
    return "".join(cikti) + e(metin[son:])


def kart(c, kisiler, kok, ust="kim", yan="bolum", kimlik=False):
    """Bir kişinin bir gündeki yorumu. ust: şeritte kişi mi gün mü yazsın, yan: sağdaki küçük etiket."""
    k, b = kisiler[c["kim"]], gunluk.BOLUM[c["bolum"]]
    g = f'<a href="{kok}{gun_yolu(c["gun"])}#{c["kim"]}">{gun_adi(c["gun"], c["gun"].year != GUNLER[0]["gun"].year)}</a>'
    bas = g if ust == "gun" else f'<span><a href="{kok}{k["yol"]}">{e(k["ad"])}</a>{"<small>Sitenin kendi kanalı</small>" if c["kim"] == KENDI else ""}</span>'
    sag = g if yan == "gun" else f'<a href="{kok}akis/{c["bolum"]}/">{b}</a>'
    etiket = "li" if ust == "kim" else "div"  # ust="kanal": kanal sayfasında kişi adı yazar, liste değildir
    # Her sayfada videonun en önemli iki anı, metnin içinde
    metin = gunluk.AN.sub(lambda m: m[0] if m[0].strip() in gunluk.iki_isaret(c) else "", c["metin"])
    return (f'<{etiket} class="kart"{f""" id="{c["kim"]}" """.rstrip() if kimlik else ""} style="{renk(k["renk"])}"><h3>{bas}</h3><span class="etiket">{sag}</span>'
            f'<h4>{e(c["baslik"])}</h4><p>{kart_metni(metin, c["gun"], k["ad"])}</p></{etiket}>')


def bolum_secimi(kok, secili=""):
    """Akışın üstündeki bölümler. Her biri kendi sayfasına gider."""
    var = {c["bolum"] for c in KARTLAR}
    li = f'<li><a href="{kok or "./"}#son-yorumlar"{" aria-current=page" if not secili else ""}>Hepsi</a></li>'
    li += "".join(f'<li><a href="{kok}akis/{b}/"{" aria-current=page" if b == secili else ""}>{ad}</a></li>' for b, ad in gunluk.BOLUM.items() if b in var)
    return f'<nav class="bolumler" aria-label="Bölümler"><ul>{li}</ul></nav>'


def gun_konusu(x, kisiler, kok):
    """Bir soru, altında yan yana görüşler."""
    li = "".join(f'<li style="{renk(kisiler[s]["renk"])}"><h3><a href="{kok}{kisiler[s]["yol"]}">{e(kisiler[s]["ad"])}</a></h3>'
                 f'<b class="gorus-gun">{gun_adi(gunluk.gorus_gunu(m, x["gun"]))}</b><p>{kart_metni(m, gunluk.gorus_gunu(m, x["gun"]), kisiler[s]["ad"])}</p></li>' for s, m in x["gorusler"])
    return (f'<section class="soru gun-konu"><h2>{e(x["soru"])}</h2><p class="ac">{e(x["baglam"])}</p>'
            f'<ul class="s{len(x["gorusler"])}">{li}</ul></section>')


def gun_konulari(kisiler, en_cok=4, gun_sayisi=4):
    """Ana sayfadaki konular: son birkaç günün en yenileri, en çok kişinin konuştuğundan en aza doğru. Sayı, bağlı olduğu konunun son 7 gündeki kişi sayısıdır, konusu yoksa buradaki görüş sayısı."""
    son = GUNLER[0]["gun"]
    liste = [x for g in GUNLER if (son - g["gun"]).days < gun_sayisi for x in g["konular"]]
    liste = sorted(liste, key=lambda x: max(gunluk.gorus_gunu(m, x["gun"]) for _, m in x["gorusler"]), reverse=True)[:en_cok]
    liste.sort(key=lambda x: -max(len(KONUSANLAR.get(x["konu"], ())), len(x["gorusler"])))
    if not liste:
        return ""
    baslik = "Günün konuları" if all(x["gun"] == son for x in liste) else "Son günlerin konuları"
    return f'<section class="gun-konular" aria-label="{baslik}"><h2 class="bolum-bas">{baslik}</h2>{"".join(gun_konusu(x, kisiler, "") for x in liste)}</section>'


def gun_gun(kartlar, kisiler, kok):
    """Kartları günlere ayırır, her günün başında tarihi durur."""
    cikti = []
    for g in dict.fromkeys(c["gun"] for c in kartlar):
        cikti.append(f'<section class="gun"><h3 class="gun-bas"><a href="{kok}{gun_yolu(g)}">{gun_adi(g, g.year != GUNLER[0]["gun"].year)}</a></h3>'
                     f'<ul class="kartlar">{"".join(kart(c, kisiler, kok) for c in kartlar if c["gun"] == g)}</ul></section>')
    return "".join(cikti)


AKIS_BOYU = 20


def kendi_basta(kisiler):
    """Sitenin kendi kanalının en yeni kartı akışın başında, gerçek tarihiyle. Zaten son günün kartıysa o günün başında durur."""
    if not KENDI_SON or KENDI_SON["gun"] == KARTLAR[0]["gun"]:
        return ""
    return f'<ul class="kartlar tek">{kart(KENDI_SON, kisiler, "", yan="gun")}</ul>'


def ana_akis(kisiler):
    return (f'<section id="son-yorumlar" class="akis" aria-label="Son videolardan"><h2 class="bolum-bas">Son videolardan</h2>{bolum_secimi("")}'
            f'{kendi_basta(kisiler)}{gun_gun([c for c in ANA_SIRA if c is not KENDI_SON or not kendi_basta(kisiler)][:AKIS_BOYU], kisiler, "")}<p class="daha"><a href="arsiv/">Daha eski videolardan</a></p></section>')


def eski_liste(kartlar, kisiler, kok, adli=False):
    """Katlanmış eski yorumlar, ay ay: gün ve başlık, günün sayfasındaki karta gider."""
    cikti = []
    for y, a in dict.fromkeys((c["gun"].year, c["gun"].month) for c in kartlar):
        li = "".join(f'<li><a href="{kok}{gun_yolu(c["gun"])}#{c["kim"]}"><b>{gun_adi(c["gun"])}{", " + e(kisiler[c["kim"]]["ad"]) if adli else ""}</b> {e(c["baslik"])}</a></li>'
                     for c in kartlar if (c["gun"].year, c["gun"].month) == (y, a))
        cikti.append(f'<details class="eski"><summary>{AYLAR[a - 1]} {y}</summary><ul>{li}</ul></details>')
    return "".join(cikti)


KISI_KART = 5


def kart_listesi(k):
    """Kişinin kartları. Özeti olmayan kanalın sayfasında o kanalda konuşanların kartları durur."""
    if k["tur"] == "kanallar" and k.get("tanitim"):
        uye = {y["slug"] for y in VERI["yorumcular"] if y.get("kanal") == k["slug"]}
        return [c for c in KARTLAR if c["kim"] in uye]
    return [c for c in KARTLAR if c["kim"] == k["slug"]]


def kisi_akisi(k, kisiler, kok):
    """Kişi sayfasının başında son yorumlar. <aside> olduğu için arama dizinine girmez, kartlar günün sayfasında dizinlenir."""
    c, kanal = kart_listesi(k), k["tur"] == "kanallar"
    if not c:
        return ""
    eski = eski_liste(c[KISI_KART:], kisiler, kok)
    return (f'<aside class="son-yorum" aria-label="Son videolardan"><h2>Son videolardan</h2>{"".join(kart(x, kisiler, kok, "kanal" if kanal else "gun", "gun" if kanal else "bolum") for x in c[:KISI_KART])}'
            f'{f"<h3>Daha eski videolardan</h3>{eski}" if eski else ""}</aside>{"" if k.get("tanitim") else """<p class="yil-bas">2026 özeti</p>"""}')


KONU_KART = 6


def konu_akisi(slug, kisiler, kok, sorulu):
    """Konu sayfasının başında her kişinin o konudaki son yorumu, öncekiler katlı. Yanında bu listede duranlar döner. sorulu: aşağıdaki sorularda görüşü olanlar, kimlik orada kalır."""
    c = [x for x in KARTLAR if x["konu"] == slug]
    if not c:
        return "", set()
    son = {}
    for x in c:  # KARTLAR en yeniden en eskiye sıralı
        son.setdefault(x["kim"], x)
    son = basta(son.values(), lambda x: x["kim"])
    son = [x for n, x in enumerate(son) if n < KONU_KART or x["kim"] not in sorulu]  # aşağıda görüşü olmayanın yeri hep burasıdır
    eski = eski_liste([x for x in c if x not in son], kisiler, kok, True)
    return (f'<aside class="akis konu-akis" aria-label="Son videolardan"><h2 class="bolum-bas">Son videolardan</h2><ul class="kartlar">{"".join(kart(x, kisiler, kok, yan="gun", kimlik=x["kim"] not in sorulu) for x in son)}</ul>'
            f'{f"""<div class="eskiler"><h3>Daha önce ne dediler?</h3>{eski}</div>""" if eski else ""}</aside>{"""<p class="yil-bas">2026’da konuşulanlar</p>""" if sorulu else ""}', {x["kim"] for x in son})


def takvim(yil, kok):
    """Yılın ayları, yorum olan günler bağlantılı."""
    cikti = []
    for a in sorted({g["gun"].month for g in GUNLER if g["gun"].year == yil}, reverse=True):
        gunler = sorted((g for g in GUNLER if (g["gun"].year, g["gun"].month) == (yil, a)), key=lambda g: g["gun"])
        li = "".join(f'<li><a href="{kok}{gun_yolu(g["gun"])}" aria-label="{gun_adi(g["gun"], True)}">{g["gun"].day}</a></li>' for g in gunler)
        cikti.append(f'<section class="ay-kutu"><h2><a href="{kok}arsiv/{yil}/{a:02}/">{AYLAR[a - 1]} {yil}</a></h2><ul>{li}</ul></section>')
    return f'<div class="takvim">{"".join(cikti)}</div>'


def kirinti(*adimlar):
    return {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": ad, "item": SITE["kok"] + y} for i, (ad, y) in enumerate((("Ana sayfa", ""), *adimlar), 1)]}


def arsiv(kisiler, veriler):
    """arsiv/ (yıllar), arsiv/2026/, arsiv/2026/12/, arsiv/2026/12/31/ ve akis/<bölüm>/ sayfaları. Sitemap için (yol, gün) listesi döndürür."""
    dok = f'<aside class="dok" aria-label="Video" hidden>{oynatici([], True)}</aside>'
    bas = lambda ad, tez, f=10: f'<div class="giris konu"><h1 style="--f:{f}">{e(ad)}</h1><div class="ozet"><p class="tez">{tez}</p></div></div>'
    not_ = "Cümleler bizim, görüşler YouTube yayıncılarının."
    adresler, gun_t = [], {}
    for n, g in enumerate(GUNLER):
        d, yol, kok = g["gun"], gun_yolu(g["gun"]), "../../../../"
        ad = gun_adi(d, True)
        t = gun_t[d] = tarih(f"gun-{d}", json.dumps([g["konular"], g["kartlar"]], ensure_ascii=False, default=str))
        komsu = "".join(f'<a href="{kok}{gun_yolu(GUNLER[i]["gun"])}">{y}: {gun_adi(GUNLER[i]["gun"])}</a>' for y, i in (("Önceki gün", n + 1), ("Sonraki gün", n - 1)) if 0 <= i < len(GUNLER))
        isimler = list(dict.fromkeys(kisiler[c["kim"]]["ad"] for c in g["kartlar"]))
        ozet = f'{ad}: {", ".join(isimler[:4])}{" ve diğer YouTube yayıncıları" if len(isimler) > 4 else ""} o gün ne konuştu? Kısa özetler ve o ana açılan videolar.'
        ic = f"""{bas(gun_adi(d), f"YouTube yayıncıları {ad} günü ne konuştu? {not_}")}
<main id="icerik" class="konu-govde akis">{"".join(gun_konusu(x, kisiler, kok) for x in g["konular"])}
<h2 class="bolum-bas">Kim ne konuştu?</h2><ul class="kartlar">{"".join(kart(c, kisiler, kok, kimlik=True) for c in g["kartlar"])}</ul>
<nav class="gecis" aria-label="Günler">{komsu}<a href="../">{AYLAR[d.month - 1]} {d.year}</a></nav></main>
{gorus_kutusu(ad)}{dok}"""
        veri = yapisal({"@type": "CollectionPage", "@id": SITE["kok"] + yol, "url": SITE["kok"] + yol, "name": f"{ad}: YouTube yayıncıları ne konuştu?", "inLanguage": "tr",
                        "datePublished": t["yayin"], "dateModified": t["degisim"], "publisher": {"@id": YAYINCI["@id"]}}, YAYINCI,
                       kirinti(("Arşiv", "arsiv/"), (str(d.year), f"arsiv/{d.year}/"), (f"{AYLAR[d.month - 1]} {d.year}", f"arsiv/{d:%Y/%m}/"), (ad, yol)))
        yaz(yol, sayfa(yol, f"{ad}: YouTube yayıncıları ne konuştu? | Her Şeyin Bülteni", ozet, ic, KONU_RENK, kok, "sayfa", "ana", veri, t))
        adresler.append((yol, t["degisim"]))
    for y, a in dict.fromkeys((g["gun"].year, g["gun"].month) for g in GUNLER):
        yol, kok, ad = f"arsiv/{y}/{a:02}/", "../../../", f"{AYLAR[a - 1]} {y}"
        gunler = [g for g in GUNLER if (g["gun"].year, g["gun"].month) == (y, a)]
        li = "".join(f'<section class="ay-gun"><h2><a href="{kok}{gun_yolu(g["gun"])}">{gun_adi(g["gun"])}</a></h2><ul>' + "".join(
            f'<li style="{renk(kisiler[c["kim"]]["renk"])}"><a href="{kok}{gun_yolu(g["gun"])}#{c["kim"]}"><b>{e(kisiler[c["kim"]]["ad"])}</b><span>{e(c["baslik"])}</span></a></li>' for c in g["kartlar"]) + "</ul></section>" for g in gunler)
        ic = f'{bas(ad, "Gün gün, kim ne konuştu? Bir başlık seçin, özetini okuyun.")}<main id="icerik">{li}<nav class="gecis" aria-label="Arşiv"><a href="../">{y} arşivi</a></nav></main>'
        yaz(yol, sayfa(yol, f"{ad}: YouTube yayıncıları ne konuştu? | Her Şeyin Bülteni", f"{ad} boyunca YouTube yayıncıları gün gün ne konuştu? Başlıklar, kısa özetler ve o ana açılan videolar.", ic, KONU_RENK, kok, "sayfa", "ana",
                       yapisal(kirinti(("Arşiv", "arsiv/"), (str(y), f"arsiv/{y}/"), (ad, yol)))))
        adresler.append((yol, max(gun_t[g["gun"]]["degisim"] for g in gunler)))
    yillar = sorted({g["gun"].year for g in GUNLER} | {2026}, reverse=True)
    for y in yillar:
        yol, kok = f"arsiv/{y}/", "../../"
        ek, tez = "", "Günlük özetler, ay ay ve gün gün."
        if y == 2026:  # yıl özetleri: her kişinin o yılı tek sayfada
            tez = "Yılın son günlerinde konuşulanlar gün gün, bütün yılın özeti kişi kişi."
            ek = f"""<section class="yil-duvar"><h2 class="bolum-bas">Kişi kişi 2026</h2><p class="ac">Bir satır seçin, o YouTube yayıncısının 2026’sını okuyun. Renkli çizgiler videolardan alınmış anlar. İsimlerin yanındaki cümleler bizim özetimizdir, kişilerin kendi sözü değildir.</p>
<ul class="duvar">{"".join(duvar_satiri(k, veriler[k["slug"]], kok) for k in KAYITLAR if not k.get("tanitim"))}</ul></section>
<section class="olaylar"><h2>Aynı olay, farklı sözler</h2>{olaylar(kisiler, kok)}</section>"""
        ic = f'{bas(str(y), tez, 20)}<main id="icerik">{takvim(y, kok)}{ek}</main>{dok}'
        yaz(yol, sayfa(yol, f"{y} arşivi: YouTube yayıncıları ne konuştu? | Her Şeyin Bülteni", f"{y} yılında YouTube yayıncıları ne konuştu? Gün gün kısa özetler{' ve kişi kişi yıl özetleri' if ek else ''}.", ic, KONU_RENK, kok, "sayfa", "ana",
                       yapisal(kirinti(("Arşiv", "arsiv/"), (str(y), yol)))))
        adresler.append((yol, max(gun_t[g["gun"]]["degisim"] for g in GUNLER)))
    ic = f'{bas("Arşiv", "Geriye doğru, yıl yıl ve gün gün. Bir gün seçin.")}<main id="icerik">' + "".join(
        f'<section class="yil-kutu"><h2 class="bolum-bas"><a href="{y}/">{y}</a></h2>{takvim(y, "../")}{"""<p class="daha"><a href="2026/">2026 özetleri, kişi kişi</a></p>""" if y == 2026 else ""}</section>' for y in yillar) + "</main>"
    yaz("arsiv/", sayfa("arsiv/", "Arşiv | Her Şeyin Bülteni", "YouTube yayıncılarının günlük videolarından ve 2026’dan özetler: yıl yıl, ay ay, gün gün.", ic, KONU_RENK, "../", "sayfa", "ana"))
    son = max(t["degisim"] for t in gun_t.values())
    adresler.append(("arsiv/", son))
    for b, ad in gunluk.BOLUM.items():
        if not (c := [x for x in KARTLAR if x["bolum"] == b]):
            continue
        yol, kok = f"akis/{b}/", "../../"
        kendi = next((x for x in c if x["kim"] == KENDI), None)
        ic = f"""{bas(ad, f"Bu bölümdeki son videolardan özetler. {not_}", min(10, round(120 / len(ad), 1)))}
<main id="icerik" class="akis">{bolum_secimi(kok, b)}<ul class="kartlar">{"".join(kart(x, kisiler, kok, yan="gun") for x in sorted(c, key=lambda x: x is not kendi)[:30])}</ul><p class="daha"><a href="{kok}arsiv/">Daha eski videolardan</a></p></main>{dok}"""
        yaz(yol, sayfa(yol, f"{ad}: YouTube yayıncıları ne diyor? | Her Şeyin Bülteni", f"{ad} alanında YouTube yayıncılarının son sözleri: kısa özetler ve o ana açılan videolar.", ic, KONU_RENK, kok, "sayfa", "ana"))
        adresler.append((yol, max(gun_t[x["gun"]]["degisim"] for x in c)))
    return adresler


def main():
    if sorunlar := denetim.denetle():
        sys.exit("Telif ve üslup denetimi:\n" + "\n".join(sorunlar))
    hepsi, veriler, govdeler = [], {}, {}
    for tur in ("yorumcular", "kanallar"):
        for k in VERI[tur]:
            yol = KAYNAK / "icerik" / f'{k["slug"]}.txt'
            if k.get("tanitim"):  # 2026 özeti yok, yalnız günlük yorumlar: sayfa ilk kartla kendiliğinden açılır
                if yol.exists():
                    sys.exit(f'{k["slug"]}: hem tanitim hem icerik dosyası var. 2026 özeti yazıldıysa kisiler.json içinden tanitim alanını silin')
                k.update(yol=("kanal/" if tur == "kanallar" else "") + k["slug"] + "/", tur=tur)
                kartlari = kart_listesi(k)
                if not kartlari:
                    print("henüz yorumu yok, sayfası açılmadı:", k["slug"])
                    continue
                kapsam = f'Buradaki ilk özet {gun_adi(kartlari[-1]["gun"], True)} tarihli. Yenileri geldikçe eklenir. {k.get("not", "")}'.strip()
                veriler[k["slug"]] = {"ust": {"tez": k["tanitim"], "kapsam": kapsam, "ozet": f'{k["ad"]} son videolarında ne anlattı? Kısa özetler ve o ana açılan videolar. {k.get("not", "")}'.strip()},
                                      "metin": "", "anlar": [a for c in kartlari for a in kart_anlari(c["metin"], c["gun"])]}
                hepsi.append(k)
                continue
            if not yol.exists():
                print("içerik yok, atlandı:", k["slug"])
                continue
            ust, govde = oku(yol)
            k["yol"] = ("kanal/" if tur == "kanallar" else "") + k["slug"] + "/"
            k["tur"] = tur
            metin, anlar = makale(govde, k)
            veriler[k["slug"]] = {"ust": ust, "metin": metin, "anlar": anlar}
            govdeler[k["slug"]] = govde
            hepsi.append(k)
    KAYITLAR[:] = sorted(hepsi, key=lambda k: (k["tur"] == "kanallar", kisi_sirasi(k)))
    hepsi = list(KAYITLAR)
    kisiler = {k["slug"]: k for k in hepsi}
    yorumcular = [k for k in hepsi if k["tur"] == "yorumcular"]
    kanallar = [k for k in hepsi if k["tur"] == "kanallar"]

    if sorunlar := konular.bagla(KONULAR, govdeler):
        sys.exit("Konu sayfaları:\n" + "\n".join(sorunlar))
    for s in (s for x in KONULAR for s in x["sorular"]):
        s["gorusler"] = basta(s["gorusler"], lambda y: y[0])

    if sorunlar := gunluk.denetle(GUNLER, kisiler, {x["slug"] for x in KONULAR}) or gunluk.harman_denetle(GUNLER, kisiler, KUTUDA):
        sys.exit("Günlük yorumlar:\n" + "\n".join(sorunlar))

    for eski in KOK.glob("*/index.html"):
        shutil.rmtree(eski.parent)
    for ad in ("kanal", "arsiv", "akis"):
        shutil.rmtree(KOK / ad, ignore_errors=True)

    fark = farklar(kisiler)
    if eksik := [k["slug"] for k in yorumcular if not k.get("tanitim") and len(fark.get(k["slug"], [])) < 3]:
        sys.exit("_farklar.txt içinde üç bloğu olmayanlar: " + ", ".join(eksik))

    for i, k in enumerate(hepsi):
        d, kok = veriler[k["slug"]], "../" * k["yol"].count("/")
        yalniz_gunluk = bool(k.get("tanitim"))
        uzun = "" if yalniz_gunluk else f'{k["ad"]} 2026 değerlendirmesi: {d["ust"]["baslik"]}'
        akis = kisi_akisi(k, kisiler, kok)
        if akis:
            uzun = f'{k["ad"]}: son videoları | Her Şeyin Bülteni' if yalniz_gunluk else f'{k["ad"]}: son videoları ve 2026 değerlendirmesi'
        kartlari = kart_listesi(k)
        ilk = next((a for c in kartlari for a in kart_anlari(c["metin"], c["gun"])), None)
        t = tarih(k["slug"], json.dumps([d["ust"], d["metin"], *kartlari], ensure_ascii=False, default=str))
        resmi = f'Burası sitenin kendi kanalının sayfasıdır.' if k.get("kendi") else f'{e(iyelik(k["ad"]))} resmî sayfası değildir.'
        kadro = [y for y in yorumcular if y.get("kanal") == k["slug"]]
        nereden = ""
        if k.get("kanal") in kisiler:
            kk = kisiler[k["kanal"]]
            nereden = f' <a href="{kok}{kk["yol"]}">{e(kk["ad"])} sayfası</a>'
        if k in yorumcular:
            komsu = fark_kutusu(k, fark[k["slug"]][:3], kisiler, kok) if fark.get(k["slug"]) else ""
        else:
            alt_baslik = f'{k["ad"]} ekranından' if kadro else "Aynı yılı bir de onlardan okuyun"
            komsu = "".join(duvar_satiri(x, veriler[x["slug"]], kok) for x in kadro or yorumcular[:3])
            komsu = f'<section class="komsu"><h2>{e(alt_baslik)}</h2><ul class="duvar">{komsu}</ul></section>'
        yil = "" if yalniz_gunluk else f"""{serit(d["anlar"])}<p class="ipucu" aria-hidden="true">Her çizgi 2026’dan bir gün. Dokunun, o günün videosu açılsın.</p>"""
        video = f'<aside class="video" aria-label="Video">{oynatici(d["anlar"], kok=kok, k=k, ilk=ilk)}</aside>'
        if not d["anlar"]:  # bütün kartları bağlantısızsa boş pencere durmaz
            video = f'<aside class="dok" aria-label="Video" hidden>{oynatici([], True)}</aside>'
        ic = f"""<div class="giris">{ad_h1(k)}
<div class="ozet"><div><p class="tez">{e(d["ust"]["tez"])}</p><p class="bizden">{"Bu özetleri" if yalniz_gunluk else "Bu özeti"} Her Şeyin Bülteni yapay zekâ ile hazırladı. {resmi}</p></div>
<div><p class="kapsam">{e(d["ust"]["kapsam"])}{nereden}</p>{kaynak_dugme(k, "giris")}</div></div>
{yil}</div>
<main class="govde{"" if d["anlar"] else " videosuz"}" id="icerik">{video}
<article>{akis}{"" if yalniz_gunluk else f"""<h2 class="baslik">{e(d["ust"]["baslik"])}</h2>"""}
{d["metin"]}
<p class="tarih">Yayın: <time datetime="{t["yayin"]}">{tarih_yazi(t["yayin"])}</time>{f', güncelleme: <time datetime="{t["degisim"]}">{tarih_yazi(t["degisim"])}</time>' if t["degisim"] != t["yayin"] else ""}</p>
</article></main>
<section class="son"><p>{e(d["ust"].get("son", "Yeni video geldikçe bu sayfa yenilenir. Hazırlayan, Her Şeyin Bülteni." if yalniz_gunluk else "Bir yıl, tek sayfa. Hazırlayan, Her Şeyin Bülteni."))}</p>{kaynak_dugme(k, "makale-sonu")}</section>
{komsu}
{kisi_konulari(k, kisiler, kok)}
{gorus_kutusu(k["ad"])}"""
        yaz(k["yol"], sayfa(k["yol"], uzun if len(uzun) <= 78 else uzun.split(":")[0], d["ust"]["ozet"], ic, k["renk"], kok, "sayfa", k["slug"],
                              makale_verisi(k, d["ust"], t, kisiler), t))

    toplam = sum(len(veriler[k["slug"]]["anlar"]) for k in hepsi)
    r = {"h": "#111214", "o": "#ffffff", "a": "#ff3b30", "b": "#1b0000", "p": "#f3f4f6", "i": "#111214", "l": "#c4160c"}
    w, f = HARF.get("ana", [100, 30])
    kutular = [sahne(yorumcular, veriler), konu_ana(kisiler, veriler)]
    kutular = "\n".join(kutular if ANA_KUTU == "kutu-kisi" else kutular[::-1])
    ana = f"""<main id="icerik"><div class="giris ana"><h1><span class="yil" style="--w:{w};--f:{f}" >{gun_adi(GUNLER[0]["gun"])}</span>
<span class="cumle">YouTube yayıncıları ne konuşuyor?</span></h1>
<div class="kutular">{kutular}</div>{KALDIGI}</div>
{gun_konulari(kisiler)}
{ana_akis(kisiler)}
{hafta_ana()}
<section id="yorumcular" aria-label="YouTube yayıncıları"><div class="duvar-ust"><p>Bir satır seçin, o YouTube yayıncısının son videolarında anlattıklarını ve varsa 2026 özetini okuyun. Renkli çizgiler 2026 videolarından alınmış anlar: dokunun, tam o saniye burada açılsın. İsimlerin yanındaki cümleler bizim özetimizdir, kişilerin kendi sözü değildir.</p>{abone("ana-giris")}</div><ul class="duvar">{"".join(duvar_satiri(k, veriler[k["slug"]], "") for k in yorumcular)}</ul>{KARISTIR}</section>
<section class="son"><p>Her gün, onlarca ses, tek adres. Hazırlayan, Her Şeyin Bülteni.</p>{abone("duvar-alti")}</section>
<section id="kanallar" class="kanallar"><h2>Kanallar</h2><ul class="duvar">{"".join(duvar_satiri(k, veriler[k["slug"]], "") for k in kanallar)}</ul></section>
{gorus_kutusu("Ana sayfa")}</main>
<aside class="dok" aria-label="Video" hidden>{oynatici([], True)}</aside>"""
    ana_veri = yapisal(
        {"@type": "WebSite", "@id": SITE["kok"] + "#site", "url": SITE["kok"], "name": "Her Şeyin Bülteni", "inLanguage": "tr", "publisher": {"@id": YAYINCI["@id"]}},
        YAYINCI,
        {"@type": "CollectionPage", "url": SITE["kok"], "name": "YouTube yayıncıları ne konuşuyor?", "inLanguage": "tr", "isPartOf": {"@id": SITE["kok"] + "#site"},
         "mainEntity": {"@type": "ItemList", "itemListElement": [
             {"@type": "ListItem", "position": n, "name": k["ad"], "url": SITE["kok"] + k["yol"]} for n, k in enumerate(hepsi, 1)]}})
    (KOK / "index.html").write_text(sayfa("", "YouTube yayıncıları bugün ne konuşuyor? | Her Şeyin Bülteni",
        "Gündemi izleyen isimler her gün ne konuşuyor? Yapay zekâ ile hazırlanan kısa ve bağımsız özetler, o ana açılan videolar ve 2026 değerlendirmeleri.", ana, r, "", "anasayfa", "ana", ana_veri), "utf-8")
    yasal = yasal_uyari()
    yt = tarih("yasal-uyari", yasal)
    yaz("yasal-uyari/", sayfa("yasal-uyari/", "Yasal uyarı ve çerezler | Her Şeyin Bülteni",
        "Sitenin bağımsızlığı, kaynakları, alıntı yaklaşımı, düzeltme ve kaldırma talebi, çerez kullanımı.", yasal, r, "../", "sayfa", "ana"))
    yok = f"""<main id="icerik"><section class="son"><p>Bu adreste bir sayfa yok. YouTube yayıncılarının hepsi ana sayfada.</p><a class="abone" href="/">Ana sayfaya gidin</a></section></main>"""
    (KOK / "404.html").write_text(sayfa("404.html", "Sayfa bulunamadı | Her Şeyin Bülteni", "Aradığınız sayfa burada değil.", yok, r, "/", "anasayfa", "ana").replace("max-image-preview:large", "noindex"), "utf-8")
    (KOK / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE['kok']}sitemap.xml\n", "utf-8")
    hafta_adresleri = haftalar(kisiler)
    arsiv_adresleri = arsiv(kisiler, veriler)
    konu_adresleri = konu_sayfalari(kisiler, govdeler)
    son = max(TARIH[k["slug"]]["degisim"] for k in hepsi)
    adresler = "".join(f"<url><loc>{SITE['kok']}{k['yol'] if k else ''}</loc><lastmod>{TARIH[k['slug']]['degisim'] if k else son}</lastmod></url>" for k in [None, *hepsi])
    adresler += f"<url><loc>{SITE['kok']}yasal-uyari/</loc><lastmod>{yt['degisim']}</lastmod></url>"
    adresler += "".join(f"<url><loc>{SITE['kok']}{y}</loc><lastmod>{g}</lastmod></url>" for y, g in [*konu_adresleri, *hafta_adresleri, *arsiv_adresleri])
    TARIH_YOLU.write_text("{\n" + ",\n".join(f' {json.dumps(a)}: {json.dumps(b)}' for a, b in sorted(TARIH.items())) + "\n}\n", "utf-8")
    (KOK / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{adresler}</urlset>\n', "utf-8")
    dizin_yaz()
    print(len(hepsi), "sayfa,", toplam, "an")
    say = lambda l: ", ".join(f"{x} {len(KONUSANLAR[x])}" for x in l) or "yok"
    print(f"Kutu ({len(KUTUDA)}):", say(KUTUDA))
    print("Kutuya girmeyen:", say(x["slug"] for x in KONULAR if x["slug"] not in KUTUDA and KONUSANLAR[x["slug"]]))
    print("Gündeme yeni açılan:", ", ".join(sorted(ACILAN)) or "yok", "| eşiğin altına inen:", ", ".join(sorted(DUSEN)) or "yok")
    bas = GUNLER[0]["gun"] - datetime.timedelta(days=gunluk.PENCERE - 1)
    print("Son günlerin konusuz kartları (üçü aynı şeyi anlatıyorsa yeni konu açın):", *(f'  {c["gun"]} {c["kim"]}: {c["baslik"]}' for c in KARTLAR if c["gun"] >= bas and not c["konu"]), sep="\n")


if __name__ == "__main__":
    main()
