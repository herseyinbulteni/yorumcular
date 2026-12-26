// Kod.gs dosyasını Google olmadan dener: node kaynak/bulten/dene.js
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert"), crypto = require("crypto");
const sayfalar = {}, posta = [], ozellik = { DENEME_ADRESI: "biz@example.org", BETIK_ADRESI: "https://betik.example/exec" };
let simdi = Date.parse("2027-01-04T09:00:00Z"), hata = false, uyari = [], secili = null, evet = true;
class Tarih extends Date { constructor(...a) { a.length ? super(...a) : super(simdi); } static now() { return simdi; } }
const yaprak = (ad) => { const v = []; return { v, getName: () => ad, setFrozenRows() {}, getLastRow: () => v.length, getLastColumn: () => v[0].length, deleteRow: (n) => v.splice(n - 1, 1), getActiveRange: () => ({ getRow: () => secili }),
  getRange: (r, c, n, m) => ({ getValues: () => v.slice(r - 1, r - 1 + n).map((x) => x.slice(0, m)), setValues(y) { y.forEach((x, i) => (v[r - 1 + i] = [...x])); return this; }, setFontWeight() {} }) }; };
const ui = { alert: (...a) => { uyari.push(a[0]); return a.length > 1 && evet ? "Y" : "N"; }, ButtonSet: {}, Button: { YES: "Y" } };
const buf = (v) => Buffer.from(v, "utf8");
const g = { console: { error() {} }, Date: Tarih, SpreadsheetApp: { flush() {}, getUi: () => ui, getActiveSheet: () => sayfalar["Sayılar"], getActiveSpreadsheet: () => ({ getSheetByName: (a) => sayfalar[a], insertSheet: (a) => (sayfalar[a] = yaprak(a)) }) },
  LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() {} }) }, PropertiesService: { getScriptProperties: () => ({ getProperty: (a) => ozellik[a], setProperty: (a, v) => (ozellik[a] = v) }) },
  Utilities: { Charset: {}, DigestAlgorithm: {}, getUuid: () => crypto.randomUUID(), base64Encode: (v) => Buffer.from(v).toString("base64"), base64EncodeWebSafe: (v) => buf(v).toString("base64url"), computeDigest: (a, v) => crypto.createHash("sha256").update(v).digest(), formatDate: (d) => d.toISOString().slice(0, 10) },
  Gmail: { Users: { Messages: { send: ({ raw }) => { if (hata) throw new Error("ağ"); const m = Buffer.from(raw, "base64url").toString(); posta.push({ kime: /^To: (.*)\r$/m.exec(m)[1], m, html: Buffer.from(m.split("base64\r\n\r\n")[2], "base64").toString() }); simdi += 1000; } } } },
  ContentService: { MimeType: {}, createTextOutput: (v) => ({ setMimeType: () => JSON.parse(v) }) }, HtmlService: { createHtmlOutput: (v) => v } };
vm.createContext(g); vm.runInContext(fs.readFileSync(path.join(__dirname, "Kod.gs"), "utf8"), g);
const iste = (o) => ({ ...g.doPost({ parameter: {}, postData: { contents: JSON.stringify(o) } }) });
const ONAY = "Haftalık bülteni e-postayla almak istiyorum.", kayit = (eposta) => iste({ is: "kayit", eposta, onay: ONAY });
const satir = (e) => sayfalar.Aboneler.v.find((s) => s[0] === e), TAMAM = { tamam: true };

