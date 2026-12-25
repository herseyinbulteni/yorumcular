// Bilgilendirme şeridi ve çerez izni. Google Analytics yalnızca "Kabul ediyorum" denince yüklenir.
(() => {
  const serit = document.querySelector(".onay"), kimlik = document.currentScript.dataset.analitik;
  if (!serit) return;
  const YER = "hsb-onay", kok = document.documentElement;
  let karar = null, donus = null, yuklendi = false;
  try { karar = localStorage.getItem(YER); } catch {}

  const olcumAc = () => {
    if (!kimlik) return;
    window["ga-disable-" + kimlik] = false;
    if (yuklendi) return;
    yuklendi = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { dataLayer.push(arguments); };
    gtag("js", new Date()); gtag("config", kimlik);
    const s = document.createElement("script");
    s.async = true; s.src = "https://www.googletagmanager.com/gtag/js?id=" + kimlik;
    document.head.append(s);
  };
  const olcumKapat = () => {
    if (kimlik) window["ga-disable-" + kimlik] = true;
    document.cookie.split("; ").map((c) => c.split("=")[0]).filter((ad) => ad.startsWith("_ga")).forEach((ad) => {
      ["", "; domain=" + location.hostname, "; domain=." + location.hostname].forEach((alan) => { document.cookie = `${ad}=; path=/; max-age=0${alan}`; });
    });
  };

  // Şerit açıkken alttaki sabit öğeler onun üstünde durur, sayfanın sonu altında kalmaz.
  const boy = () => kok.style.setProperty("--onay", (serit.hidden ? 0 : serit.offsetHeight) + "px");
  new ResizeObserver(boy).observe(serit);
  const goster = (acik) => {
    serit.hidden = !acik; boy();
    document.querySelectorAll("[data-onay-ac]").forEach((d) => { d.hidden = acik && !donus; });
  };

  document.addEventListener("click", (e) => {
    const ac = e.target.closest("[data-onay-ac]"), sec = e.target.closest("[data-onay]");
    if (ac) { donus = ac; goster(true); serit.querySelector("button").focus(); }
    if (!sec) return;
    karar = sec.dataset.onay;
    try { localStorage.setItem(YER, karar); } catch {}
    karar === "kabul" ? olcumAc() : olcumKapat();
    goster(false);
    donus?.focus({ preventScroll: true }); donus = null;
  });

  // "kabul" dışındaki her durumda, eski "Anladım" düzeninden kalan "goruldu" dahil, ölçüm kapalıdır ve kalan çerezler silinir.
  karar === "kabul" ? olcumAc() : olcumKapat();
  goster(karar !== "kabul" && karar !== "red");
})();

// Ana sayfanın üstünde yorumcu özetleri sırayla geçer. İmleç ya da klavye üzerindeyken bekler.
(() => {
  const sahne = document.querySelector(".sahne");
  if (!sahne) return;
  const kareler = [...sahne.querySelectorAll("li")], dugmeler = sahne.querySelector(".s-dugme"), dur = sahne.querySelector(".s-dur");
  let sira = 0, saat = 0, bekle = false, durdu = matchMedia("(prefers-reduced-motion:reduce)").matches;
  const kur = () => {
    clearTimeout(saat);
    if (!durdu && !bekle) saat = setTimeout(() => (document.hidden ? kur() : git(1)), 6000);
  };
  const git = (n) => {
    kareler[sira].classList.remove("acik");
    sira = (sira + n + kareler.length) % kareler.length;
    kareler[sira].classList.add("acik");
    dugmeler.style.cssText = kareler[sira].style.cssText;
    kur();
  };
  const yaz = () => {
    dur.classList.toggle("durdu", durdu);
    dur.setAttribute("aria-label", durdu ? "Geçişi başlat" : "Geçişi durdur");
  };
  dugmeler.addEventListener("click", (e) => {
    const d = e.target.closest("button");
    if (!d) return;
    if (d === dur) { durdu = !durdu; yaz(); kur(); } else git(+d.dataset.adim);
  });
  const uzerinde = (e) => { bekle = e; kur(); };
  sahne.addEventListener("pointerenter", (e) => e.pointerType === "mouse" && uzerinde(true));
  sahne.addEventListener("pointerleave", (e) => e.pointerType === "mouse" && uzerinde(false));
  sahne.addEventListener("focusin", (e) => e.target.matches(":focus-visible") && uzerinde(true));
  sahne.addEventListener("focusout", () => uzerinde(sahne.matches(":hover") && matchMedia("(hover:hover)").matches));
  dugmeler.style.cssText = kareler[0].style.cssText;
  dugmeler.hidden = false; yaz(); kur();
})();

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

