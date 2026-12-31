// Paylaşım kartlarını (1200x630) üretilmiş sayfaların giriş bölümünden çeker: node kaynak/kart.js   (Playwright gerekir)
// Yalnızca bazıları için adını yazın: node kaynak/kart.js haftalik-2026-12-27 konu-ekonomi
const fs = require("fs"), path = require("path"), http = require("http");
const { chromium } = require("playwright");
const kok = path.join(__dirname, "..");
const veri = JSON.parse(fs.readFileSync(path.join(__dirname, "kisiler.json"), "utf8"));
const tur = { ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".woff2": "font/woff2", ".svg": "image/svg+xml" };
const sunucu = http.createServer((i, y) => {
  let d = path.join(kok, decodeURIComponent(i.url.split("?")[0]));
  if (d.endsWith("/")) d += "index.html";
  if (!d.startsWith(kok) || !fs.existsSync(d)) return y.writeHead(404).end();
  y.writeHead(200, { "content-type": tur[path.extname(d)] || "application/octet-stream" }).end(fs.readFileSync(d));
});

(async () => {
  await new Promise((t) => sunucu.listen(0, t));
  const adres = `http://localhost:${sunucu.address().port}/`;
  const hedef = path.join(kok, "varlik/kart");
  fs.mkdirSync(hedef, { recursive: true });
  const haftalar = fs.readdirSync(path.join(__dirname, "haftalik")).filter((d) => d.endsWith(".txt")).map((d) => d.slice(0, -4));
  const konular = fs.readdirSync(path.join(__dirname, "konu")).filter((d) => d.endsWith(".txt")).map((d) => d.slice(0, -4));
  const isler = [["ana", ""], ...veri.yorumcular.map((k) => [k.slug, k.slug + "/"]), ...veri.kanallar.map((k) => [k.slug, `kanal/${k.slug}/`]), ...haftalar.map((h) => ["haftalik-" + h, `haftalik/${h}/`]), ...konular.map((k) => ["konu-" + k, `konu/${k}/`])]
    .filter(([ad]) => process.argv.length < 3 || process.argv.includes(ad));
  const tarayici = await chromium.launch();
  const baglam = await tarayici.newContext({ viewport: { width: 1200, height: 630 } });
  await baglam.route(/^https:/, (r) => r.abort());
  await Promise.all([0, 1, 2].map(async () => {
    const s = await baglam.newPage();
    for (let is; (is = isler.shift()); ) {
      await s.goto(adres + is[1]);
      await s.addStyleTag({ content: `.tepe nav,.ara-ac,.tepe .abone,.ipucu,.kapsam,.onay,.kutular,.giris .abone{display:none!important}
        .tepe{padding-top:2rem}.marka{font-size:1.7rem}.giris{min-height:640px}.ozet{display:block;margin:1.3rem 0 2rem}.ozet .tez{font-size:2.1rem}.caliyor{background:var(--a)!important}
        .ana h1{display:block;padding:1.5rem 3rem 0}.ana .yil{display:block;font-size:9.7rem;white-space:nowrap;margin-top:.35em}.ana .cumle{display:block;font-size:4.6rem;margin-top:.55em}.bizden{font-size:1.3rem}.giris.konu nav{display:none}` });
      // Ana sayfanın kartı günle değişmesin diye tarih yerine kalıcı bir söz yazılır.
      await s.evaluate(() => { const y = document.querySelector(".ana .yil"); if (y) y.textContent = "Her gün"; });
      await s.evaluate(() => document.fonts.ready);
      await s.screenshot({ path: path.join(hedef, is[0] + ".jpg"), type: "jpeg", quality: 82 });
    }
  }));
  await tarayici.close();
  sunucu.close();
})();
