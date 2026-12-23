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
    a.textContent = "Bu videoyu YouTube’da, aynı saniyeden izle";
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
    if (ab) olc("abone_tikla", { yer: ab.dataset.yer });
  });
  $(".baslat", kutu).addEventListener("click", () => suanki && oynat(suanki));

  const adim = (n) => {
    if (!anlar.length) return;
    const i = anlar.findIndex((x) => x.dataset.v === suanki.v && +x.dataset.s === suanki.s);
    const x = anlar[(i + n + anlar.length) % anlar.length];
    basladi ? oynat(x.dataset) : goster(x.dataset);
    x.scrollIntoView({ block: "center" });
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
