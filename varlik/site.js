// Bilgilendirme şeridi ve Google Analytics. "Anladım" yalnızca şeridi kapatır.
// Eski düzende "Reddediyorum" demiş olanların kararı geçerlidir, onlarda ölçüm yüklenmez.
(() => {
  const serit = document.querySelector(".onay"), kimlik = document.currentScript.dataset.analitik;
  const YER = "hsb-onay", kok = document.documentElement;
  let karar = null;
  try { karar = localStorage.getItem(YER); } catch {}

  if (kimlik && karar !== "red") {
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { dataLayer.push(arguments); };
    gtag("js", new Date()); gtag("config", kimlik);
    const s = document.createElement("script");
    s.async = true; s.src = "https://www.googletagmanager.com/gtag/js?id=" + kimlik;
    document.head.append(s);
  }

  if (!serit) return;
  // Şerit açıkken alttaki sabit öğeler onun üstünde durur, sayfanın sonu altında kalmaz.
  const boy = () => kok.style.setProperty("--onay", (serit.hidden ? 0 : serit.offsetHeight) + "px");
  new ResizeObserver(boy).observe(serit);
  serit.hidden = !!karar; boy();
  serit.querySelector("button").addEventListener("click", () => {
    try { localStorage.setItem(YER, "goruldu"); } catch {}
    serit.hidden = true; boy();
  });
})();

// Aranan bulunamayınca çıkan düğme, talep formunu sayfadan ayrılmadan pencerede açar. Aranan ad forma yazılı gelir.
const talep = (() => {
  const pencere = document.querySelector(".talep");
  if (!pencere?.showModal) return null;
  const form = pencere.querySelector("form"), durum = form.querySelector(".bulten-durum"), aranan = form.querySelector("[data-aranan]"), not = form.querySelector("textarea");
  const robot = form.querySelector("[type=checkbox]"), tuzak = form.querySelector("[data-tuzak]"), dugme = form.querySelector("[type=submit]"), kapat = form.querySelector("[data-kapat]");
  let acildi = 0, tur = "";
  const ac = (yeniTur, ad) => {
    tur = yeniTur; acildi = Date.now();
    form.reset(); form.classList.remove("bitti"); durum.textContent = ""; kapat.textContent = "Vazgeçin";
    pencere.querySelector("h2").textContent = `Yeni ${tur} talebi`;
    form.querySelector("[data-etiket]").textContent = tur === "kişi" ? "Kimi ekleyelim?" : "Hangi konuyu ekleyelim?";
    form.querySelector("[data-sayfa]").value = `Yeni ${tur} talebi`;
    aranan.value = ad;
    pencere.showModal(); pencere.scrollTop = 0;
  };
  pencere.addEventListener("click", (e) => { if (e.target === pencere || e.target.closest("[data-kapat]")) pencere.close(); });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!aranan.value.trim()) { durum.textContent = tur === "kişi" ? "Önce kişinin adını yazın." : "Önce konuyu yazın."; return aranan.focus(); }
    if (!robot.checked) { durum.textContent = "“Robot değilim” kutusunu işaretleyin."; return robot.focus(); }
    if (tuzak.value || Date.now() - acildi < 3000) { durum.textContent = "Gönderilemedi. Birkaç saniye bekleyip yeniden deneyin."; return; }
    dugme.disabled = true; durum.textContent = "Gönderiliyor";
    try {
      // Formdaki görüş alanı boş kalmasın diye talep oraya da yazılır. Google yanıtı okutmaz (no-cors).
      const veri = new FormData(form);
      veri.set(not.name, [`Yeni ${tur} talebi: ${aranan.value.trim()}`, not.value.trim()].filter(Boolean).join("\n"));
      await fetch(`https://docs.google.com/forms/d/e/${pencere.dataset.form}/formResponse`, { method: "POST", mode: "no-cors", body: new URLSearchParams(veri) });
      durum.textContent = "Talebiniz gönderildi. Teşekkür ederiz.";
      form.classList.add("bitti"); kapat.textContent = "Kapatın"; kapat.focus();
      window.gtag && gtag("event", "yeni_talep");
    } catch { durum.textContent = "Gönderilemedi. Yazdıklarınız duruyor, bağlantınızı kontrol edip yeniden deneyin."; }
    dugme.disabled = false;
  });
  return ac;
})();

