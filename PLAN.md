# MuayenemCepte: proje planı

Türkiye'deki araç sahiplerine muayene ücretini, süresini, belgelerini ve randevu
hazırlığını anlatan bilgi sitesi ile Türkçe soru cevap asistanı.

TÜVTÜRK'ün veya bir kamu kurumunun sitesi değildir, logo ve marka kullanmaz.
Randevular istasyona iletilmez. Emir'in isteğiyle (31.12.2026) sayfalardaki demo
uyarıları kaldırıldı; site başkalarına açılırsa `DEMO_UYARI=1` ile geri gelir.

## Ziyaretçinin işi

1. "Benim aracım için ne kadar öderim, ne kadar sürer, ne götürürüm?"
2. "Muayenem ne zaman, geciktiysem ne olur?"
3. "Hangi istasyona, hangi saatte giderim?"
4. "Kaldım, şimdi ne yapacağım?"

## Sayfalar

| Sayfa | İçerik |
| --- | --- |
| Ana sayfa | Araç seçince ücret, süre, belge ve aralığı gösteren hesaplayıcı |
| Ücretler | Yıla göre tarife, egzoz ölçümü, gecikme hesabı, ödeme kuralları |
| Belgeler | Kısa sorulara göre yalnız gereken belgeler |
| Muayene günü | Görselli altı adım, üç sonuç, kalınca yapılacaklar |
| İstasyonlar | Konuma en yakın 3 istasyon, il ve ad araması, motosiklet ve gezici istasyon bilgisi |
| Evde ön kontrol | 16 maddelik liste, işaretler cihazda durur |
| Randevu | Dört adım: araç, istasyon, gün ve saat, plaka; onay için üyelik gerekir |
| Kayıt, giriş, hesabım | Randevu görme, değiştirme, iptal; araçların bitiş tarihleri; muayene geçmişi ve kalma nedeni; şifre değiştirme, hesap silme |
| Sorular | Beş konu, alt başlıklar, kısa cevap ve ayrıntı, arama |
| Yetkili paneli | Randevu listesi, geliş, sonuç, kusur, denetleyen, ücret, rapor, çalışanlar |
| Asistan | Her sayfada açılan sohbet |

## Asistan nasıl cevap verir?

1. Metin düzeltilir, `app/model.py` içindeki kendi eğittiğimiz model niyeti bulur.
2. `app/varliklar.py` araç türü, il, tarih, gecikme ayı gibi bilgileri kurallarla çıkarır.
3. `app/asistan.py` cevabı `app/bilgi.py` içindeki kaynaklı bilgilerden kurar.
   Belirli sorulara `app/kartlar.py` ilk cümlede net cevap verir; kusur derecesini Bakanlık tablosundan (`data/kusurlar.json`) okur.
4. Eksik bilgi varsa sorar. Konuşmadaki araç türü ve il hatırlanır.
5. Güven eşiğin altındaysa tahmin etmez; konu önerir ve resmî çağrı merkezini gösterir.

Cevap metnini model yazmaz. Bu yüzden ücret veya süre uyduramaz.

## Veri

- Alan soruları: bu proje için yazıldı (`egitim/ornekler.py`, `egitim/kart_ornekler.py`).
- Konu dışı cümleler: Amazon MASSIVE, tr-TR (CC BY 4.0) ve WebFAQ'daki muayeneyle ilgisiz araç soruları (CC BY 4.0).
- Sınav seti eğitimden ayrı yazıldı; resmî soru-cevap sayfasındaki soruları da içerir.
- Temel model: BERTurk ailesi (dbmdz, MIT).

## Bilgi kuralları

- Ücretler `data/ucretler.json` içinde yıl bazında durur. Resmî listeyle doğrulanmamış
  yıl `kesin: false` olur ve sitede "hesaplanan" diye gösterilir.
- Resmî olmayan süre aralıkları "yaklaşık" diye yazılır.
- Her bilgi bloğunun kaynağı ve kontrol tarihi vardır.

## Randevu kuralları

- Aynı saate kapasiteden fazla kayıt alınmaz (veritabanı kilidi ve benzersizlik kısıtı).
- Bir plakanın aynı anda tek etkin randevusu olur.
- Pazar, resmî tatil ve geçmiş saat seçilemez.
- Randevu yalnız üyelere verilir; bir üyenin en çok 5 etkin randevusu olur.
- Plaka Türkiye biçimine uymalı: il kodu 01-81, Q, W, X ve Türkçe harf yok (`app/plaka.py`).
- Telefon ve kimlik numarası istenmez.

## Bitti sayılması için

- Otomatik testler geçer.
- Model doğruluğu ayrı sınav setinde ölçülür ve README'ye yazılır.
- 320, 375, 768 ve 1440 piksel genişlikte yatay taşma olmaz.
- Hamburger menü klavye ve dokunmayla açılır, kapanır.
- Konsolda hata olmaz.

Durum (31.12.2026, üçüncü sürüm): Otomatik testler geçti. Bütün sayfalar 320, 375, 768, 1024, 1366 ve 1920 pikselde
taşma ve konsol hatası için ölçüldü; üyelik, randevu, konum, araçlarım ve yetkili paneli akışı 375 ve 1366 pikselde tarayıcıda denendi. Gerçek telefonda denenmedi.
