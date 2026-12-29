// İsimlerin satırı tam doldurması için harf genişliğini ve boyunu ölçer, harf.json dosyasına yazar.
// Yeni bir kişi eklenince depo kökünde: node kaynak/harf-olc.js && python3 kaynak/uret.py   (Playwright gerekir)
const fs = require("fs"), path = require("path");
const { chromium } = require("playwright");
const kok = path.join(__dirname, "..");
const veri = JSON.parse(fs.readFileSync(path.join(__dirname, "kisiler.json"), "utf8"));
const yazi = (ad) => "data:font/woff2;base64," + fs.readFileSync(path.join(kok, "varlik/yazi", ad)).toString("base64");

(async () => {
  const tarayici = await chromium.launch();
  const s = await tarayici.newPage();
  await s.setContent(`<style>
    @font-face{font-family:A;font-weight:100 900;font-stretch:50% 150%;src:url(${yazi("anybody-latin-ext-standard-normal.woff2")});unicode-range:U+0100-0130,U+0132-0151,U+0154-02BA}
    @font-face{font-family:A;font-weight:100 900;font-stretch:50% 150%;src:url(${yazi("anybody-latin-standard-normal.woff2")});unicode-range:U+0000-00FF,U+0131}
    span{font:850 100px A;white-space:nowrap;position:absolute}</style><span>ĞŞİ aı</span>`);
  await s.evaluate(() => Promise.all([document.fonts.load("850 100px A", "ĞŞİ"), document.fonts.load("850 100px A", "A")]));
  // Hedef: yazı "en" birim yer kaplasın, boyu "boy" birime yakın olsun, "tavan"ı aşmasın.
  const sigdir = (metin, en, boy, tavan, aralik) => s.evaluate(([metin, en, boy, tavan, aralik]) => {
    const el = document.querySelector("span");
    el.textContent = metin.toLocaleUpperCase("tr"); el.style.letterSpacing = aralik + "em";
    const olc = (w) => { el.style.fontStretch = w + "%"; return el.getBoundingClientRect().width / 100; };
    // Yazı tipinde İ’nin noktası %105’ten geniş kesimlerde bozuluyor.
    let alt = 50, ust = el.textContent.includes("İ") ? 105 : 150;
    for (let i = 0; i < 12; i++) { const o = (alt + ust) / 2; olc(o) * boy > en ? (ust = o) : (alt = o); }
    const w = Math.round(alt);
    return [w, Math.round(Math.min(tavan, en / olc(w)) * 100) / 100];
  }, [metin, en, boy, tavan, aralik]);

  const sonuc = { ana: await sigdir("2026", 99.4, 27, 60, -0.02) };
  for (const k of [...veri.yorumcular, ...veri.kanallar]) {
    const iki = [];
    for (const satir of k.satir) iki.push(await sigdir(satir, 99, 23, 34, -0.012));
    sonuc[k.slug] = {
      tek: await sigdir(k.ad, 99.4, 13.5, 19, -0.012),
      iki,
      duvar: await sigdir(k.ad, 33.4, 5.1, 5.1, 0),
    };
  }
  await tarayici.close();
  fs.writeFileSync(path.join(__dirname, "harf.json"), "{\n" + Object.entries(sonuc).map(([a, b]) => ` ${JSON.stringify(a)}: ${JSON.stringify(b)}`).join(",\n") + "\n}\n");
})();
