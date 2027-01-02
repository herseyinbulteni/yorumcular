# herseyinbulteni.com

Her gün yenilenen yorumcu portalı: günlük yorumlar, yorumcu ve konu sayfaları, 2026 değerlendirmeleri. Sitede yorumcu ya da sayfa sayısı yazılmaz, liste sürekli büyüyor. Statik site, GitHub Pages `main` dalının kökünden yayınlar. HTML dosyaları elle değiştirilmez, `kaynak/` klasöründen üretilir.

## Sayfa ekleme ya da düzeltme

1. Metin: `kaynak/icerik/<slug>.txt`
2. Yeni kişiyse `kaynak/kisiler.json` içine ad, satırlar, kanal ve renkler
3. `python3 kaynak/uret.py`
4. Yeni kişiyse önce `node kaynak/harf-olc.js`, sonra `uret.py`, en son `node kaynak/kart.js` (ikisi de Playwright ister)

### Yalnız günlük yorumu olan kişiler

2026 özeti yazılmayan yeni kişinin `kaynak/icerik` dosyası olmaz. `kaynak/kisiler.json` kaydına iki alan eklenir: `tanitim` (üçüncü kişi anlatımıyla bir iki cümle, kim olduğu ve ne anlattığı) ve gerekiyorsa `not` ("Hukuki tavsiye değildir." gibi). Kanalın adı kişinin adından farklıysa `kanal_adi` da yazılır, düğmede o görünür. Sayfa, kişinin ilk kartı `kaynak/gunluk/` içine girince kendiliğinden açılır. O güne kadar kişi sitede hiç görünmez. Sayfada tanıtım, kanal düğmesi ve son yorumlar durur, 2026 bölümü, yıl şeridi ve 2026 arşivinde satır çıkmaz. `_farklar.txt` ve `ozet-an.txt` satırı gerekmez. Aynı iki alan `kanallar` içindeki çok kişili bir kanala da yazılabilir: kanal sayfası, `kanal` alanı o kanal olan kişilerin kartlarını toplar ve ilk kartla açılır. Kayıt eklenince `node kaynak/harf-olc.js`, sayfa ilk açıldığında `node kaynak/kart.js <slug>` çalıştırılır.

## Metin biçimi

```
baslik: Makalenin başlığı
tez: Bir iki cümlelik öz (ana sayfa ve giriş). Üçüncü kişi anlatımıyla, kişinin kendi sözü sanılmasın
ozet: Arama motoru açıklaması
kapsam: Kaç video, hangi aralık
son: Sayfa sonundaki kapanış cümlesi, yanında kaynak kanalın düğmesi durur
---
Paragraf metni. <Etiket|gün.ay|videoId@saniye>

## Ay | Bölüm başlığı

> "Videodan birebir alıntı" <Etiket|gün.ay|videoId@saniye> Söyleyen konuksa adı

- Liste maddesi <Etiket|gün.ay|videoId@saniye>
```

`kaynak/icerik/_olaylar.txt` ana sayfadaki "Aynı olay, farklı sözler" bölümüdür. İşarette etiket yerine kişinin slug'ı yazılır.

`kaynak/icerik/_farklar.txt` kişi sayfalarının altındaki "Aynı yıla farklı bakanlar" bölümüdür. Her blokta konu, olayı hiç bilmeyen birine anlatan bir cümle ve iki kişinin tarafsız yazılmış görüşü durur, kart makale okunmadan anlaşılmalı. Her kişinin en az üç bloğu olmalı, yoksa `uret.py` durur. Yeni kişi eklenince en az üç blok yazılır, daha güçlü bir karşıtlık varsa eskilerin blokları da yenilenir.

## Haftalık özet

Her hafta bir dosya: `kaynak/haftalik/<haftanın pazarı>.txt`, örneğin `2026-12-27.txt`. Sonra `python3 kaynak/uret.py` ve `node kaynak/kart.js haftalik-2026-12-27`. Hafta sayfası, `haftalik/` dizini, ana sayfadaki bölüm ve menü bağlantısı kendiliğinden oluşur. Klasörde hiç sayı yoksa sitede bu bölüm görünmez.

