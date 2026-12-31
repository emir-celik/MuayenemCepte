"""Cevabın gerçekten soruyu cevaplayıp cevaplamadığını ölçen sınav. Eğitimde kullanılmaz.

Her satır: soru | cevabın ilk paragrafında aranan ifade (Türkçe harfsiz, düzenli ifade).
Sorular, cevap kartları yazılmadan önce yazıldı. GERCEK bölümü WebFAQ'dan (CC BY 4.0) aynen alındı."""

YENI = """
arka lastiklerimin dişi bitmiş muayeneden kalır mıyım|agir kusur|gecmez
lastiğin yanağında şişlik var geçer mi|agir kusur|gecmez
önde iki farklı marka lastik var sorun olur mu|ayni
arabada kışlık lastik takılı değil aralıkta muayeneye girebilir miyim|kontrol\\w* yapilm|bakilm
lastiğe çivi batmış ama hava kaçırmıyor|hafif
sağ kısa farım yanmıyor geçer miyim|agir kusur|gecmez
far ayarım bozuk diye kalır mıyım|hafif
farın camı çatladı ama ışık veriyor|hafif
farlarım sarardı mat duruyor problem mi|mat|agir|hafif
led ampul taktım farlara muayenede sıkıntı çıkar mı|led|ampul
stop lambalarından biri yanmıyor|agir kusur|gecmez
arka camdaki üçüncü stop yanmıyor geçer mi|agir kusur|gecmez
geri vitese takınca lamba yanmıyor|agir kusur|gecmez
plaka lambası yanmazsa kalır mıyım|hafif
sis farım yok sadece çerçevesi var olur mu|hafif|sis
arka sis lambam çalışmıyor|hafif
sol sinyalim çalışmıyor|agir kusur|gecmez
dörtlüler çalışmıyor muayene olur mu|agir kusur|gecmez
ön camda boydan boya çatlak var|agir|gorus
camda küçük taş izi var değiştirmem gerekir mi|hafif
yan camlar film kaplı kalır mıyım|hafif
cam düğmesi bozuk şoför camı inmiyor|hafif
sileceklerim çalışmıyor|agir kusur|gecmez
silecek lastiği eskimiş|hafif
cam suyu fışkırtmıyor|agir kusur|gecmez
sağ dikiz aynam kırık geçer mi|hafif
sol yan ayna yok|agir kusur|gecmez
kornam ötmüyor|agir kusur|gecmez
arka emniyet kemerinin tokası bozuk|agir kusur|gecmez
airbag ışığı sönmüyor kalır mıyım|hafif
abs lambası yanıyor geçer mi|agir kusur|gecmez
motor arıza lambası yanıyor muayeneden kalır mıyım|motor ariza|ariza lambasi
check engine ışığı yanık duruyor|motor ariza|ariza lambasi
balatalar bitti muayeneden döner mi|agir kusur|gecmez
fren diskleri inceldi ne olur|emniyetsiz|asinma
el frenim tutmuyor|agir kusur|gecmez
el freni kolu çok yukarı çıkıyor|hafif
frenlerde yalpa var sağ sol eşit tutmuyor|agir kusur|gecmez|30
direksiyonda boşluk var|agir kusur|gecmez
direksiyonu çevirirken ses geliyor|hafif
rotilde boşluk çıktı ne yapmalıyım|agir kusur|gecmez
rot başı toz lastiği yırtık|hafif
amortisör yağ kaçırıyor kalır mıyım|hafif
amortisörüm patlak|agir|hafif
arabayı bastırdım yay kestirdim geçer mi|hafif
motor altından yağ damlatıyor|hafif
araba su eksiltiyor radyatör kaçırıyor|hafif
altından benzin sızıyor|agir kusur|gecmez
egzozum patlak çok ses yapıyor|agir kusur|gecmez
egzozu düz boru yaptırdım varex var|agir kusur|gecmez|egzoz
kaporta çürük pas var geçer mi|pas|curuk
tampon kırık bantla tutturdum|hafif|tampon
çamurluk göçük boyasız kalır mı|cizik|gocuk|madde
arabayı mat siyah folyo kaplattım ruhsatta beyaz|agir kusur|gecmez|renk
bagaj kapağım kilitlenmiyor|agir kusur|gecmez
şoför kapısı içeriden açılmıyor|agir kusur|gecmez
kalorifer çalışmıyor sorun mu|agir kusur|gecmez
klimam bozuk muayeneden geçer miyim|klima
km göstergesi bozuk çalışmıyor|agir kusur|gecmez
kilometresi düşürülmüş araç muayenede anlaşılır mı|hafif
akü gevşek duruyor|hafif
yangın tüpüm yok kalır mıyım|hafif
ilk yardım çantasının tarihi geçmiş|hafif|ilk yardim
stepne yerine tamir kiti var kabul edilir mi|kit|stepne
üçgen reflektörü unuttum|hafif
çekme halkası kayıp|hafif
çeki demiri taktırdım ruhsata işletmedim|agir kusur|gecmez
şasi numarası paslanmış okunmuyor|agir kusur|gecmez
motor numarası ruhsattakiyle tutmuyor|hafif
lpg tankımın 10 yılı doldu|agir kusur|gecmez|tank
lpg ruhsata işli değil muayeneye girsem|agir kusur|gecmez|islen|islet
koltuklardan birini söktüm geçer mi|koltuk
çakar taktım muayenede sorun çıkar mı|agir kusur|gecmez
havalı korna var geçer mi|agir kusur|gecmez
cama telefon tutucu taktım sorun mu|madde|bulamad
taksimetrenin muayenesi geçmiş|agir kusur|gecmez
takograf muayenesi bitti kamyon kalır mı|agir kusur|gecmez
motosiklete kasksız gitsem olur mu|hafif|kask
motorun yan ayağı yok|agir kusur|gecmez
şarj soketi kırık elektrikli aracım geçer mi|agir kusur|gecmez
bataryanın altı çizik vurmuşum tesla|batarya
plakam eğri büğrü okunmuyor|agir kusur|gecmez
plaka vidalı sorun olur mu|agir|vida
plaka üstündeki muayene pulu düştü|sorun
hgs borcum var muayene yaparlar mı|yapilmaz|yapilamaz|hayir
kaskom bitti muayene olur mu|kasko
trafik sigortam dün bitti girebilir miyim|sigorta
mtv borcunu taksite böldüm muayene olur mu|taksit
ocak ayında mtv ödemeden muayeneye girilir mi|ocak
muayenesi geçmiş araba satılır mı|sat|noter
yeni araba aldım sıfır ilk muayenesi ne zaman|3 yas|uc yas|3 yil
arabam yurt dışında kaldı muayenesi geçti ceza öder miyim|yurt
çekme belgeli arabanın muayenesi için ne gerekiyor|cekme
ağır kusurla eve kadar sürebilir miyim|onerilm|tavsiye|kullanma
emniyetsiz çıktı arabayı nasıl götüreceğim|surulemez|surulmez|cekici
hafif kusur çıktı tekrar gelmem lazım mı|hayir|gerekmez
hafif kusuru yaptırmazsam ne olur|gecti|gider|onay
ikinci kez kaldım yine ücret alırlar mı|ucret|yeniden
bir ayı geçirdim tekrar muayene için para ister mi|yeniden|ucret
istasyonda tamir yapıyorlar mı|hayir|yapilamaz|yapilmaz
muayeneye giderken arabayı yıkatmam gerekir mi|yika|temiz
randevusuz gitsem alırlar mı|randevu
randevu saatini kaçırdım ne olacak|gec|resmi
ehliyetim yok arabayı muayeneye götürebilir miyim|ehliyet
annemin arabasını ben götürsem vekalet ister mi|vekalet|kimlik|gerekmez|gotur
şirket arabası için ne lazım|yetki|sirket
kredi kartına taksit var mı|taksit yok|hayir|taksit
yabancı banka kartı geçer mi|yerli|hayir
muayene raporunu kaybettim nasıl alırım|rapor
eski sahibinin kilometresini öğrenebilir miyim|hayir|yasal|verilmez|sizin adiniza
arabaya logo yazdırmak için ne lazım|logo
polis muayeneye gönderdi ne yapmalıyım|zorunlu|tutanak
çıkma motor taktım sorun olur mu|motor
karavana çevirttim ne gerekiyor|proje|tadilat
okul servisi için ek şart var mı|okul
sunroof camı çatlak|hafif
gündüz farı yanmıyor|hafif
debriyaj pedalının lastiği yok|hafif
aks körüğü yırtılmış kalır mıyım|hafif
park sensörü çalışmıyor geçer mi|sensor|madde|hafif
"""

