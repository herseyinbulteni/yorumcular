// Haftalık bültenin kaydı, e-posta onayı, abonelikten çıkışı ve gönderimi.
// Kanalın Google hesabındaki kayıt tablosuna bağlı çalışır. Kurulumu README.md anlatır.
// Bu dosya herkese açık depoda durur: içine adres, kod ya da tablo kimliği yazılmaz.

const SITE = "https://herseyinbulteni.com/";
const GUNLUK_SINIR = 90;   // Google'ın ücretsiz hesap sınırı günde 100 alıcı, pay bırakıldı.
const ONAY_SINIRI = 50;    // Bunun en çok bu kadarı onay e-postasına gider, sahte kayıtlar bülteni durduramaz.
const EN_COK_ONAY = 3;     // Bir adrese gidebilecek onay e-postası sayısı.
const SAKLAMA_GUN = 30;    // Onaylanmayan ve abonelikten çıkan kayıtlar bu süre sonunda silinir.
const BEKLEYEN_SINIRI = 1000;
const GUN = 864e5;

const ABONE = { ad: "Aboneler", baslik: ["E-posta", "Kod", "Durum", "Kayıt", "Verdiği onay", "Onay e-postası", "Onay e-postası sayısı", "Onay", "Çıkış", "Son sayı"] };
const SAYI = { ad: "Sayılar", baslik: ["No", "Konu", "Gövde (HTML)", "Durum", "Denenen içerik", "Onaylandı", "Gönderilen"] };
const A = { eposta: 0, kod: 1, durum: 2, kayit: 3, metin: 4, posta: 5, kez: 6, onay: 7, cikis: 8, son: 9 };
const S = { no: 0, konu: 1, govde: 2, durum: 3, denenen: 4, onay: 5, giden: 6 };

// İlk kurulumda düzenleyiciden bir kez çalıştırılır: Google iznini ister, sayfaları açar. E-posta göndermez.
function kur() { tablo(ABONE); tablo(SAYI); }

// ---- Siteden ve e-posta programlarından gelen istekler

function doPost(e) {
  // E-posta programının kendi "abonelikten çık" düğmesi (RFC 8058) kodu adreste gönderir.
  if (e.parameter && e.parameter.k) {
    kilitle(() => cik(e.parameter.k));
    return HtmlService.createHtmlOutput("Abonelikten çıktınız.");
  }
  let yanit;
  try {
    const v = JSON.parse(e.postData.contents);
    const is = { kayit: () => kaydet(v.eposta, v.onay), onay: () => onayla(v.kod), cikis: () => cik(v.kod), taslak: () => taslak(v) }[v.is];
    yanit = is ? kilitle(is) : { tamam: false, neden: "istek" };
  } catch (hata) {
    console.error(hata);
    yanit = { tamam: false, neden: "hata" };
  }
  return ContentService.createTextOutput(JSON.stringify(yanit)).setMimeType(ContentService.MimeType.JSON);
}

function doGet(e) {
  const kod = e.parameter && e.parameter.k;
  const yol = kodMu(kod) ? "bulten/#cikis=" + kod : "";
  return HtmlService.createHtmlOutput(`<p><a href="${SITE}${yol}" target="_top">${yol ? "Abonelikten çıkın" : "Her Şeyin Bülteni"}</a></p>`);
}