```
baslik: Haftanın başlığı
tez: Bir iki cümlelik öz
ozet: Arama motoru açıklaması
---
## Konu başlığı

{can-atakli} şunu anlattı. <Etiket|gün.ay|videoId@saniye>

> "Videodan birebir alıntı" <Etiket|gün.ay|videoId@saniye> {can-atakli}

# Kim ne konuştu
can-atakli: Bir iki cümle. <Etiket|gün.ay|videoId@saniye>
```

`{slug}` kişinin adını yazar ve sayfasına bağlar. Konu bölümündeki etiketlerde kimin konuştuğu da yazılır (`Can Ataklı, asgari ücret`), çünkü oynatıcının altında etiket görünür. “Kim ne konuştu” satırlarında ad kendiliğinden eklenir. Haftanın dışından bir video, tanınmayan isim ya da söyleyeni belli olmayan alıntı varsa `uret.py` durur. O hafta videosu olmayanlar yazılmaz ve sayfada belirtilmez. Bülten e-postasının gövdesini `python3 kaynak/bulten_govde.py 2026-12-27 <klasör>` aynı metinden kurar, bir şey göndermez.

Videosuna bilerek bağlantı verilmeyen kişinin satırı `<bağlantısız>` ile biter. Listelenmesi istenmeyen sayının metni `kaynak/liste-disi/` klasörüne konur. Bu klasör depoya girmez. Böyle bir sayfa menüde, ana sayfada, aramada ve `sitemap.xml` içinde yer almaz, `noindex` taşır.

## Yorumcuların bülten tercihleri

`ozel/` altındaki tercih sayfası elle yazılır, `uret.py` ona dokunmaz. Kişiye özel kod adresin # sonrasında gelir ve yalnızca e-postada bulunur. Kod, ad ve e-posta adresi depoya yazılmaz. Sayfa menüde, aramada ve `sitemap.xml` içinde yer almaz, `noindex` taşır, ölçüm yüklemez.

## Konu sayfaları

Her konu bir dosya: `kaynak/konu/<konu>.txt`. Sonra `python3 kaynak/uret.py` ve `node kaynak/kart.js konu-<konu>`. Konu sayfası, `konu/` dizini, menü bağlantısı, kişi sayfalarındaki konu bağlantıları ve arama kaydı kendiliğinden oluşur.

**Gündem.** #trend konular kutusunda hep son 7 günde en çok ayrı kişinin konuştuğu 12 konu durur (`uret.py` içinde `KUTU_KONU`), eşitlikte en yeni konuşulan öndedir. Daha çok konuşulan bir konu gelince sondaki çıkar, puanı azalan konu yerine geçen olmadıkça kalır. Kutu, sırası ve YouTube Yayıncıları kutusundaki etiketler her üretimde `kaynak/gunluk/` kartlarından yeniden sayılır. Yeni konu, son 7 günde en az 3 ayrı kişi aynı şeyi konuşunca açılır. Kutuya giremeyen konu en az 2 kişi konuştukça `konu/` sayfasında gündemdekiler arasında kalır (`gunluk.gundem`, eşikler `PENCERE, ACILIR, KALIR`). Video değil kişi sayılır, `@` satırlarında yan yana konuşanlar da sayılır. Bu sayı kutuda konunun trend puanıdır ("8🔥"). Gündemden düşen konunun dosyası ve sayfası silinmez: `konu/` sayfasında "Önceki konular" altında ve kutunun arama listesinde "(arşiv)" diye durur, yeniden konuşulursa aynı adresle döner.

Her güncellemede: kartların konusu yazılır, `uret.py` çalıştırılır. Çıktıda kutudaki 12 konu, kutuya girmeyenler, açılan konular ve konusuz kartlar listelenir. Konusuz kartların en az üçü (ayrı kişiler) aynı şeyi anlatıyorsa yeni `kaynak/konu/<konu>.txt` açılır, kartlara yazılır, `harman.txt` satırı eklenir, `node kaynak/kart.js konu-<konu>` çalıştırılır. Var olan konuyla aynı şeyi anlatan ikinci konu açılmaz, önceki konulara da bakılır. Ad kısa ve tarafsız olur, kart zorla konuya bağlanmaz. Yeni konuda soru bölümü şart değildir, giriş paragrafı yeter: görüşler kartlardan gelir. `harman.txt` satırı yalnız kutudaki konular için istenir, kutuya dönen konunun satırı yeniden yazılır.