GERCEK = """
Ağır kusurlu araçlar muayeneden geçebilir mi?|hayir|onaylanmaz|gecmez|gecemez
Hafif kusurlu araçlar muayeneden geçer mi?|evet|onaylanir|gecer
Far ayarı bozuksa muayeneden geçer mi?|hafif
Far uzunlar yanmıyor muayeneden geçer mi?|agir kusur|gecmez
Hangi durumda farlar muayeneden geçmez?|agir
Trafik Sigortası Olmayan Araç Muayeneden Geçer mi?|sigorta
Çıkma motorlu araç muayeneden geçer mi?|motor
Sıfır araca LPG takılınca muayene gerekiyor mu?|evet|gerek
İlkyardım Çantası Olmayan Araçlar Muayeneden Geçebilir mi?|hafif
Egzoz emisyonundan geçemezsem ne olur?|1 ay|tekrar
Sıfır Araçlarda Egzoz Muayene Süresi Kaç Yıl?|3 yas|3 yil|uc yas
Araç Muayene Tekrarı Nasıl Yapılır?|1 ay
Muayene Gecikme Cezası Ne Kadar?|5
Araç muayenesi için gerekli evraklar 2022?|gerekenler|kimlik|ruhsat
LPG Ruhsata Nasıl İşletilir?|noter|proje|montaj
Araca Logo İşletme Nasıl Yapılır?|logo
"""

# Araçla ilgili ama muayeneyle ilgisiz; cevap uydurulmamalı.
DISARIDA = """
en iyi yaz lastiği hangi marka
motor yağı kaç kilometrede değişir
far ampulünü nasıl değiştiririm
ikinci el egea alınır mı
araba kiralama fiyatları ne kadar
balata değişimi kaç lira
kasko fiyatı neye göre belirlenir
klima gazı dolumu kaç para
ehliyet yenileme ücreti ne kadar
arabamı kaça satabilirim
cam filmi taktırmak ne kadar
lastik basıncı kaç olmalı
akü kaç yıl dayanır
benzin mi dizel mi alayım
yol yardım numarası nedir
oto yıkama nerede var
silecek suyu yerine ne konur
airbag nasıl çalışır
trafik sigortası en ucuz nerede
araba kaplama kaç tl
""".strip().split("\n")

def oku(metin):
    return [(s.split("|", 1)[0], s.split("|", 1)[1]) for s in metin.strip().split("\n")]
