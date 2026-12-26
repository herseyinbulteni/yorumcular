# herseyinbulteni.com

Yorumcuların ve kanalların 2026 değerlendirmesi. Sitede yorumcu ya da sayfa sayısı yazılmaz, liste sürekli büyüyor. Statik site, GitHub Pages `main` dalının kökünden yayınlar. HTML dosyaları elle değiştirilmez, `kaynak/` klasöründen üretilir.

## Sayfa ekleme ya da düzeltme

1. Metin: `kaynak/icerik/<slug>.txt`
2. Yeni kişiyse `kaynak/kisiler.json` içine ad, satırlar, kanal ve renkler
3. `python3 kaynak/uret.py`
4. Yeni kişiyse önce `node kaynak/harf-olc.js`, sonra `uret.py`, en son `node kaynak/kart.js` (ikisi de Playwright ister)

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

## Telif ve üslup

Bu kurallar her sayfa için geçerli. `kaynak/denetim.py` sınırları denetler, aşılırsa `uret.py` sayfa üretmez.

- Okura her yerde "siz" diye seslenilir: metinler, düğmeler, form iletileri. Yorumcuların doğrudan alıntılarına dokunulmaz.
- Metin kendi cümlelerimizle yazılır. Alıntı kısa, az, kaynağı ve saniyesi belli olur: sayfada en çok 13 alıntı, alıntı en çok 13 kelime, sayfanın en çok yüzde 11’i, art arda iki alıntı yok.
- Kıssa, skeç, espri ve şiir baştan sona yeniden anlatılmaz. Konusu ve vardığı yer bir iki cümleyle verilir.
- Kişi fotoğrafı, başka kanalın logosu, video dosyası ya da altyazı dökümü eklenmez. Videolar yalnızca YouTube oynatıcısıyla açılır.
- Kimse için hakaret, aşağılama ya da küçük düşürme içeren ifade kullanılmaz. Söz yorumcunun kendisine ait olsa da alıntılanmaz, eleştirinin konusu sakin bir dille aktarılır.
- Süren davalarda kesin hüküm kurulmaz.

## Arama motorları

Başlık, açıklama, schema.org verisi, paylaşım kartı etiketleri ve `sitemap.xml` `uret.py` ile kendiliğinden oluşur. `kaynak/tarih.json` yayın ve değişiklik günlerini tutar, elle değiştirilmez. `ozet` 155 karakteri geçmesin.

## İsim arama

Üstteki "İsim ara" düğmesinin listesi `uret.py` ile kendiliğinden oluşur, yeni eklenen kişi aramada da çıkar.

## Renkler

`h` ana renk, `o` üstündeki yazı, `a` vurgu ve abone düğmesi, `b` vurgu üstündeki yazı, `p` sayfa, `i` metin, `l` bağlantı.

## Ayarlar

`kisiler.json` içindeki `site`: `kok` adres, `kanal` bizim kanalımız (düğmesi ana sayfada ve sayfa altında). Yorumcu sayfalarındaki düğmeler kişinin `yt` adresine, yoksa `kanal` alanındaki kanala gider ve gidilen kanalın adını yazar, `analitik` Google Analytics kimliği. Ölçüm kodu her ziyarette yüklenir (`varlik/site.js`), şeritteki "Anladım" yalnızca bilgilendirmeyi kapatır. Eski düzende "Reddediyorum" demiş olanlarda (`hsb-onay` = `red`) yüklenmez, bu kural kaldırılmamalı. `analitik` boşsa ölçüm yapılmaz. `dogrulama` Search Console sahiplik etiketi, silinmemeli. Yasal uyarı sayfasının metni `uret.py` içindeki `yasal_uyari()` işlevinde. `form` görüş kutusunun Google Forms adresi (`formResponse`) ile `sayfa`, `gorus`, `siradaki`, `ad` alanlarının `entry.…` kimlikleri; yoksa kutu hiç görünmez. Robotlara karşı onay kutusu, tuzak alan ve 3 saniyelik en az süre var. `bulten.betik` bülten betiğinin adresi, yoksa pencere hiç çıkmaz. `CNAME` dosyası alan adını bağlar, silinmemeli.

## Haftalık bülten

`kaynak/bulten/Kod.gs` ve `appsscript.json`, kanalın Google hesabında, kayıt tablosuna bağlı Apps Script projesinde çalışır. Depodaki kopya değişince oradaki de elle güncellenir ve "Dağıtımları yönet" ile aynı dağıtıma yeni sürüm verilir (yeni dağıtım açılırsa adres değişir). Önce `node kaynak/bulten/dene.js` ile denenir. Abone adresleri yalnızca tabloda durur, depoya ya da siteye yazılmaz.

- Kayıt: pencere betiğe yazar, betik onay e-postası gönderir, abone `/bulten/` sayfasında onaylar. Onaylanmayan ve çıkan kayıtlar 30 gün sonra silinir.
- Gönderim: tablonun "Sayılar" sayfasına numara, konu ve gövde (HTML) yazılır. Satır seçilip "Bülten" menüsünden önce deneme, sonra abonelere gönderim yapılır. Denemeden sonra içerik değişirse gönderim açılmaz. Çıkış bağlantısı her e-postaya kendiliğinden eklenir. Abonelere gönderim yalnızca Sinan’ın onayıyla yapılır.
- Taslak: `python3 kaynak/bulten/taslak.py <no> <klasör>` klasördeki `konu.txt` ve `govde.html` ile sayıyı tabloya yazar ve yalnızca deneme adresine gönderir.
- Günde en çok 90 e-posta gider, kalanı saatlik tetikleyici (`saatlik`) sonraki günlerde gönderir.
- Betik ayarları (Proje ayarları, komut dosyası özellikleri): `DENEME_ADRESI`, `BETIK_ADRESI`, `TASLAK_ANAHTARI`, `GONDERIM`. `GONDERIM` "açık" olmadıkça deneme adresinden başka kimseye e-posta gitmez, onay e-postası da gitmez. Yalnızca Sinan’ın onayıyla açılır.

Yazı tipleri Anybody ve Schibsted Grotesk, lisansları `varlik/yazi/` içinde.
