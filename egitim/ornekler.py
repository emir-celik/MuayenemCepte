"""Niyet modelinin alan içi eğitim cümleleri.

Her satır bir cümle. {arac}, {il}, {gun} ve {sure} yer tutucuları veri.py
içinde rastgele doldurulur. Sınav cümleleri sinav.py dosyasındadır ve buraya
kopyalanmaz.
"""

HAM = {
"selam": """
merhaba
selam
selamlar
iyi günler
günaydın
iyi akşamlar
merhabalar kolay gelsin
selamün aleyküm
hey
merhaba nasılsınız
iyi günler bir şey soracaktım
merhaba bir sorum olacaktı
selam yardımcı olur musunuz
kimse var mı
merhaba orada mısınız
sen kimsin
bana nasıl yardımcı olabilirsin
neler sorabilirim
ne işe yarıyorsun
hangi konularda bilgi veriyorsun
""",
"tesekkur": """
teşekkür ederim
teşekkürler
sağ ol
çok sağ olun
eyvallah
tamam teşekkürler
çok yardımcı oldunuz
süper anladım
tamamdır sağ olun
görüşürüz
hoşça kalın
iyi günler görüşmek üzere
anladım teşekkür ederim
harika teşekkürler
başka sorum yok
tamam bu kadardı
kolay gelsin hoşça kalın
Allah razı olsun
""",
"ucret": """
muayene ücreti ne kadar
{arac} muayenesi kaç para
{arac} için ne kadar öderim
araç muayene fiyatları nedir
{arac} muayene ücreti kaç TL
muayene kaç lira tutar
2026 muayene ücretleri
2027 muayene ücreti ne kadar olacak
yeni yılda muayene zamlanacak mı
{arac} muayenesine ne kadar para lazım
toplam ne kadar öderim
muayene ücretine KDV dahil mi
fiyat listesi var mı
{arac} fiyatı nedir
yanıma ne kadar para almalıyım
muayene pahalı mı
{arac} muayenesi için ne kadar ayırmam lazım
egzozla birlikte toplam ne tutuyor
güncel tarife nedir
muayene harcı ne kadar
{arac} kaça muayene oluyor
ücreti öğrenebilir miyim
fiyat alabilir miyim
ne kadar tutar
{il} için muayene ücreti ne kadar
muayene ücreti şehirden şehire değişiyor mu
muayene ücretlerini kim belirliyor
ocakta zam gelecek mi
ticari araç muayene fiyatı
hususi araç muayene ücreti kaç lira
""",
"gecikme": """
muayenem gecikti ne kadar ceza öderim
muayene tarihini {sure} geçirdim
gecikme cezası ne kadar
{sure} geciktim ne olur
muayenem {sure} önce bitti ne öderim
gecikme bedeli nasıl hesaplanıyor
muayenesi geçen {arac} için ek ücret var mı
her ay için yüzde kaç gecikme zammı var
muayeneyi zamanında yaptırmadım fark öder miyim
{sure} gecikmeli muayene ücreti
muayenem geçmiş kaç para fark çıkar
süresi dolmuş muayenenin cezası
gecikme faizi yüzde kaç
bir gün gecikse bile ceza var mı
muayene tarihi geçti ne yapmalıyım
geç kaldım muayeneye ek ücret çıkar mı
araç yurt dışındaydı gecikme ücreti alınır mı
{arac} muayenesi {sure} gecikti
muayeneyi unuttum {sure} geçmiş
gecikme zammı affı var mı
{sure} geç götürürsem ne kadar öderim
vizesi geçmiş aracın gecikme parası
""",
"belgeler": """
hangi belgeler lazım
muayene için gerekli evraklar neler
{arac} muayenesi için hangi evraklar gerekiyor
yanımda ne getirmeliyim
muayeneye giderken ne götüreyim
ruhsat yeterli mi
kimlik gerekli mi
gerekli belgeler nelerdir
evrak listesi
{arac} için ne belge istiyorlar
ruhsatın aslı mı lazım fotokopi olur mu
ehliyet istiyorlar mı
sigorta poliçesini yanımda götürmem lazım mı
hangi evrakları hazırlamalıyım
muayeneye neyle gideyim
belge olarak ne istiyorsunuz
ruhsat olmadan muayene olur mu
yeni aldığım araç için hangi belge gerekli
noterden yeni devraldım belge olarak ne götüreyim
çekme belgeli araç için hangi evraklar gerekli
dijital ruhsat geçerli mi
şirket aracı için hangi belgeler gerekiyor
""",
"sure": """
muayene ne kadar sürer
{arac} muayenesi kaç dakika sürüyor
{arac} kaç saatte biter
işlem ne kadar zaman alıyor
muayenede ne kadar beklerim
{arac} muayenesi uzun sürer mi
kaç dakikada çıkarım
ortalama muayene süresi nedir
istasyonda ne kadar vakit geçiririm
{arac} için ne kadar zaman ayırmalıyım
muayene bir saatte biter mi
öğle arasında yetişir mi
muayene kaç dakika
{arac} muayenesi kaç saat sürer
işten ne kadar izin almalıyım
hemen biter mi yoksa bekletir mi
ne kadar sürede tamamlanıyor
bekleme süresi ne kadar
sıra çok olur mu ne kadar beklenir
""",
"periyot": """
{arac} kaç yılda bir muayene olur
muayene kaç yılda bir yapılır
sıfır araç ilk muayenesi ne zaman
yeni araç kaç yıl muayeneden muaf
{arac} muayene aralığı nedir
{arac} her yıl muayeneye girer mi
ticari araçlar ne sıklıkla muayene olur
hususi otomobil muayene periyodu
ilk muayene kaç yaşında
{arac} ne zaman muayeneye girmeli
muayene geçerlilik süresi kaç yıl
iki yılda bir mi muayene oluyor
{arac} ilk muayenesi kaç yıl sonra
taksi kaç senede bir muayene olur
2024 model araç ne zaman muayeneye girer
muayene ne sıklıkla yapılmalı
{arac} için muayene süresi kaç sene
arazi aracı kaç yılda bir muayene oluyor
sıfır aldım ne zaman muayene olacak
muayene kaç yıl geçerli
""",
"tarih_sorgu": """
muayenem ne zaman bitiyor
muayene tarihimi nasıl öğrenirim
aracımın muayenesi ne zaman doluyor
plakadan muayene tarihi sorgulama
muayenem var mı yok mu nereden bakarım
muayene bitiş tarihini nereden görürüm
e-devletten muayene sorgulama
aracın muayenesi geçerli mi nasıl anlarım
muayene geçerlilik tarihim nerede yazıyor
ruhsatın neresinde muayene tarihi yazıyor
alacağım arabanın muayenesi var mı nasıl bakarım
son muayene tarihimi unuttum
muayene sorgulama nasıl yapılır
muayene günümü öğrenmek istiyorum
plakamla muayene tarihime bakar mısın
muayene raporumu nereden alırım
eski muayene raporuma nasıl ulaşırım
aracın kilometre bilgisini nereden öğrenirim
""",
"randevu_al": """
randevu almak istiyorum
{arac} için randevu
{gun} randevu alabilir miyim
{il} için muayene randevusu
{gun} müsait saat var mı
muayene randevusu nasıl alınır
{arac} muayenesi için {gun} yer var mı
en yakın randevu ne zaman
{il} istasyonunda {gun} boş yer var mı
randevu oluştur
bana randevu ayarla
{gun} sabah gelebilir miyim
{gun} öğleden sonra boşluk var mı
{arac} muayenesine {gun} gelmek istiyorum
randevu ücretli mi
randevusuz gidebilir miyim
randevu şart mı
telefonla randevu alınıyor mu
sıra almak istiyorum
aracımı muayeneye getirmek istiyorum
muayene yaptırmak istiyorum
{il} muayene randevusu {gun}
boş saatleri göster
{gun} saat 10 uygun mu
internetten randevu nasıl alırım
""",
"randevu_yonet": """
randevumu iptal etmek istiyorum
randevumu değiştirebilir miyim
randevu saatimi ertelemek istiyorum
randevumu {gun} alabilir miyiz değiştirelim
randevuma gelemeyeceğim
randevum ne zamandı
randevu kodumu kaybettim
randevumu görmek istiyorum
randevuyu başka istasyona alabilir miyim
randevu iptali nasıl yapılır
aldığım randevuyu sil
randevu tarihimi unuttum
{gun} olan randevumu iptal et
randevumu öne çekebilir miyim
yanlış saate randevu aldım
randevu bilgilerime nereden bakarım
randevumu başka güne almak istiyorum
gelemiyorum randevuyu iptal edin
randevu sorgulama
mevcut randevumu düzenlemek istiyorum
""",
"egzoz": """
egzoz muayenesi gerekli mi
egzoz emisyon ölçümü ne kadar
egzoz pulu lazım mı
{arac} için egzoz ölçümü şart mı
egzoz testi nerede yapılır
emisyon ölçümü yaptırmam gerekiyor mu
egzoz muayenesi kaç para
egzoz ölçümü istasyonda yapılıyor mu
egzoz muayenesi için randevu gerekir mi
egzozu önceden mi yaptırmalıyım
egzoz ölçümü kaç yılda bir
egzoz emisyonum geçmiş muayeneden kalır mıyım
egzoz gazı ölçümünden kaldım ne yapmalıyım
{arac} egzoz emisyonuna tabi mi
egzoz ölçümü muayene ücretine dahil mi
emisyon raporu nereden alınır
egzoz ölçüm sonucum kötü çıktı
egzoz muayenesiz araç muayeneden geçer mi
eksoz muayenesi
""",
"tekrar": """
muayeneden kaldım ne yapacağım
frenden kaldım
ağır kusurdan kaldım tekrar ücret öder miyim
muayene tekrarı ücretli mi
tekrar muayene için kaç günüm var
kaldıktan sonra ne kadar sürede gitmeliyim
aynı istasyona mı gitmem lazım tekrar için
eksikleri tamamladım tekrar nasıl gelirim
araç muayeneden geçemedi
{arac} muayeneden kaldı tekrar ne zaman
bir ay içinde gitmezsem ne olur
ikinci muayene paralı mı
kusurları giderdim yeniden muayene
muayene tekrarı başka şehirde olur mu
farlardan kaldım tekrar para verecek miyim
tekrar muayene süresini geçirdim
yeniden muayeneye girmek için randevu lazım mı
geçemezsem param yanar mı
muayeneden geçemezsem ne olur
""",
"kusur": """
hafif kusur nedir
ağır kusur ne demek
emniyetsiz ne anlama geliyor
hafif kusurlu araç geçer mi
ağır kusurla trafiğe çıkabilir miyim
hangi kusurlardan kalınır
kusur türleri nelerdir
araç neden muayeneden kalır
hangi durumda muayeneden geçemem
raporda hafif kusur yazıyor sorun olur mu
emniyetsiz yazdılar arabayı kullanabilir miyim
çatlak cam ağır kusur mu
kusur tablosu nedir
en çok nelerden kalınıyor
yağ kaçağı ağır kusur sayılır mı
hafif kusuru tamir ettirmek zorunda mıyım
ağır kusur ile hafif kusur farkı
plaka eksikse kusur sayılır mı
""",
"kontrol": """
muayenede nelere bakılıyor
muayenede neler kontrol edilir
{arac} muayenesinde nereye bakıyorlar
muayenede fren testi yapılıyor mu
arabanın neresini kontrol ediyorlar
muayene aşamaları nelerdir
muayene nasıl yapılıyor
altına bakıyorlar mı
farlar kontrol ediliyor mu
muayenede süspansiyona bakılır mı
muayenede içeride ne yapıyorlar
kontrol listesi nedir
{arac} muayenesinde ne kontrol edilir
direksiyon boşluğuna bakıyorlar mı
motor numarasına bakılıyor mu
emniyet kemeri kontrol ediliyor mu
muayene süreci nasıl işliyor
""",
"hazirlik": """
muayeneye gitmeden önce ne yapmalıyım
randevudan önce neleri kontrol etmeliyim
muayeneye nasıl hazırlanırım
randevu saatinden ne kadar önce gelmeliyim
kaç dakika önce orada olmalıyım
muayene öncesi hazırlık
muayeneye gitmeden bakım yaptırmalı mıyım
geç kalırsam randevum yanar mı
randevuya geç kalırsam ne olur
arabayı yıkatmam lazım mı
bagajı boşaltmam gerekir mi
{arac} muayeneye nasıl hazırlanmalı
muayeneden kalmamak için ne yapmalıyım
önceden neleri kontrol ettireyim
erken gelirsem alırlar mı
randevu günü ne yapmam gerekiyor
muayeneden geçmek için neler gerekli
gitmeden önce neye dikkat edeyim
""",
"odeme": """
kredi kartı geçiyor mu
taksit yapılıyor mu
nakit ödeyebilir miyim
ödemeyi nasıl yapıyorum
kartla ödeme var mı
internetten ödeme yapabilir miyim
ödeme nerede yapılıyor
yarısını nakit yarısını kartla ödesem olur mu
kartla ödeyince ek ücret alınıyor mu
havale kabul ediyor musunuz
banka kartı geçerli mi
önceden ödeme yapmam gerekiyor mu
başkasının kartıyla ödeyebilir miyim
american express geçiyor mu
yabancı banka kartı kabul ediliyor mu
muayene ücreti iadesi nasıl alınır
taksitli ödeme seçeneği
para iadesi yapılıyor mu
peşin mi ödeniyor
""",
"borc": """
MTV borcum var muayene olur mu
trafik cezam var muayeneye engel mi
HGS borcu muayeneye engel olur mu
vergi borcum varken muayeneye girebilir miyim
borçlu araç muayene edilir mi
trafik sigortam yok muayene olur mu
sigortam bitti muayeneye girebilir miyim
ödenmemiş cezam var sorun olur mu
vergi borcunu taksitlendirdim muayene yaptırabilir miyim
OGS cezası muayeneyi engeller mi
fenni muayene izin belgesi nedir
ocak ayında MTV ödemeden muayene olur mu
araçta haciz var muayene olur mu
kaçak geçiş cezam var
borcum yüzünden muayene yapmadılar
motorlu taşıtlar vergisini ödemedim muayeneye engel mi
sigortasız araç muayeneye girer mi
kasko şart mı
""",
"baskasi": """
arabayı ben değil eşim götürse olur mu
araç sahibinin gelmesi şart mı
başkasının aracını muayeneye götürebilir miyim
vekaletname gerekiyor mu
babamın arabasını ben götürebilir miyim
araç üzerime kayıtlı değil muayene yaptırabilir miyim
ruhsat sahibi gelmek zorunda mı
arkadaşımın arabasını muayene ettireceğim vekalet lazım mı
şirket aracını çalışan götürebilir mi
yetki yazısı gerekiyor mu
kiralık aracı muayeneye kim götürür
annemin üstüne olan aracı götürsem olur mu
şoför götürebilir mi
kardeşim benim yerime götürebilir mi
tamirci arabamı muayeneye soksa olur mu
sahibi yurt dışında olan araç muayene olur mu
""",
"lpg": """
LPG'li araç muayeneden geçer mi
LPG sızdırmazlık raporu gerekli mi
LPG tank ömrü kaç yıl
gazlı araç için ek belge lazım mı
tüplü araç muayenesi nasıl oluyor
LPG taktırdım ne yapmam lazım
LPG tankımın süresi doldu
LPG montaj belgesi gerekiyor mu
arabaya yeni tüp taktırdım muayene gerekir mi
LPG ruhsata işli değil sorun olur mu
CNG'li araç muayenesi
LPG'li arabada neye bakıyorlar
gaz kaçağı varsa muayene olur mu
LPG tankını söktürdüm ne yapmalıyım
LPG etiketi okunmuyor
otogazlı araç için ne belge isterler
""",
"tadilat": """
cam filmi muayeneden geçer mi
modifiyeli araç muayeneden geçer mi
çelik jant taktım muayeneden kalır mıyım
camlar film kaplı sorun olur mu
araca çeki demiri taktırdım proje gerekir mi
xenon far muayeneden geçer mi
basık araba muayeneden geçer mi
araç rengini değiştirdim ne yapmalıyım
kaplama yaptırdım muayenede sorun olur mu
tadilat projesi nedir
tadilat sonrası muayene nasıl yapılır
karavana çevirdim muayene nasıl olacak
yay kestirdim muayene geçer mi
siyah cam muayeneden kalır mı
spor egzoz taktım geçer mi
koltuk söktüm ruhsata işletmek gerekir mi
araçta değişiklik yaptım nasıl onaylatırım
""",
"istasyon": """
{il} muayene istasyonu nerede
en yakın istasyon nerede
{il} istasyon adresi
muayene istasyonları nerede
{il} içinde nerede muayene yapılıyor
istasyonun telefonu kaç
{il} araç muayene istasyonları
bana yakın muayene yeri var mı
hangi istasyona gidebilirim
başka şehirde muayene yaptırabilir miyim
{il} merkezde istasyon var mı
istasyon adresini verir misin
gezici istasyon nerede
gezici muayene programı
{il} kaç istasyon var
motosiklet muayenesi hangi istasyonda yapılıyor
ikametim başka ilde burada muayene olur mu
muayene yeri konum
""",
"calisma_saati": """
istasyonlar kaça kadar açık
cumartesi açık mı
pazar günü muayene yapılıyor mu
çalışma saatleri nedir
saat kaçta açılıyor
{il} istasyonu kaçta kapanıyor
bayramda açık mısınız
hafta sonu çalışıyor musunuz
resmi tatilde muayene var mı
bugün açık mı
öğle arası kapalı mı
yılbaşında açık mı
akşam kaça kadar muayene yapılıyor
sabah en erken kaçta gelebilirim
mesai saatleri
""",
"elektrikli": """
elektrikli araç muayenesi nasıl oluyor
elektrikli arabam var muayeneye giriyor mu
hibrit araç egzoz ölçümü yaptırır mı
elektrikli araçta neye bakılıyor
togg muayenesi nasıl yapılır
tesla muayeneye girer mi
hibrit araba muayenesi farklı mı
elektrikli araç muayene ücreti farklı mı
elektrikli araçlar egzozdan muaf mı
bataryaya bakıyorlar mı
elektrikli araç muayenesi benzinliden farklı mı
şarjlı araç muayenesi
elektrikli arabada egzoz yok ölçüm gerekir mi
""",
"ekipman": """
yangın tüpü zorunlu mu
ilk yardım çantası gerekli mi
üçgen reflektör lazım mı
stepne olmazsa kalır mıyım
arabada bulunması gereken malzemeler
motosiklet muayenesinde kask gerekli mi
zorunlu ekipmanlar neler
ilk yardım çantasında ne olmalı
yangın söndürme tüpünün tarihi geçmiş
kış lastiği zorunlu mu muayenede
lastik diş derinliği kaç olmalı
lastiklerim eski muayeneden geçer mi
farklı marka lastik sorun olur mu
kaskı götürmem lazım mı
kriko bijon anahtarı bakıyorlar mı
çekme halatı zorunlu mu
boyun korsesi gerekiyor mu
bagajda ne bulunmalı
""",
"muayenesiz_ceza": """
muayenesiz araç kullanmanın cezası ne kadar
muayenesiz yakalanırsam ne olur
muayenesi olmayan araç trafikten men edilir mi
polis muayenesiz arabaya ne ceza keser
muayenesiz trafiğe çıkabilir miyim
muayenesi bitmiş araçla yola çıksam ceza yer miyim
muayenesiz araç bağlanır mı
muayenesiz araca ceza puanı var mı
muayenesiz araçla kaza yaparsam sigorta öder mi
çevirmede muayene yoksa ne olur
muayenesiz gezmenin cezası
muayenesi olmayan aracı otoparkta tutsam ceza gelir mi
muayenesiz araçla muayeneye gidebilir miyim
""",
"erken": """
muayeneyi erken yaptırabilir miyim
süresi dolmadan muayene olur mu
{sure} önceden muayeneye gitsem olur mu
muayene tarihim gelmeden yaptırsam ne olur
erken muayene yaptırırsam hakkım yanar mı
muayenem {sure} sonra bitiyor şimdi yaptırabilir miyim
en erken ne zaman muayene olabilirim
vaktinden önce muayene
erken gidersem yeni süre ne zamandan başlar
bitmesine daha var şimdiden yaptırsam
muayene bitmeden kaç gün önce gidebilirim
satmadan önce muayenesini yenileyebilir miyim
""",
"ruhsat_kayip": """
ruhsatımı kaybettim muayene olur mu
ruhsat kayıp ne yapmalıyım
ruhsatım çalındı muayeneye girebilir miyim
ruhsatım yırtıldı sorun olur mu
ruhsat yerine geçici belge olur mu
ruhsatı bulamıyorum muayenem yaklaştı
yeni ruhsat nasıl çıkarılır
kayıp ruhsatla muayene
tescil belgem kayboldu
ruhsatta muayene yeri doldu
ruhsatım okunmuyor
""",
"oncelik": """
engelli aracına öncelik var mı
engelli araçları muayene ücreti öder mi
ÖTV'siz engelli aracı muayenesi ücretsiz mi
engelli vatandaşlar için kolaylık var mı
öncelikli araçlar hangileri
ambulansa öncelik veriliyor mu
gazi aracı muayene ücretinden muaf mı
yaşlılara öncelik var mı
engelli raporum var sıra bekler miyim
şehit yakınlarına indirim var mı
hamileyim öncelik verirler mi
""",
"gorevli": """
yetkiliyle görüşmek istiyorum
bir insana bağlanabilir miyim
müşteri hizmetleri numarası
canlı destek var mı
çağrı merkezi telefonu
şikayetim var
şikayet etmek istiyorum
operatöre bağla
sizi arayabilir miyim
telefon numaranız nedir
kime şikayet edebilirim
memnun kalmadım
görevli çok kabaydı
temsilciyle konuşmak istiyorum
muayeneye itiraz etmek istiyorum
haksız yere kaldım nereye itiraz ederim
gerçek biriyle konuşmak istiyorum
""",
}