for (const kotu of ["=1+1@x.com", "+a@x.com", "a@x", "a b@x.com", "a@x.com\nBcc: b@x.com", ""]) assert.equal(kayit(kotu).neden, "adres", kotu);
assert.equal(iste({ is: "kayit", eposta: "a@x.com" }).neden, "onay");
// Şalter kapalıyken yalnızca kendi adresimize gider, kayıt bekler.
assert.deepEqual(kayit("ali@x.com"), TAMAM); g.saatlik(); assert.equal(posta.length, 0); assert.equal(satir("ali@x.com")[5], "");
kayit("biz@example.org"); assert.deepEqual(posta.map((p) => p.kime), ["biz@example.org"]); sayfalar.Aboneler.v.pop(); posta.length = 0;
assert.throws(() => g.yolla("ali@x.com", "k", "g", null)); ozellik.GONDERIM = "açık";
assert.deepEqual(kayit(" Ali@X.com "), TAMAM); assert.equal(posta.length, 1); assert.equal(satir("ali@x.com")[2], "bekliyor");
kayit("ali@x.com"); assert.equal(posta.length, 1, "bir günde ikinci onay e-postası gitmez");
const kod = satir("ali@x.com")[1]; assert(posta[0].html.includes("#onay=" + kod)); assert(!/List-Unsubscribe/.test(posta[0].m));
assert.equal(iste({ is: "onay", kod: "k" + "0".repeat(32) }).neden, "kod");
assert.deepEqual(iste({ is: "onay", kod }), TAMAM); assert.equal(satir("ali@x.com")[2], "onaylı");
kayit("veli@x.com"); // onaylamıyor
hata = true; assert.deepEqual(kayit("ayse@x.com"), TAMAM); hata = false; assert.equal(satir("ayse@x.com")[5], ""); g.saatlik(); assert(satir("ayse@x.com")[5], "saatlik iş yeniden dener");
iste({ is: "onay", kod: satir("ayse@x.com")[1] });
g.doPost({ parameter: { k: satir("ayse@x.com")[1] } }); assert.equal(satir("ayse@x.com")[2], "çıktı");
// Gönderim: denemesiz olmaz, içerik değişirse olmaz, yalnızca onaylılara gider, iki kez gitmez.
vm.runInContext("tablo(SAYI)", g); sayfalar["Sayılar"].v.push([1, "İlk sayı: uzun bir başlıkta ğüşıöç harfleri bölünmeden kalmalı", "<p>Metin</p>", "", "", "", ""]); secili = 2; posta.length = 0;
g.abonelereGonder(); g.saatlik(); assert.equal(posta.length, 0);
g.denemeGonder(); assert.deepEqual(posta.map((p) => p.kime), ["biz@example.org"]); g.saatlik(); assert.equal(posta.length, 1, "deneme abonelere gitmez");
sayfalar["Sayılar"].v[1][2] = "<p>Değişti</p>"; g.abonelereGonder(); assert.equal(posta.length, 1);
g.denemeGonder(); evet = false; g.abonelereGonder(); assert.equal(posta.length, 2); evet = true; g.abonelereGonder();
assert.deepEqual(posta.slice(2).map((p) => p.kime), ["ali@x.com"]); g.abonelereGonder(); g.saatlik(); assert.equal(posta.length, 3); assert.equal(sayfalar["Sayılar"].v[1][3], "gönderildi");
const m = posta[2]; assert(m.html.includes("#cikis=" + kod)); assert(m.m.includes(`List-Unsubscribe: <https://betik.example/exec?k=${kod}>\r\nList-Unsubscribe-Post: List-Unsubscribe=One-Click`));
assert.equal([...m.m.matchAll(/=\?UTF-8\?B\?(.*?)\?=/g)].map((x) => Buffer.from(x[1], "base64")).join(""), sayfalar["Sayılar"].v[1][1]);
// Günlük sınır: kalanlar ertesi gün gider.
for (let i = 0; i < 120; i++) sayfalar.Aboneler.v.push([`u${i}@x.com`, "k" + String(i).padStart(32, "0"), "onaylı", new Tarih(), "", new Tarih(), 1, new Tarih(), "", 0]);
simdi += 864e5; posta.length = 0; sayfalar["Sayılar"].v.push([2, "İki", "<p>2</p>", "", "", "", ""]); secili = 3; g.denemeGonder(); g.abonelereGonder();
assert.equal(posta.length, 90); simdi += 864e5; g.saatlik(); assert.equal(new Set(posta.slice(1).map((p) => p.kime)).size, 121); assert.equal(posta.length, 122);
// Taslak yolu: anahtarsız çalışmaz, yalnızca bize gider, gönderilmiş sayıya dokunmaz.
posta.length = 0; const T = { is: "taslak", anahtar: "x".repeat(40), no: 3, konu: "Üç", govde: "<p>3</p>" };
assert.equal(iste({ ...T, anahtar: "" }).neden, "anahtar"); ozellik.TASLAK_ANAHTARI = T.anahtar; assert.equal(iste({ ...T, anahtar: "y".repeat(40) }).neden, "anahtar");
assert.equal(iste({ ...T, konu: "=A1" }).neden, "içerik"); assert.equal(iste({ ...T, no: 1 }).neden, "gönderilmiş"); assert.equal(posta.length, 0);
assert(iste(T).tamam && iste(T).tamam); g.saatlik(); assert.deepEqual(posta.map((p) => p.kime), ["biz@example.org", "biz@example.org"]); assert.equal(sayfalar["Sayılar"].v.length, 4);
// Süresi dolanlar silinir, onaylılar kalır.
simdi += 31 * 864e5; g.saatlik(); assert(!satir("veli@x.com") && !satir("ayse@x.com") && satir("ali@x.com"));
console.log("bülten betiği: tamam");