// Ana sayfada yorumcu özetleri ve konular sırayla geçer. İmleç ya da klavye üzerindeyken bekler, telefonda parmakla da kaydırılır.
document.querySelectorAll(".sahne").forEach((sahne) => {
  const alan = sahne.closest(".kutu"), kutu = alan.querySelector(".kutu-ust input"), panel = alan.querySelector(".secenek"), yok = panel.querySelector("p"), iste = panel.querySelector(".talep-ac"), tur = alan.classList.contains("kutu-kisi") ? "kişi" : "konu";
  const secenekler = [...panel.querySelectorAll("li")];
  const kareler = [...sahne.querySelectorAll("li")], dugmeler = alan.querySelector(".s-dugme"), dur = alan.querySelector(".s-dur");
  // Sayfa çizilirken KALDIGI (uret.py) geri dönen okurun son gördüğü kareyi açmış olabilir.
  const anahtar = "hsb-" + (tur === "konu" ? "konu" : "kisi");
  let sira = Math.max(0, kareler.findIndex((k) => k.classList.contains("acik"))), saat = 0, bekle = false, durdu = alan.classList.contains("kucuk") || matchMedia("(prefers-reduced-motion:reduce)").matches || !!alan.dataset.durdu;  // yalnız büyük kutu kendiliğinden geçer
  // Kaçıncıda olduğumuz, karenin kendi yazı renginde.
  const sayac = sahne.querySelector(".sayac");
  const say = () => { sayac.textContent = `${sira + 1} / ${kareler.length}`; sayac.style.cssText = kareler[sira].style.cssText; };
  const sakla = () => { try { sessionStorage.setItem(anahtar, JSON.stringify([kareler[sira].querySelector("a").getAttribute("href"), durdu])); } catch {} };
  const kur = () => {
    clearTimeout(saat);
    if (!durdu && !bekle) saat = setTimeout(() => (document.hidden ? kur() : git(1)), 6000);
  };
  const git = (n) => {
    kareler[sira].classList.remove("acik");
    sira = (sira + n + kareler.length) % kareler.length;
    kareler[sira].classList.add("acik"); say(); sakla();
    kur();
  };
  const yaz = () => {
    dur.classList.toggle("durdu", durdu);
    dur.setAttribute("aria-label", durdu ? "Geçişi başlat" : "Geçişi durdur");
  };
  dugmeler.addEventListener("click", (e) => {
    const d = e.target.closest("button");
    if (!d) return;
    if (d === dur) { durdu = !durdu; yaz(); sakla(); kur(); } else git(+d.dataset.adim);
  });
  // Video açılınca kutu o yorumda kalır.
  sahne.addEventListener("click", (e) => { if (e.target.closest(".an") && !durdu) { durdu = true; yaz(); sakla(); kur(); } });
  const uzerinde = (e) => { bekle = e; kur(); };
  alan.addEventListener("pointerenter", (e) => e.pointerType === "mouse" && uzerinde(true));
  alan.addEventListener("pointerleave", (e) => e.pointerType === "mouse" && uzerinde(false));
  alan.addEventListener("focusin", (e) => e.target.matches(":focus-visible") && uzerinde(true));
  alan.addEventListener("focusout", () => uzerinde(alan.matches(":hover") && matchMedia("(hover:hover)").matches));
  // Kutunun listesinde yazarak arama. Türkçe karakter ve büyük küçük harf fark etmez.
  const duz = (s) => s.toLocaleLowerCase("tr").replace(/ı/g, "i").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  const adlar = secenekler.map((x) => " " + duz(x.textContent + " " + x.dataset.yol));  // adresle "ekonomi" de bulunur
  let secili = null;
  const isaretle = (x) => {
    secili?.setAttribute("aria-selected", "false");
    secili = x || null;
    secili?.setAttribute("aria-selected", "true");
    secili ? kutu.setAttribute("aria-activedescendant", secili.id) : kutu.removeAttribute("aria-activedescendant");
    secili?.scrollIntoView({ block: "nearest" });
  };
  const suz = () => {
    const parca = duz(kutu.value).split(" ").filter(Boolean);
    secenekler.forEach((x, n) => { x.hidden = !parca.every((p) => adlar[n].includes(" " + p)); });
    // Kelime başında bulunamazsa kelimenin içinde de aranır.
    if (secenekler.every((x) => x.hidden)) secenekler.forEach((x, n) => { x.hidden = !parca.every((p) => adlar[n].includes(p)); });
    const ilk = secenekler.find((x) => !x.hidden);
    yok.textContent = ilk ? "" : tur === "kişi" ? "Bu isim sitede yok." : "Bu konu sitede yok.";
    iste.hidden = !!ilk || !talep;
    panel.scrollTop = 0;
    isaretle(parca.length ? ilk : null);
  };
  const ac = (e) => {
    if (e === !panel.hidden) return;
    panel.hidden = !e; alan.classList.toggle("ariyor", e);
    kutu.setAttribute("aria-expanded", e); kutu.value = ""; kutu.placeholder = e ? kutu.dataset.ipucu : "Arayın, seçin";
    suz();
  };
  iste.textContent = `Yeni ${tur} eklenmesini talep edin`;
  const talepEt = () => { const y = kutu.value.trim(); ac(false); kutu.blur(); talep(tur, y); };
  iste.addEventListener("click", talepEt);
  // Seçilen kare okura kalsın diye geçiş durur.
  const sec = (x) => {
    const n = kareler.findIndex((k) => k.querySelector("a").getAttribute("href") === x.dataset.yol);
    ac(false); kutu.blur();
    if (n >= 0) { durdu = true; yaz(); git(n - sira); }
  };
  kutu.addEventListener("focus", () => ac(true));
  kutu.addEventListener("click", () => ac(true));
  kutu.addEventListener("blur", () => ac(false));
  kutu.addEventListener("input", () => { const y = kutu.value; ac(true); kutu.value = y; suz(); });
  kutu.addEventListener("keydown", (e) => {
    if (e.isComposing) return;
    if (e.key === "Escape") return ac(false);
    if (e.key === "Enter") { e.preventDefault(); if (secili) sec(secili); else if (!iste.hidden) talepEt(); return; }
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault(); ac(true);
    const l = secenekler.filter((x) => !x.hidden), y = e.key === "ArrowDown" ? 1 : -1;
    if (l.length) isaretle(l[secili ? (l.indexOf(secili) + y + l.length) % l.length : y > 0 ? 0 : l.length - 1]);
  });
  panel.addEventListener("mousedown", (e) => e.preventDefault());
  panel.addEventListener("click", (e) => { const x = e.target.closest("li"); if (x) sec(x); });
  let x0 = null, y0 = 0;
  sahne.addEventListener("touchstart", (e) => { x0 = e.touches.length === 1 ? e.touches[0].clientX : null; y0 = e.touches[0].clientY; }, { passive: true });
  sahne.addEventListener("touchend", (e) => {
    if (x0 === null) return;
    const x = e.changedTouches[0].clientX - x0, y = e.changedTouches[0].clientY - y0;
    x0 = null;
    if (Math.abs(x) > 45 && Math.abs(x) > Math.abs(y) * 1.5) git(x < 0 ? 1 : -1);
  }, { passive: true });
  // Dar ekranda metin kısalır ama ilk video bağlantısı hep görünür: taşan metnin bağlantıdan önceki sözleri kırpılır.
  const metinler = [...sahne.querySelectorAll("p,.s-ozet,.s-tez")].filter((p) => p.querySelector(".an")).map((p) => ({ p, tam: p.innerHTML }));
  const tasan = (x) => x.p.scrollHeight > x.p.clientHeight + 11;  // pay: bağlantının dokunma boşluğu satırdan biraz taşar
  const sigdir = () => {
    metinler.forEach((x) => { x.p.innerHTML = x.tam; });
    const uzun = metinler.filter(tasan);
    uzun.forEach((x) => {
      const an = x.p.querySelector(".an");
      while (an.nextSibling) an.nextSibling.remove();
      x.kisa = x.p.innerHTML; x.az = 1; x.cok = an.parentNode.textContent.trim().split(/\s+/).length;
    });
    const yazili = (x, n) => {
      x.p.innerHTML = x.kisa;
      const an = x.p.querySelector(".an"), parca = [...x.p.childNodes].filter((y) => y !== an);
      parca.forEach((y) => {
        const s = y.textContent.split(/(?<=\s)/), al = Math.max(0, Math.min(n, s.length));
        n -= s.length;
        if (al < s.length) y.textContent = s.slice(0, al).join("");
      });
      if (n < 0) an.before("…\u00a0");
    };
    // Bütün metinler birlikte ikiye bölünerek denenir, sayfa az kez ölçülür.
    const sigan = uzun.filter((x) => tasan(x));
    for (let i = 0; i < 6; i++) {
      sigan.forEach((x) => yazili(x, (x.orta = Math.ceil((x.az + x.cok) / 2))));
      sigan.map(tasan).forEach((t, n) => { const x = sigan[n]; t ? (x.cok = x.orta - 1) : (x.az = x.orta); });
    }
    sigan.forEach((x) => yazili(x, x.az));
  };
  sigdir(); document.fonts?.ready.then(sigdir);
  let en = innerWidth;
  addEventListener("resize", () => { if (innerWidth !== en) { en = innerWidth; sigdir(); } });
  dugmeler.hidden = kutu.hidden = sayac.hidden = false; say(); yaz(); sakla(); kur();
});