```
sira: Listedeki yeri (isteğe bağlı)
ad: Kısa ad
baslik: Giriş başlığı
tez: Bir iki cümlelik öz
ozet: Arama motoru açıklaması
not: Sayfa sonundaki uyarı (isteğe bağlı, ekonomi konularında "yatırım tavsiyesi değildir")
ara: konuyu bulan düzenli ifade, küçük harfle
---
Giriş paragrafı.

## Soru
Soruyu anlamak için gereken olay ve tarih, tek paragraf.
can-atakli: Görüşü, bizim cümlemizle. <videoId@saniye>
```

- Her soruda en az iki ayrı kişi olur. Görüş yalnızca kişinin kendi sayfasında anlatılana dayanır, konuğun sözü kişiye mal edilmez.
- `<videoId@saniye>` kişinin kendi sayfasındaki bir an olmalı, tarih ve etiket oradan alınır. An o sayfada yoksa ya da silindiyse `uret.py` durur ve yerini söyler.
- Siteye yeni biri eklenince ilgili konulara birer satır görüşü yazılır. Yazılana kadar, sayfası `ara` ifadesiyle eşleşirse konunun altındaki "Bu konu şu sayfalarda da geçiyor" listesinde kendiliğinden görünür.

## Günlük yorumlar

Her gün bir dosya: `kaynak/gunluk/<YYYY-AA-GG>.txt`. Gün, videonun yayımlandığı gündür. Dosyayı ekleyip `python3 kaynak/uret.py` çalıştırın, gerisi kendiliğinden oluşur: ana sayfadaki konular ve son 20 kart, kişi sayfasında son 5 yorum (eskiler ay ay katlı), konu sayfasında her kişinin son yorumu, `akis/<bölüm>/` sayfaları ve `arsiv/` altındaki yıl, ay ve gün sayfaları.

```
@ Emekli zammında son hesap ne? | ekonomi
Ne olduğunu bilmeyene anlatan bir iki cümle.
enver-aysever: Görüşü, bir iki cümle. <Etiket|31.12|VIDEO_ID@174>
deniz-zeyrek: Öteki görüş, yine anıyla. <Etiket|31.12|VIDEO_ID@810>

# murat-yetkin | savunma | Kartın başlığı | savunma-sanayisi
Kendi sözümüzle bir iki cümle. <Etiket|30.12|VIDEO_ID@321> Videonun ikinci önemli yerini anlatan cümle. <Etiket|30.12|VIDEO_ID@540>
```