# Alan dışı ama araçla ilgili cümleler: modelin en kolay karıştıracağı örnekler.
KONU_DISI_ZOR = """
arabam çalışmıyor ne yapmalıyım
en iyi lastik markası hangisi
ikinci el araba fiyatları
kasko fiyatı ne kadar
trafik sigortası kaç para
benzin fiyatı ne kadar oldu
ehliyet nasıl alınır
ehliyet yenileme ücreti ne kadar
araba kredisi faizleri
arabamı satmak istiyorum
motor yağı ne zaman değişir
akü bitti ne yapayım
hangi araba daha az yakar
oto yıkama nerede var
köprü geçiş ücreti ne kadar
park cezası nasıl ödenir
MTV ne kadar
araba kiralamak istiyorum
klima gazı kaç para
debriyaj değişimi ne kadar tutar
en yakın benzinlik nerede
sürücü kursu ücretleri
diş muayenesi için randevu
doktor randevusu almak istiyorum
göz muayenesi ne kadar
hastaneden randevu nasıl alınır
kan tahlili sonucum
pasaport için hangi belgeler lazım
uçak bileti ne kadar
otobüs saatleri
otobüs bileti almak istiyorum
kargom nerede
siparişimi iptal etmek istiyorum
otel rezervasyonumu değiştir
kedimin veteriner randevusu
kedi muayenesi kaç para
fatura gecikme bedeli ne kadar
kredi kartı borcum var
kira sözleşmesi için belgeler
okul kaydı için gerekli evraklar
bana şiir yaz
fıkra anlat
hava nasıl
maç kaç kaç
kaç yaşındasın
python öğrenmek istiyorum
yemek tarifi ver
dolar kaç lira
hangi partiye oy vereyim
asdfgh
aaaa
123456
evet
hayır
bilmiyorum
""".strip().splitlines()

ORNEKLER = {k: v.strip().splitlines() for k, v in HAM.items()}