// Görüş kutusu: sayfadan ayrılmadan Google Forms'a gönderir.
// Robotlara karşı: onay kutusu, görünmez tuzak alan, en az doldurma süresi. Form adresi HTML'de açık durmaz.
(() => {
  const form = document.querySelector(".gorus form");
  if (!form) return;
  const durum = form.querySelector(".gorus-durum"), dugme = form.querySelector("button"), alan = form.querySelector("textarea");
  const robot = form.querySelector(".robot input"), tuzak = form.querySelector("[data-tuzak]");
  let basladi = 0;
  form.addEventListener("input", (e) => { if (e.isTrusted) basladi ||= Date.now(); });
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!alan.value.trim()) { durum.textContent = "Önce görüşünüzü yazın."; return alan.focus(); }
    if (!robot.checked) { durum.textContent = "“Robot değilim” kutusunu işaretleyin."; return robot.focus(); }
    if (tuzak.value || !basladi || Date.now() - basladi < 3000) { durum.textContent = "Gönderilemedi. Birkaç saniye bekleyip yeniden deneyin."; return; }
    dugme.disabled = true; durum.textContent = "Gönderiliyor";
    try {
      // Google yanıtı okutmaz (no-cors). Yalnızca bağlantı koparsa hata görülür.
      await fetch(`https://docs.google.com/forms/d/e/${form.dataset.form}/formResponse`, { method: "POST", mode: "no-cors", body: new URLSearchParams(new FormData(form)) });
      form.reset(); basladi = 0; durum.textContent = "Gönderildi. Okuyacağız.";
      window.gtag && gtag("event", "gorus_gonder");
    } catch { durum.textContent = "Gönderilemedi. Yazdıklarınız duruyor, bağlantınızı kontrol edip yeniden deneyin."; }
    dugme.disabled = false;
  });
})();