- `@` günün konusu: en az iki farklı kişi, üçüncü alan bağlı olduğu konu (`@ Soru | bölüm | konu`). Ana sayfa son dört günün en yeni dört konusunu, son 7 günde en çok kişinin konuştuğundan en aza doğru gösterir. `#` kart: bir kişiye günde tek kart, birkaç videosu varsa birleştirilir. Son alan isteğe bağlı, konu sayfasının adresidir.
- Bölümler: `siyaset`, `ekonomi`, `dis-politika`, `savunma`, `saglik`, `bilim`, `yasam`.
- Yeni bir şey söylemeyen videoya kart yazılmaz. Konuk sözü konuğundur, etiket “konuk Ad Soyad, …” diye başlar.
- Günün konularında görüşler tarihe göre kendiliğinden en yeniden en eskiye sıralanır. Konudaki bağlantısız görüşte videonun günü `<bağlantısız|gün.ay>` diye yazılır.
- Her kartta videonun en önemli iki yerinin bağlantısı olur. İkisi de metnin içinde, anlattığı cümlenin sonunda durur ve her sayfada aynı görünür (dakikası yazan altı çizili bağlantı). Aralarında en az 25 saniye olmalı. İkinci önemli yeri metin anlatmıyorsa onu anlatan kısa bir cümle eklenir. Videoda gerçekten tek önemli an varsa kartın altına `+ tek` yazılır. Eksikse `uret.py` durur.
- Ana sayfadaki bütün kutularda bağlantı metnin içinde, sözün sonunda durur ve en çok ikidir. YouTube Yayıncıları kutusu kartın ilk cümlesini ve onun anını, son yorumlar akışı en önemli iki anı gösterir. En önemli an metindeki ilk an değilse kartın altına `= Etiket` satırı eklenir. "2026 özeti" yazan karelerin anı `kaynak/ozet-an.txt` dosyasındadır. YouTube Yayıncıları kutusunda adın yanında videonun konusu etiket olarak durur: kartın başlık satırındaki konu (özet karelerinde `ozet-an.txt` satırının sonundaki konu), Konular kutusundaki adıyla. Kart yazarken videoya gerçekten uyan konu varsa mutlaka yazılır, uymuyorsa boş bırakılır, yeni konu uydurulmaz. Dar ekranda metni `site.js` kısaltır, bağlantı hep görünür. Günün konularında da her görüşte bir ya da iki an olur, her biri anlattığı cümlenin sonunda durur (aralarında en az 25 saniye). Görüşün tarihi adın altına kendiliğinden yazılır.
- Sitenin kendi kanalı (`kisiler.json` içinde `"kendi": true`) bulunduğu her listede, gerçek tarihiyle ve "sitenin kendi kanalı" notuyla kendiliğinden ilk sıradadır. Konuların sırasını etkilemez. Kalanlar en yeniden en eskiye, isim listeleri alfabeye göre dizilir. `harman.txt` metni de onunla başlar, altındaki kişi etiketleri kendiliğinden gelir.
- Bağlantısız video olmaz. Bu kural 2026 özetleri (`icerik`) ve konu sayfaları (`konu`) için de geçerlidir: günü anılan her videonun cümlesinin sonunda bağlantısı olur. Başlığın ya da kapağın sert olması engel değildir. Yalnızca hakaret, küfür ya da suç unsuru taşıyan videoya bağlantı verilmez. O kartta `<bağlantısız>` yazılır, altına nedeni eklenir: `! hakaret: …`, `! küfür: …` ya da `! suç: …`. Neden yoksa `uret.py` durur. Saniyeler videoda tek tek doğrulanır, yanında hakaret geçmeyen an seçilir.
- Günlük siyaset tarafsız dille yazılır. Hakaret, kişilere yönelik suçlama ve süren davalar yazılmaz. Altın, döviz ve borsa için fiyat tahmini yazılmaz. Sağlık, para ve yatırım kartlarında “tavsiye değildir” notu durur.
- Yıl dosya adından bulunur. `gunluk.py` biçimi denetler, sorun varsa sayfa üretilmez.
- `kisiler.json` içinde `"kendi": true` olan kanalın sayfasında, sitenin kendi kanalı olduğu yazar.

Ana sayfanın üstündeki iki kutu da bu dosyalardan beslenir. **YouTube Yayıncıları** kutusu herkesin en son kartını, **#trend konular** kutusu konuya bağlı son yorumun tarihini ve sahibini gösterir. YouTube yayıncıları ve "Son videolardan" akışı en yeni günden en eskiye sıralanır, aynı günün içinde kutudaki 12 konudan birine giren videolar öne gelir (`ANA_SIRA`). Konular son 7 günde en çok kişinin konuştuğundan en aza doğru sıralıdır (eşitse en yeni önce). Yorumcular büyük ana kutudur, Konular yanında küçük yardımcı kutudur. İkisi de kendiliğinden geçmez: oklar kutuların sağında ve solundadır, kutuların altındaki numaralar ilk yirmi kişiye ve 12 konuya doğrudan götürür (`NUMARA`). Yerlerini `uret.py` içindeki `ANA_KUTU` belirler. Konular kutusundaki kısa metin `kaynak/harman.txt` dosyasındadır: konuya yeni kart gelince son konuşan iki üç kişinin görüşüyle yeniden yazılır, eski kalırsa üretim durur. Bunların içinde kartlar dosyadaki sırayla gelir, bu yüzden yeni gün dosyasında en son yayımlanan video en üste yazılır. Hiç kartı olmayanlar 2026 özetiyle sonda kalır. Telefonda kart metninin ilk üç satırı görünür, ilk cümle kişinin kendi görüşünü anlatmalıdır.

## Telif ve üslup

Bu kurallar her sayfa için geçerli. `kaynak/denetim.py` sınırları denetler, aşılırsa `uret.py` sayfa üretmez.

