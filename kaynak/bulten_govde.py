"""Haftalık özetten bülten e-postasının gövdesini kurar. Bir şey göndermez.

python3 kaynak/bulten_govde.py 2026-12-27 <klasör>   -> <klasör>/konu.txt, <klasör>/govde.html
Çerçeveyi ve abonelikten çıkma satırını gönderen betik ekler.
"""
import html
import json
import re
import sys
from pathlib import Path

import haftalik

KOK = "https://herseyinbulteni.com/"
EN_COK = 40_000  # karakter
K = json.loads((Path(__file__).parent / "kisiler.json").read_text("utf-8"))
AD = {k["slug"]: k["ad"] for k in K["yorumcular"] + K["kanallar"]}
YOL = {k["slug"]: k["slug"] + "/" for k in K["yorumcular"]} | {k["slug"]: f"kanal/{k['slug']}/" for k in K["kanallar"]}
AN = re.compile(r"&lt;([^|<>]+?)\|(\d+)\.(\d+)\|([\w-]{11})@(\d+)&gt;")


def kisi(slug):
    return f'<a href="{KOK}{YOL[slug]}" style="color:#111;font-weight:bold">{html.escape(AD[slug])}</a>'


def satir(metin):
    metin = html.escape(metin, quote=False)
    metin = AN.sub(lambda m: f'<a href="https://www.youtube.com/watch?v={m[4]}&amp;t={m[5]}s" title="{html.escape(m[1])}" '
                             f'style="color:#b3140c;white-space:nowrap">&#9654;&nbsp;{int(m[2])}&nbsp;{haftalik.AYLAR[int(m[3]) - 1]}</a>', metin)
    return haftalik.AD.sub(lambda m: kisi(m[1]), metin)


def govde(s):
    p = '<p style="margin:0 0 16px">'
    h2 = '<h2 style="font-size:21px;line-height:1.3;margin:36px 0 12px">'
    c = [f'<p style="margin:0 0 28px;padding:0 0 12px;border-bottom:4px solid #ff3b2f;font-weight:bold">Her Şeyin Bülteni</p>',
         f'<p style="margin:0 0 6px;color:#444">{s["ad"]}</p>',
         f'<h1 style="font-size:29px;line-height:1.2;margin:0 0 14px">{html.escape(s["ust"]["baslik"])}</h1>',
         p + html.escape(s["ust"]["tez"]) + "</p>",
         f'<p style="margin:0 0 28px"><a href="{KOK}{s["yol"]}" style="color:#b3140c;font-weight:bold">Bu özeti sitede okuyun</a></p>']
    for b in filter(None, map(str.strip, re.split(r"\n\s*\n", s["konular"]))):
        if b.startswith("## "):
            c.append(h2 + html.escape(b[3:]) + "</h2>")
        elif b.startswith("> "):
            soz = re.search(r'"(.*)"', b)[1]
            c.append('<p style="margin:0 0 16px;padding:2px 0 2px 16px;border-left:4px solid #ff3b2f"><b style="font-size:19px">“'
                     + html.escape(soz, quote=False) + "”</b><br>" + satir(b.split('"')[-1].strip().split("> ")[1] + ", ")
                     + satir(haftalik.AN.search(b)[0]) + "</p>")
        else:
            c.append(p + satir(b) + "</p>")
    c.append(h2 + "Kim ne konuştu?</h2>")
    c += [f'<p style="margin:0 0 14px">{kisi(slug)}<br>{satir(metin)}</p>' for slug, metin in s["kisiler"]]
    c.append('<p style="margin:32px 0 0;font-size:14px;color:#444">Bu özeti Her Şeyin Bülteni yapay zekâ ile hazırladı. '
             "Cümleler bizim, görüşler YouTube yayıncılarının. Kırmızı tarihlere dokununca video o andan açılır.</p>")
    return "\n".join(c)


if __name__ == "__main__":
    dosya = haftalik.LISTE_DISI / f"{sys.argv[1]}.txt"
    sayi = haftalik.oku(dosya if dosya.exists() else haftalik.KLASOR / dosya.name)
    metin = govde(sayi)
    if len(metin) > EN_COK:
        sys.exit(f"Gövde {len(metin)} karakter, en çok {EN_COK}")
    hedef = Path(sys.argv[2])
    hedef.mkdir(parents=True, exist_ok=True)
    (hedef / "govde.html").write_text(metin, "utf-8")
    (hedef / "konu.txt").write_text(f'{sayi["ust"]["baslik"]} | {sayi["kisa"]}\n', "utf-8")
    print(len(metin), "karakter")