// Haftalık bülten penceresi: yazının sonuna gelen okura bir kez çıkar. Kapatana 30 gün, kaydolana bir daha çıkmaz.
// Şeritle üst üste binmez, video oynarken ya da bir şey yazılırken araya girmez. Sayfa altındaki düğme her zaman açar.
(() => {
  const pencere = document.querySelector(".bulten:not(.talep)"), ac = document.querySelector(".bulten-ac");
  if (!pencere?.showModal) return;
  const YER = "hsb-bulten", GUN = 864e5, form = pencere.querySelector("form"), durum = form.querySelector(".bulten-durum");
  const posta = form.querySelector("[type=email]"), izin = form.querySelector("[type=checkbox]"), tuzak = form.querySelector("[data-tuzak]");
  const dugme = form.querySelector("[type=submit]"), kapat = form.querySelector("[data-kapat]");
  let acildi = 0, bitti = false;
  const oku = () => { try { return localStorage.getItem(YER); } catch { return "yok"; } };
  const yaz = (v) => { try { localStorage.setItem(YER, v); } catch {} };
  const goster = () => { if (pencere.open) return; acildi = Date.now(); pencere.showModal(); pencere.scrollTop = 0; };

  ac.hidden = false;
  ac.addEventListener("click", goster);
  pencere.querySelectorAll("[data-kapat]").forEach((d) => d.addEventListener("click", () => pencere.close()));
  pencere.addEventListener("click", (e) => { if (e.target === pencere) pencere.close(); });
  pencere.addEventListener("close", () => { if (oku() !== "kayit") yaz(String(Date.now())); });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (bitti) return;
    posta.value = posta.value.trim();
    if (!posta.validity.valid || !/@[^@\s]+\.[^@\s.]{2,}$/.test(posta.value)) { durum.textContent = "E-posta adresinizi kontrol edin."; return posta.focus(); }
    if (!izin.checked) { durum.textContent = "Bülteni almak istediğinizi belirten kutuyu işaretleyin."; return izin.focus(); }
    if (tuzak.value || Date.now() - acildi < 3000) { durum.textContent = "Gönderilemedi. Birkaç saniye bekleyip yeniden deneyin."; return; }
    dugme.disabled = true; durum.textContent = "Gönderiliyor";
    try {
      // Google yanıtı okutmaz (no-cors). Yalnızca bağlantı koparsa hata görülür.
      await fetch(`https://docs.google.com/forms/d/e/${pencere.dataset.form}/formResponse`, { method: "POST", mode: "no-cors", body: new URLSearchParams(new FormData(form)) });
      bitti = true; yaz("kayit"); form.reset();
      durum.textContent = "Adresiniz gönderildi. Bülten başladığında size yazacağız.";
      form.classList.add("bitti"); kapat.textContent = "Kapatın"; kapat.focus();
      window.gtag && gtag("event", "bulten_kayit");
    } catch { durum.textContent = "Gönderilemedi. Bağlantınızı kontrol edip yeniden deneyin."; }
    dugme.disabled = false;
  });

  // Yasal uyarıyı okuyanın önüne çıkmaz. Kayıt tutulamayan tarayıcıda her sayfada çıkmaması için kendiliğinden açılmaz.
  const son = oku();
  if (son === "kayit" || son === "yok" || Date.now() - Number(son || 0) < 30 * GUN || document.querySelector("main.yasal")) return;
  // Yazının (ana sayfada yorumcu listesinin) sonuna gelen okura çıkar. Sona atlayana hemen çıkmasın diye en az 20 saniye beklenir.
  const yazi = [...document.querySelectorAll("#yorumcular, article, .konu-govde")].at(-1), basla = Date.now();
  if (!yazi) return;
  const dene = () => {
    if (acildi || oku() !== son) return clearInterval(sayac);
    if (yazi.getBoundingClientRect().bottom > innerHeight * 1.3 || Date.now() - basla < 20000) return;
    if (document.hidden || document.querySelector("dialog[open],iframe") || document.activeElement?.closest("input,textarea")) return;
    goster();
  };
  const sayac = setInterval(dene, 1000);
})();