- Ziyaretçinin gördüğü hiçbir yerde "yorumcu" denmez, "YouTube yayıncısı / YouTube yayıncıları" denir. "Son yorumlar" yerine de "Son videolardan" yazılır, çünkü paylaşımların altındaki yorumlar sanılıyor. Kaynak metinleri `denetim.py` denetler. Adresler ve `#yorumcular` bağlantısı eski bağlantılar kırılmasın diye aynı kalır.
- Okura her yerde "siz" diye seslenilir: metinler, düğmeler, form iletileri. Yorumcuların doğrudan alıntılarına dokunulmaz.
- Metin kendi cümlelerimizle yazılır. Alıntı kısa, az, kaynağı ve saniyesi belli olur: sayfada en çok 13 alıntı, alıntı en çok 13 kelime, sayfanın en çok yüzde 11’i, art arda iki alıntı yok.
- Kıssa, skeç, espri ve şiir baştan sona yeniden anlatılmaz. Konusu ve vardığı yer bir iki cümleyle verilir.
- Kişi fotoğrafı, başka kanalın logosu, video dosyası ya da altyazı dökümü eklenmez. Videolar yalnızca YouTube oynatıcısıyla açılır.
- Kimse için hakaret, aşağılama ya da küçük düşürme içeren ifade kullanılmaz. Söz yorumcunun kendisine ait olsa da alıntılanmaz, eleştirinin konusu sakin bir dille aktarılır.
- Süren davalarda kesin hüküm kurulmaz.

## Arama motorları

Başlık, açıklama, schema.org verisi, paylaşım kartı etiketleri ve `sitemap.xml` `uret.py` ile kendiliğinden oluşur. `kaynak/tarih.json` yayın ve değişiklik günlerini tutar, elle değiştirilmez. `ozet` 155 karakteri geçmesin.

## Arama

Üstteki "Arama" düğmesi hem isimleri hem sayfa metinlerini tarar. İsim listesi ve `varlik/arama/` dizini `uret.py` ile kendiliğinden oluşur. Dizin parçalıdır: kişi, konu ve haftalık sayfalar `genel-N.json`, günlük yorumlar `gunluk-YYYY-AA.json`. Site genel parçaları ve son iki ayı yükler, eski aylar düğmeyle gelir. `sayfa()` ile basılan ve `<article>` ya da `main.konu-govde` içeren her sayfa (kişi, konu, haftalık özet) dizine girer, ayrıca bir şey yapmak gerekmez. Paragrafların `id` değerleri de orada verilir.

## Renkler

`h` ana renk, `o` üstündeki yazı, `a` vurgu ve abone düğmesi, `b` vurgu üstündeki yazı, `p` sayfa, `i` metin, `l` bağlantı.

## Ayarlar

`kisiler.json` içindeki `site`: `kok` adres, `kanal` bizim kanalımız (düğmesi ana sayfada ve sayfa altında). Yorumcu sayfalarındaki düğmeler kişinin `yt` adresine, yoksa `kanal` alanındaki kanala gider ve gidilen kanalın adını yazar, `analitik` Google Analytics kimliği. Ölçüm kodu her ziyarette yüklenir (`varlik/site.js`), şeritteki "Anladım" yalnızca bilgilendirmeyi kapatır. Eski düzende "Reddediyorum" demiş olanlarda (`hsb-onay` = `red`) yüklenmez, bu kural kaldırılmamalı. `analitik` boşsa ölçüm yapılmaz. `dogrulama` Search Console sahiplik etiketi, silinmemeli. Yasal uyarı sayfasının metni `uret.py` içindeki `yasal_uyari()` işlevinde. `form` görüş kutusunun Google Forms adresi (`formResponse`) ile `sayfa`, `gorus`, `siradaki`, `ad` alanlarının `entry.…` kimlikleri; yoksa kutu hiç görünmez. Aranan kişi ya da konu bulunamayınca açılan talep penceresi (`talep()`) de aynı forma yazar, `sayfa` alanında "Yeni kişi talebi" ya da "Yeni konu talebi" görünür. Robotlara karşı onay kutusu, tuzak alan ve 3 saniyelik en az süre var. `bulten` haftalık bülten kayıt formunun adresi ve alanları; yoksa pencere hiç çıkmaz. Bülten henüz çıkmıyor, başlayınca `bulten()` ve `yasal_uyari()` metinleri güncellenmeli. `CNAME` dosyası alan adını bağlar, silinmemeli.

Yazı tipleri Anybody ve Schibsted Grotesk, lisansları `varlik/yazi/` içinde.
