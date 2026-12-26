"""Bültenin yeni sayısını tabloya yazar ve yalnızca kendi deneme adresimize gönderir. Abonelere gitmez.

python3 kaynak/bulten/taslak.py <no> <klasör>   klasörde konu.txt ve govde.html olmalı
Anahtar BULTEN_ANAHTAR dosyasından okunur, depoya yazılmaz.
"""
import base64, hashlib, json, os, sys, urllib.request
from pathlib import Path

no, klasor = int(sys.argv[1]), Path(sys.argv[2])
betik = json.loads((Path(__file__).parents[1] / "kisiler.json").read_text("utf-8"))["site"]["bulten"]["betik"]
anahtar = Path(os.environ.get("BULTEN_ANAHTAR", "/mnt/project-files/bulten/anahtar.txt")).read_text().strip()
konu, govde = ((klasor / ad).read_text("utf-8").strip() for ad in ("konu.txt", "govde.html"))
istek = urllib.request.Request(betik, json.dumps({"is": "taslak", "anahtar": anahtar, "no": no, "konu": konu, "govde": govde}).encode(), {"Content-Type": "text/plain"})
yanit = json.load(urllib.request.urlopen(istek, timeout=90))
beklenen = "ö" + base64.b64encode(hashlib.sha256(f"{no}\n{konu}\n{govde}".encode()).digest()).decode()
if not yanit.get("tamam") or yanit["ozet"] != beklenen:
    sys.exit(f"Olmadı: {yanit}")
print("Deneme kendi adresimize gönderildi, içerik birebir aynı.")