// Arama: isimler sayfada hazırdır, konular ilk açılışta yüklenen varlik/arama/ dizininde aranır: genel parçalar ve son iki ay. Daha eski aylar düğmeyle gelir.
// Türkçe karakter ve büyük küçük harf fark etmez ("ciftci" Çiftçi'yi bulur), ekler sorun olmaz ("ücret" ücreti de bulur).
(() => {
  const pencere = document.querySelector(".arama"), ac = document.querySelector(".ara-ac");
  if (!pencere?.showModal) return ac?.remove();
  const kutu = pencere.querySelector("input"), yok = pencere.querySelector(".yok"), iste = pencere.querySelector(".talep-ac"), govde = pencere.querySelector(".liste"), konular = pencere.querySelector(".konular");
  const HARF = { "â": "a", "ç": "c", "ğ": "g", "ı": "i", "î": "i", "ö": "o", "ş": "s", "ü": "u", "û": "u" };
  // Uzunluğu değiştirmez, böylece bulunan yer asıl metinde de aynı sıradadır.
  const duz = (s) => s.toLocaleLowerCase("tr").replace(/[^a-z0-9]/g, (h) => HARF[h] || " ");
  const sade = (s) => duz(s).replace(/ +/g, " ").trim();
  const adlar = [...pencere.querySelectorAll(".adlar li")].map((li) => ({ li, ad: sade(li.querySelector("b").textContent), hepsi: sade([...li.firstChild.children].map((x) => x.textContent).join(" ")) }));
  const eskiAra = pencere.querySelector(".eski-ara");
  let secili = -1, dizin = null, istek = null, hata = false, eskiAylar = [];

  const acik = () => [...adlar.filter((x) => !x.li.hidden).map((x) => x.li).sort((x, y) => x.style.order - y.style.order), ...konular.children];
  const sec = (n) => {
    const l = acik();
    pencere.querySelectorAll(".secili").forEach((x) => x.classList.remove("secili"));
    secili = l.length ? (n + l.length) % l.length : -1;
    if (secili >= 0) { l[secili].classList.add("secili"); l[secili].scrollIntoView({ block: "nearest" }); }
  };

  const getir = (ad) => fetch(`${pencere.dataset.kok}varlik/arama/${ad}.json`, { cache: "no-cache" }).then((y) => { if (!y.ok) throw 0; return y.json(); });
  const ekle = (d) => {
    const n = dizin.sayfa.length;
    dizin.sayfa.push(...d.sayfa);
    dizin.parca.push(...d.parca.map(([s, id, bas, metin]) => ({ s: s + n, id, bas, metin, duz: " " + duz(metin), basDuz: " " + duz(bas) })));
  };
  const tazele = () => { if (kutu.value.trim()) suz(); };
  const yukle = () => {
    hata = false;
    istek ||= getir("liste")
      .then((l) => Promise.all([...l.genel, ...l.gunluk.slice(0, 2)].map(getir)).then((hepsi) => { dizin = { sayfa: [], parca: [] }; hepsi.forEach(ekle); eskiAylar = l.gunluk.slice(2); }))
      .catch(() => { istek = null; hata = true; })
      .finally(tazele);
  };
  eskiAra.addEventListener("click", () => {
    const aylar = eskiAylar;
    eskiAylar = []; eskiAra.hidden = true; kutu.focus();
    Promise.all(aylar.map(getir)).then((l) => l.forEach(ekle)).catch(() => { eskiAylar = aylar; }).finally(tazele);
  });

  // Kelime başından eşleşir. Sondaki p ve k, ek alınca yumuşayabilir (kitap, kitabı). İki harfe kadar olanlar tam kelime olmalı.
  const kalip = (p) => new RegExp(" (" + (p.length < 3 ? p + "(?= |$)" : p.length > 3 ? p.replace(/p$/, "[pb]").replace(/k$/, "[kg]").replace(/t$/, "[td]") : p) + ")", "g");
  const bul = (parca) => {
    const k = parca.map(kalip), tam = " " + parca.join(" "), sayfalar = new Map();
    for (const p of dizin.parca) {
      if (!k.every((r) => p.duz.search(r) >= 0 || p.basDuz.search(r) >= 0)) continue;
      if (!k.some((r) => p.duz.search(r) >= 0)) continue;
      const puan = (p.id === "icerik" ? 20 : 0) + (parca.length > 1 && p.duz.includes(tam) ? 6 : 0) + k.reduce((n, r) => n + (p.basDuz.search(r) >= 0 ? 3 : 0) + Math.min(3, (p.duz.match(r) || []).length), 0);
      if (!sayfalar.has(p.s)) sayfalar.set(p.s, []);
      sayfalar.get(p.s).push({ p, puan });
    }
    // Her sayfadan en iyi üç yer, en çok geçen sayfa önce.
    return [...sayfalar.values()].map((l) => l.sort((x, y) => y.puan - x.puan)).sort((x, y) => y[0].puan - x[0].puan || y.length - x.length)
      .flatMap((l) => l.slice(0, 3).map((x) => x.p));
  };

  const parcaYaz = (kap, p, parca) => {
    const yer = [];
    parca.map(kalip).forEach((r) => { for (const m of p.duz.matchAll(r)) yer.push([m.index, m.index + m[1].length]); });
    yer.sort((x, y) => x[0] - y[0]);
    let bas = Math.max(0, yer[0][0] - 60), son = Math.min(p.metin.length, bas + 190);
    if (bas) bas = p.metin.indexOf(" ", bas) + 1;
    if (son < p.metin.length) son = p.metin.lastIndexOf(" ", son);
    let i = bas;
    if (bas) kap.append("…");
    for (const [a, b] of yer) {
      if (a < i || b > son) continue;
      const mark = document.createElement("mark");
      mark.textContent = p.metin.slice(a, b);
      kap.append(p.metin.slice(i, a), mark);
      i = b;
    }
    kap.append(p.metin.slice(i, son) + (son < p.metin.length ? "…" : ""));
  };

  const konuYaz = (parca) => {
    konular.replaceChildren();
    if (!dizin || parca.join("").length < 2) return false;
    let l = bul(parca), yakin = false;
    if (!l.length) {
      const kisa = parca.map((p) => (p.length > 5 ? p.slice(0, Math.max(5, p.length - 3)) : p));
      if (kisa.join() !== parca.join()) { l = bul(kisa); yakin = l.length > 0; parca = kisa; }
    }
    konular.append(...l.slice(0, 90).map((p) => {
      const [yol, ad, h, o] = dizin.sayfa[p.s], li = document.createElement("li"), a = document.createElement("a");
      const ust = document.createElement("b"), bas = document.createElement("i"), metin = document.createElement("p");
      li.style.cssText = `--h:${h};--o:${o}`;
      a.href = pencere.dataset.kok + yol + "#" + p.id;
      ust.textContent = ad; bas.textContent = p.bas;
      parcaYaz(metin, p, parca);
      a.append(ust, bas, metin); li.append(a);
      return li;
    }));
    return yakin;
  };

  iste.addEventListener("click", () => { const y = kutu.value.trim(); pencere.close(); talep("kişi", y); });

  const suz = () => {
    const parca = sade(kutu.value).split(" ").filter(Boolean), bitisik = parca.join("");
    adlar.forEach((x) => {
      x.li.hidden = !(parca.every((p) => x.hepsi.includes(p)) || x.ad.replace(/ /g, "").includes(bitisik));
      // Aranan harflerle başlayan adlar önce gelir.
      x.li.style.order = parca.length && !parca.every((p) => (" " + x.ad).includes(" " + p)) ? 1 : 0;
    });
    const yakin = konuYaz(parca), var_ = acik().length;
    yok.textContent = !parca.length ? "" : hata ? "Sayfa metinleri yüklenemedi, şimdilik yalnızca isimler aranıyor."
      : !dizin ? "Sayfalarda aranıyor" : yakin ? "Tam karşılığı bulunamadı, yakın sonuçlar gösteriliyor." : var_ ? "" : "Bu aramayla eşleşen bir isim ya da konu bulunamadı.";
    iste.hidden = !talep || !parca.length || !!var_ || (!dizin && !hata);
    eskiAra.hidden = !parca.length || !eskiAylar.length;
    govde.scrollTop = 0;
    if (parca.length) sec(0); else { secili = -1; pencere.querySelectorAll(".secili").forEach((x) => x.classList.remove("secili")); }
  };
  const goster = () => { kutu.value = ""; suz(); yukle(); pencere.showModal(); kutu.focus(); };
  ac.addEventListener("click", goster);
  kutu.addEventListener("input", suz);
  kutu.addEventListener("keydown", (e) => {
    if (e.isComposing) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); sec(e.key === "ArrowDown" ? secili + 1 : Math.max(secili, 0) - 1); }
    if (e.key === "Enter") { e.preventDefault(); acik()[secili]?.firstChild.click(); }
  });
  // Sonuç açık olan sayfadaysa pencere kapanır, sayfa o yere kayar.
  pencere.addEventListener("click", (e) => { if (e.target === pencere || e.target.closest(".liste a")) pencere.close(); });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || pencere.open || e.target.closest("input,textarea")) return;
    e.preventDefault(); goster();
  });
})();