function kaydet(eposta, metin) {
  eposta = String(eposta || "").trim().toLowerCase();
  // Harf ya da rakamla başlama koşulu, tablonun adresi formül sanmasını da önler.
  if (eposta.length > 254 || !/^[a-z0-9][a-z0-9._%+'-]*@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$/.test(eposta)) return { tamam: false, neden: "adres" };
  if (metin !== "Haftalık bülteni e-postayla almak istiyorum.") return { tamam: false, neden: "onay" };
  const t = tablo(ABONE), satirlar = oku(t), simdi = new Date();
  let i = satirlar.findIndex((s) => s[A.eposta] === eposta);
  if (i < 0) {
    if (satirlar.filter((s) => s[A.durum] === "bekliyor").length >= BEKLEYEN_SINIRI) return { tamam: false, neden: "dolu" };
    i = satirlar.push([eposta, yeniKod(), "bekliyor", simdi, metin, "", 0, "", "", 0]) - 1;
  } else {
    const s = satirlar[i];
    // Yanıt her durumda aynıdır. Böylece bir adresin abone olup olmadığı dışarıdan anlaşılmaz.
    if (s[A.durum] === "onaylı") return { tamam: true };
    if (s[A.posta] && simdi - s[A.posta] < GUN) return { tamam: true };
    if (s[A.durum] === "çıktı") Object.assign(s, { [A.durum]: "bekliyor", [A.cikis]: "" });
    s[A.kayit] = simdi; s[A.metin] = metin; s[A.posta] = "";
  }
  yaz(t, i, satirlar[i]);
  onayPostasi(t, i, satirlar[i]);
  return { tamam: true };
}

function onayla(kod) {
  return durumDegistir(kod, "onaylı", (s) => { s[A.onay] = new Date(); s[A.cikis] = ""; });
}

function cik(kod) {
  return durumDegistir(kod, "çıktı", (s) => { s[A.cikis] = new Date(); });
}

function durumDegistir(kod, durum, isle) {
  if (!kodMu(kod)) return { tamam: false, neden: "kod" };
  const t = tablo(ABONE), satirlar = oku(t), i = satirlar.findIndex((s) => s[A.kod] === kod);
  if (i < 0) return { tamam: false, neden: "kod" };
  if (satirlar[i][A.durum] !== durum) {
    satirlar[i][A.durum] = durum; isle(satirlar[i]); yaz(t, i, satirlar[i]);
  }
  return { tamam: true };
}

// ---- Saatte bir çalışan iş: bekleyen onay e-postaları, yarım kalan gönderim, süresi dolan kayıtlar

function saatlik() {
  kilitle(() => {
    const t = tablo(ABONE), satirlar = oku(t), simdi = Date.now();
    for (let i = satirlar.length - 1; i >= 0; i--) {
      const s = satirlar[i], bas = s[A.durum] === "bekliyor" ? s[A.kayit] : s[A.durum] === "çıktı" ? s[A.cikis] : null;
      if (bas && simdi - bas > SAKLAMA_GUN * GUN) { t.deleteRow(i + 2); satirlar.splice(i, 1); }
    }
    satirlar.forEach((s, i) => { if (s[A.durum] === "bekliyor" && !s[A.posta]) onayPostasi(t, i, s); });
  });
  gonderimiSurdur();
}

// ---- Bültenin gönderimi. Abonelere yalnızca menüden, elle verilen onayla gider.

function onOpen() {
  SpreadsheetApp.getUi().createMenu("Bülten")
    .addItem("Seçili sayıyı yalnızca bize dene", "denemeGonder")
    .addItem("Seçili sayıyı abonelere gönder", "abonelereGonder")
    .addSeparator().addItem("Gönderimi durdur", "durdur").addToUi();
}

function seciliSayi() {
  const t = SpreadsheetApp.getActiveSheet(), n = t.getActiveRange().getRow();
  if (t.getName() !== SAYI.ad || n < 2) throw new Error(`Önce "${SAYI.ad}" sayfasında bir satır seçin.`);
  const s = t.getRange(n, 1, 1, SAYI.baslik.length).getValues()[0];
  if (!(Number(s[S.no]) > 0) || !s[S.konu] || !s[S.govde]) throw new Error("Bu satırda numara, konu ya da gövde eksik.");
  return { t, i: n - 2, s };
}

// Yeni sayıyı tabloya yazar ve yalnızca deneme adresimize gönderir. Abonelere gönderemez, o menüden yapılır.
function taslak(v) {
  if (String(v.anahtar || "").length < 32 || v.anahtar !== ayar("TASLAK_ANAHTARI")) return { tamam: false, neden: "anahtar" };
  const no = Number(v.no), konu = String(v.konu || "").trim(), govde = String(v.govde || "").trim();
  // Konu harf ya da rakamla, gövde etiketle başlar: tablo hiçbirini formül sanmasın. Hücre sınırı 50.000 karakter.
  if (!(no > 0) || !/^[\p{L}\d“"]/u.test(konu) || !govde.startsWith("<") || govde.length > 49000) return { tamam: false, neden: "içerik" };
  const t = tablo(SAYI), satirlar = oku(t);
  let i = satirlar.findIndex((s) => Number(s[S.no]) === no);
  if (i >= 0 && !["", "denendi"].includes(satirlar[i][S.durum])) return { tamam: false, neden: "gönderilmiş" };
  if (i < 0) i = satirlar.length;
  const s = [no, konu, govde, "denendi", "", "", ""];
  postala(ayar("DENEME_ADRESI"), "[Deneme] " + konu, govde, "deneme");
  s[S.denenen] = ozet(s); yaz(t, i, s);
  return { tamam: true, ozet: s[S.denenen] };
}

function denemeGonder() {
  const { t, i, s } = seciliSayi(), adres = ayar("DENEME_ADRESI");
  postala(adres, "[Deneme] " + s[S.konu], s[S.govde], "deneme");
  s[S.denenen] = ozet(s);
  if (!s[S.durum]) s[S.durum] = "denendi";
  yaz(t, i, s);
  SpreadsheetApp.getUi().alert("Deneme kendi adresimize gönderildi. Aboneler almadı.");
}

function abonelereGonder() {
  const ui = SpreadsheetApp.getUi(), { t, i, s } = seciliSayi();
  if (!izinli("")) return ui.alert("Abonelere gönderim kapalı. Betik ayarlarında GONDERIM açılmadan kimseye gitmez.");
  if (s[S.denenen] !== ozet(s)) return ui.alert("Bu içerik henüz denenmedi ya da denemeden sonra değişti. Önce deneme gönderin.");
  if (s[S.durum] === "gönderildi") return ui.alert("Bu sayı zaten gönderildi.");
  const satirlar = oku(tablo(SAYI));
  if (satirlar.some((x) => x[S.durum] === "gönderiliyor")) return ui.alert("Şu anda bir sayı gönderiliyor. Bitmesini bekleyin.");
  // Aboneler "son sayı" numarasıyla izlendiği için küçük numaralı bir sayı kimseye gitmez.
  if (satirlar.some((x) => x[S.durum] === "gönderildi" && Number(x[S.no]) >= Number(s[S.no]))) return ui.alert("Numara, gönderilmiş son sayıdan büyük olmalı.");
  const kisi = alicilar(oku(tablo(ABONE)), Number(s[S.no])).length;
  if (!kisi) return ui.alert("Bu sayıyı alacak onaylı abone yok.");
  const cevap = ui.alert(`${kisi} aboneye gönderilsin mi?`, `"${s[S.konu]}"\n\nGönderilen e-posta geri alınamaz.`, ui.ButtonSet.YES_NO);
  if (cevap !== ui.Button.YES) return;
  s[S.durum] = "gönderiliyor"; s[S.onay] = new Date(); s[S.giden] = 0;
  yaz(t, i, s);
  gonderimiSurdur();
}

function durdur() {
  kilitle(() => {
    const t = tablo(SAYI);
    oku(t).forEach((s, i) => { if (s[S.durum] === "gönderiliyor") { s[S.durum] = "durduruldu"; yaz(t, i, s); } });
  });
}

const alicilar = (satirlar, no) => satirlar.map((s, i) => ({ s, i })).filter(({ s }) => s[A.durum] === "onaylı" && Number(s[A.son] || 0) < no);

function gonderimiSurdur() {
  const bitis = Date.now() + 4 * 60e3;
  // Her e-posta kendi kilidini alır. Gönderim sürerken gelen çıkış istekleri beklemez ve hemen geçerli olur.
  while (Date.now() < bitis && kilitle(siradaki));
}

function siradaki() {
  const ts = tablo(SAYI), sayilar = oku(ts), n = sayilar.findIndex((s) => s[S.durum] === "gönderiliyor");
  if (n < 0) return false;
  const sayi = sayilar[n], no = Number(sayi[S.no]);
  if (sayi[S.denenen] !== ozet(sayi)) { sayi[S.durum] = "durduruldu"; yaz(ts, n, sayi); return false; }
  const ta = tablo(ABONE), kisi = alicilar(oku(ta), no)[0];
  if (!kisi) { sayi[S.durum] = "gönderildi"; yaz(ts, n, sayi); return false; }
  if (kalan() < 1 || !izinli(kisi.s[A.eposta])) return false;
  // Önce işaretlenir, sonra gönderilir: yarıda kesilirse aynı sayı aynı kişiye ikinci kez gitmez.
  const eski = kisi.s[A.son];
  kisi.s[A.son] = no; yaz(ta, kisi.i, kisi.s); SpreadsheetApp.flush();
  try {
    postala(kisi.s[A.eposta], sayi[S.konu], sayi[S.govde], kisi.s[A.kod]);
  } catch (hata) {
    // Google adresi geçersiz bulursa o kişi atlanır. Başka hatada gönderim durur, saatlik iş yeniden dener.
    if (/invalid to/i.test(String(hata))) { kisi.s[A.durum] = "hatalı adres"; yaz(ta, kisi.i, kisi.s); return true; }
    kisi.s[A.son] = eski; yaz(ta, kisi.i, kisi.s);
    throw hata;
  }
  sayi[S.giden] = Number(sayi[S.giden] || 0) + 1; yaz(ts, n, sayi);
  return true;
}

// ---- E-posta

// Ana şalter: betik ayarlarında GONDERIM "açık" değilse kendi deneme adresimizden başka kimseye e-posta gitmez.
const izinli = (alici) => alici === ayar("DENEME_ADRESI") || PropertiesService.getScriptProperties().getProperty("GONDERIM") === "açık";

function onayPostasi(t, i, s) {
  if (!izinli(s[A.eposta])) return;  // Kayıt durur, şalter açılınca saatlik iş gönderir.
  if (Number(s[A.kez]) >= EN_COK_ONAY || kalan() < 1 || sayac().onay >= ONAY_SINIRI) return;
  const adres = `${SITE}bulten/#onay=${s[A.kod]}`;
  try {
    yolla(s[A.eposta], "Bülten kaydınızı onaylayın",
      `<p>Merhaba,</p><p>Bu adres herseyinbulteni.com haftalık bültenine yazıldı. Kaydı siz yaptıysanız aşağıdaki bağlantıyı açıp onaylayın.</p>
<p><a href="${adres}" style="display:inline-block;background:#111;color:#fff;padding:14px 22px;font-weight:bold">Kaydımı onaylayacağım</a></p>
<p>Kaydı siz yapmadıysanız bir şey yapmanız gerekmez. Onaylanmayan adrese bülten göndermeyiz, kaydı ${SAKLAMA_GUN} gün sonra sileriz.</p>`, null);
  } catch (hata) { console.error(hata); return; }  // Saatlik iş yeniden dener.
  s[A.posta] = new Date(); s[A.kez] = Number(s[A.kez] || 0) + 1;
  yaz(t, i, s); say("onay");
}

function postala(alici, konu, govde, kod) {
  const cikis = `${SITE}bulten/#cikis=${kod}`;
  yolla(alici, konu, `${govde}
<hr style="border:0;border-top:1px solid #bbb;margin:32px 0 16px"><p style="font-size:14px;color:#444">Bu e-postayı herseyinbulteni.com haftalık bültenine kaydolup adresinizi onayladığınız için aldınız. <a href="${cikis}" style="color:#444">Abonelikten çıkın</a></p>`,
    `${ayar("BETIK_ADRESI")}?k=${kod}`);
}

function yolla(alici, konu, html, tekTik) {
  if (!izinli(alici)) throw new Error("Gönderim kapalı.");
  const b64 = (v) => Utilities.base64Encode(v, Utilities.Charset.UTF_8), satirla = (v) => v.replace(/.{76}/g, "$&\r\n");
  const govde = `<!doctype html><html lang="tr"><meta charset="utf-8"><body style="margin:0;padding:24px;font:17px/1.55 Arial,sans-serif;color:#111;background:#fff"><div style="max-width:600px;margin:auto">${html}</div></body></html>`;
  const ayrac = "hsb" + Utilities.getUuid().replace(/-/g, "");
  const parca = (tur, icerik) => `--${ayrac}\r\nContent-Type: ${tur}; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n${satirla(b64(icerik))}\r\n`;
  // Uzun başlık 75 karakterlik parçalara bölünür, harfin ortasından bölünmez.
  const kodlu = (Array.from(konu.replace(/[\r\n]+/g, " ")).join("").match(/.{1,20}/gu) || [""]).map((p) => `=?UTF-8?B?${b64(p)}?=`).join("\r\n ");
  const ham = [`To: ${alici}`, `Subject: ${kodlu}`, "MIME-Version: 1.0",
    ...(tekTik ? [`List-Unsubscribe: <${tekTik}>`, "List-Unsubscribe-Post: List-Unsubscribe=One-Click"] : []),
    `Content-Type: multipart/alternative; boundary="${ayrac}"`, ""].join("\r\n") + "\r\n" + parca("text/plain", duz(html)) + parca("text/html", govde) + `--${ayrac}--`;
  Gmail.Users.Messages.send({ raw: Utilities.base64EncodeWebSafe(ham, Utilities.Charset.UTF_8) }, "me");
  say("toplam");
}

function duz(html) {
  return html.replace(/<a [^>]*href="([^"]+)"[^>]*>([\s\S]*?)<\/a>/g, "$2: $1").replace(/<(br|\/p|\/h\d|\/li|\/div|hr)[^>]*>/g, "\n").replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, "&").replace(/\n\s*\n\s*/g, "\n\n").trim();
}

// ---- Yardımcılar

function sayac() {
  const gun = Utilities.formatDate(new Date(), "Europe/Istanbul", "yyyy-MM-dd");
  const v = JSON.parse(PropertiesService.getScriptProperties().getProperty("SAYAC") || "{}");
  return v.gun === gun ? v : { gun, toplam: 0, onay: 0 };
}
function say(ad) { const v = sayac(); v[ad]++; PropertiesService.getScriptProperties().setProperty("SAYAC", JSON.stringify(v)); }
const kalan = () => GUNLUK_SINIR - sayac().toplam;

function ayar(ad) {
  const v = PropertiesService.getScriptProperties().getProperty(ad);
  if (!v) throw new Error(`Betik ayarlarında ${ad} yok.`);
  return v;
}
function kilitle(is) {
  const k = LockService.getScriptLock();
  k.waitLock(25e3);
  try { return is(); } finally { SpreadsheetApp.flush(); k.releaseLock(); }
}
function tablo({ ad, baslik }) {
  const d = SpreadsheetApp.getActiveSpreadsheet();
  let t = d.getSheetByName(ad);
  if (!t) { t = d.insertSheet(ad); t.getRange(1, 1, 1, baslik.length).setValues([baslik]).setFontWeight("bold"); t.setFrozenRows(1); }
  return t;
}
function oku(t) { const n = t.getLastRow() - 1; return n > 0 ? t.getRange(2, 1, n, t.getLastColumn()).getValues() : []; }
function yaz(t, i, s) { t.getRange(i + 2, 1, 1, s.length).setValues([s]); }
const yeniKod = () => "k" + Utilities.getUuid().replace(/-/g, "");
const kodMu = (k) => /^k[0-9a-f]{32}$/.test(String(k || ""));
const ozet = (s) => "ö" + Utilities.base64Encode(Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, `${s[S.no]}\n${s[S.konu]}\n${s[S.govde]}`, Utilities.Charset.UTF_8));