// İsim arama: Türkçe karakter ve büyük küçük harf fark etmez ("ciftci" Çiftçi'yi bulur).
(() => {
  const pencere = document.querySelector(".arama"), ac = document.querySelector(".ara-ac");
  if (!pencere?.showModal) return ac?.remove();
  const kutu = pencere.querySelector("input"), yok = pencere.querySelector(".yok");
  const sade = (s) => s.toLocaleLowerCase("tr").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i").replace(/[^a-z0-9]+/g, " ").trim();
  const liste = [...pencere.querySelectorAll("li")].map((li) => ({ li, a: li.firstChild, ad: sade(li.querySelector("b").textContent), hepsi: sade([...li.firstChild.children].map((x) => x.textContent).join(" ")) }));
  let secili = -1;
  const acik = () => liste.filter((x) => !x.li.hidden).sort((x, y) => x.li.style.order - y.li.style.order);
  const sec = (n) => {
    const l = acik();
    secili = l.length ? (n + l.length) % l.length : -1;
    liste.forEach((x) => x.li.classList.remove("secili"));
    if (secili >= 0) { l[secili].li.classList.add("secili"); l[secili].li.scrollIntoView({ block: "nearest" }); }
  };
  const suz = () => {
    const parca = sade(kutu.value).split(" ").filter(Boolean), bitisik = parca.join("");
    liste.forEach((x) => {
      const uyar = parca.every((p) => x.hepsi.includes(p)) || x.ad.replace(/ /g, "").includes(bitisik);
      x.li.hidden = !uyar;
      // Aranan harflerle başlayan adlar önce gelir.
      x.li.style.order = parca.length && !parca.every((p) => (" " + x.ad).includes(" " + p)) ? 1 : 0;
    });
    yok.textContent = acik().length ? "" : "Bu isimde bir sayfa henüz yok.";
    pencere.querySelector("ul").scrollTop = 0;
    if (parca.length) sec(0); else { secili = -1; liste.forEach((x) => x.li.classList.remove("secili")); }
  };
  const goster = () => { kutu.value = ""; suz(); pencere.showModal(); kutu.focus(); };
  ac.addEventListener("click", goster);
  kutu.addEventListener("input", suz);
  kutu.addEventListener("keydown", (e) => {
    if (e.isComposing) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); sec(e.key === "ArrowDown" ? secili + 1 : Math.max(secili, 0) - 1); }
    if (e.key === "Enter") { e.preventDefault(); acik()[secili]?.a.click(); }
  });
  pencere.addEventListener("click", (e) => { if (e.target === pencere) pencere.close(); });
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
  const anlar = $$("article [data-v], .olay [data-v]");
  let suanki = null, oynatici = null, basladi = false;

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
          onReady: () => {
            hazir = true;
            if (suanki.v !== ilk.v || suanki.s !== ilk.s) oynatici.loadVideoById({ videoId: suanki.v, startSeconds: suanki.s });
            else oynatici.playVideo();
          },
          onError: acilamadi,
        },
      });
    } catch { kuruluyor = false; sade(); }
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
  $(".kapat", kutu).addEventListener("click", () => {
    if (hazir) oynatici.stopVideo();
    $$(".caliyor").forEach((x) => x.classList.remove("caliyor"));
    if (dok) dok.hidden = true;
  });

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