(() => {
  const $ = (s, k = document) => k.querySelector(s);
  const $$ = (s, k = document) => [...k.querySelectorAll(s)];
  const kutu = $("#oynatici");
  if (!kutu) return;
  const dok = kutu.closest(".dok");
  const ekran = $(".ekran", kutu), hata = $(".hata", kutu);
  const anlar = $$("article [data-v], .olay [data-v], .soru [data-v], .kart [data-v]");
  const dar = matchMedia("(max-width:899px),(max-height:500px)");
  let suanki = null, oynatici = null, basladi = false, acilis = null;

  const dakika = (s) => {
    const p = [Math.floor(s / 3600), Math.floor((s % 3600) / 60), s % 60];
    return (p[0] ? p[0] + ":" + String(p[1]).padStart(2, "0") : p[1]) + ":" + String(p[2]).padStart(2, "0");
  };
  const adres = (d) => `https://www.youtube.com/watch?v=${d.v}&t=${d.s}s`;
  const olc = (ad, veri) => window.gtag && gtag("event", ad, veri);

  // Künyeyi, kapak resmini ve şeritteki işareti seçilen ana getirir.
  function goster(d) {
    suanki = { v: d.v, s: +d.s, g: d.g, t: d.t };
    $(".k-ad", kutu).textContent = d.t;
    $(".k-gun", kutu).textContent = `${d.g}, ${dakika(+d.s)}`;
    $(".disari", kutu).href = adres(d);
    if (!basladi) ekran.style.backgroundImage = `url(https://i.ytimg.com/vi/${d.v}/hqdefault.jpg)`;
    $$(".caliyor").forEach((x) => x.classList.remove("caliyor"));
    $$(`.serit i[data-g="${d.g}"]`).forEach((x) => {
      if (!dok || x.dataset.v === d.v) x.classList.add("caliyor");
    });
    if (basladi) $$(`a[data-v="${d.v}"][data-s="${d.s}"]`).forEach((x) => x.classList.add("caliyor"));
  }

  let api;
  const apiYukle = () => (api ||= new Promise((tamam, olmadi) => {
    window.onYouTubeIframeAPIReady = tamam;
    const s = document.createElement("script");
    s.src = "https://www.youtube.com/iframe_api";
    s.onerror = olmadi;
    document.head.append(s);
    setTimeout(olmadi, 6000);
  }));

  function acilamadi() {
    hata.innerHTML = "";
    const a = document.createElement("a");
    a.href = adres(suanki); a.target = "_blank"; a.rel = "noopener";
    a.textContent = "Bu videoyu YouTube’da, aynı saniyeden izleyin";
    hata.append("Kanal bu videonun başka sitelerde açılmasına izin vermiyor.", document.createElement("br"), a);
    hata.hidden = false;
  }

  function sade() {
    // API gelmezse düz iframe ile aynı saniyeden aç.
    const f = document.createElement("iframe");
    f.src = `https://www.youtube.com/embed/${suanki.v}?start=${suanki.s}&autoplay=1&playsinline=1&rel=0`;
    f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
    f.allowFullscreen = true; f.title = suanki.t; f.id = "yt";
    $("#yt").replaceWith(f);
  }

  let hazir = false, kuruluyor = false;
  async function oynat(d) {
    basladi = true;
    if (dok) dok.hidden = false;
    // Telefonda geri tuşu sayfadan çıkarmaz, pencereyi kapatır. Kayıt eklenirken sayfanın yeri değişmesin diye kaydırma elle bırakılır.
    if (dar.matches && !history.state?.video) {
      history.scrollRestoration = "manual";
      acilis = location.href;
      history.pushState({ video: 1 }, "");
    }
    kutu.classList.add("basladi");
    hata.hidden = true;
    goster(d);
    olc("an_oynat", { video: d.v, saniye: d.s });
    if (hazir) return oynatici.loadVideoById({ videoId: d.v, startSeconds: +d.s });
    if (kuruluyor) return;
    kuruluyor = true;
    try {
      await apiYukle();
      const ilk = suanki;
      oynatici = new YT.Player("yt", {
        videoId: ilk.v, width: "100%", height: "100%",
        playerVars: { start: ilk.s, autoplay: 1, playsinline: 1, rel: 0, origin: location.origin },
        events: {
          onStateChange: (e) => { if (!basladi && e.data === 1) oynatici.stopVideo(); },
          onReady: () => {
            hazir = true;
            if (!basladi) return oynatici.stopVideo();  // yüklenirken kapatılmış
            if (suanki.v !== ilk.v || suanki.s !== ilk.s) oynatici.loadVideoById({ videoId: suanki.v, startSeconds: suanki.s });
            else oynatici.playVideo();
          },
          onError: acilamadi,
        },
      });
    } catch { kuruluyor = false; if (basladi) sade(); }
  }

  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-v]");
    if (a && !e.metaKey && !e.ctrlKey && !e.shiftKey) { e.preventDefault(); oynat(a.dataset); }
    const ab = e.target.closest(".abone");
    if (ab) olc(ab.dataset.kaynak ? "kaynak_kanal_tikla" : "abone_tikla", { yer: ab.dataset.yer, kisi: ab.dataset.kaynak });
  });
  $(".baslat", kutu).addEventListener("click", () => suanki && oynat(suanki));

  // Anı ekranın ortasına getirir. Geniş ekranda video sütunu görünür kalsın diye makalenin dışına taşmaz.
  const kaydir = (x) => {
    if (!x) return;
    const g = $(".govde"), r = x.getBoundingClientRect();
    if (!g || innerWidth < 900) return x.scrollIntoView({ block: "center" });
    const k = g.getBoundingClientRect();
    scrollBy({ top: Math.max(k.top, Math.min(r.top + r.height / 2 - innerHeight / 2, k.bottom - innerHeight)) });
  };
  const adim = (n) => {
    if (!anlar.length) return;
    const i = anlar.findIndex((x) => x.dataset.v === suanki.v && +x.dataset.s === suanki.s);
    const x = anlar[(i + n + anlar.length) % anlar.length];
    basladi ? oynat(x.dataset) : goster(x.dataset);
    kaydir(x);
  };
  $(".geri", kutu).addEventListener("click", () => adim(-1));
  $(".ileri", kutu).addEventListener("click", () => adim(1));
  // Önce pencere kapanır, sonra video durur: oynatıcı cevap vermese de okur pencerede kalmaz.
  const kapat = () => {
    // Üstte duran video küçülünce okunan yer kaymasın. Safari bunu kendiliğinden yapmaz.
    const okunan = document.elementFromPoint(innerWidth / 2, innerHeight * 0.8), yer = okunan?.getBoundingClientRect().top;
    if (!dok && okunan && !kutu.contains(okunan)) requestAnimationFrame(() => requestAnimationFrame(() => {
      const fark = okunan.getBoundingClientRect().top - yer;
      if (Math.abs(fark) > 2) scrollBy({ top: fark, behavior: "instant" });
    }));
    basladi = false;
    kutu.classList.remove("basladi");
    if (dok) dok.hidden = true;
    hata.hidden = true;
    $$(".caliyor").forEach((x) => x.classList.remove("caliyor"));
    try {
      if (hazir) oynatici.stopVideo();
      else if (!kuruluyor && $("#yt").tagName === "IFRAME") {
        const bos = document.createElement("div"); bos.id = "yt";
        $("#yt").replaceWith(bos);
      }
    } catch {}
  };
  $(".kapat", kutu).addEventListener("click", () => { kapat(); if (history.state?.video) history.back(); });
  addEventListener("popstate", () => {
    if (acilis !== location.href || history.state?.video) return;
    acilis = null;
    if (basladi) kapat();
    setTimeout(() => { history.scrollRestoration = "auto"; });
  });
  if (history.state?.video) history.replaceState(null, "");  // başka sayfadan geri dönüldü, pencere artık açık değil

  // Şerit: imlece en yakın gün seçilir.
  $$(".serit").forEach((s) => {
    const cizgi = $$("i", s), alan = $(".cizgiler", s);
    const bul = (e) => {
      const r = alan.getBoundingClientRect(), x = ((e.clientX - r.left) / r.width) * 100;
      return cizgi.reduce((a, b) => Math.abs(parseFloat(b.style.left) - x) < Math.abs(parseFloat(a.style.left) - x) ? b : a);
    };
    let balon;
    const temizle = () => { $(".yakin", s)?.classList.remove("yakin"); balon?.remove(); balon = null; };
    s.addEventListener("pointermove", (e) => {
      if (e.pointerType === "touch") return;
      const i = bul(e);
      if (i.classList.contains("yakin")) return;
      temizle(); i.classList.add("yakin");
      balon = document.createElement("span"); balon.className = "balon";
      balon.textContent = i.dataset.t === "Alıntı" ? i.dataset.g : `${i.dataset.g}: ${i.dataset.t}`;
      s.append(balon);
      const ust = parseFloat(i.style.left) / 100 * s.clientWidth - balon.offsetWidth / 2;
      balon.style.left = Math.max(0, Math.min(ust, s.clientWidth - balon.offsetWidth)) + "px";
    });
    s.addEventListener("pointerleave", temizle);
    s.addEventListener("click", (e) => {
      const d = bul(e).dataset;
      const kisi = s.closest(".kisi");
      oynat(kisi && d.t === "Alıntı" ? { ...d, t: $(".isim", kisi).textContent } : { ...d });
      // Kişinin kendi şeridinde makale de o günün anlatıldığı yere kayar.
      if (!kisi && !dok) kaydir(anlar.find((x) => x.dataset.v === d.v && x.dataset.s === d.s));
    });
  });

  // Video başlamadan önce pencere, okunan paragrafın videosunu gösterir.
  if (!dok) {
    goster(kutu.dataset);
    const g = new IntersectionObserver((k) => {
      if (basladi) return;
      const x = k.filter((y) => y.isIntersecting).pop();
      if (x) goster(x.target.dataset);
    }, { rootMargin: "-35% 0px -50% 0px" });
    anlar.forEach((x) => g.observe(x));
  }
})();
