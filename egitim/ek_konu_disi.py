"""Araç kelimesi geçen ama muayeneyle ilgisi olmayan cümleler.

Kullanıcı denemesinde "arabamda ceset var" ve "arabam kaza yaptı" ücret cevabı aldı; eğitim buna göre genişletildi.
"""

_ARAC = ["arabam", "aracım", "motorum", "kamyonum", "taksim", "otobüs", "traktörüm", "minibüsüm"]
_ICINDE = ["arabamda", "bagajımda", "aracın içinde", "kamyonda", "takside", "arka koltukta"]
_NESNE = ["ceset", "kedi", "yılan", "fare", "bomba", "hayalet", "para", "uyuyan biri", "elma", "televizyon", "dinozor", "balık", "silah", "valiz"]
_OLAY = ["kaza yaptı", "çalındı", "yandı", "uçtu", "denize düştü", "konuşuyor", "bana küstü", "ağlıyor", "takla attı", "duvara çarptı", "yolda kaldı", "su kaynattı",
         "çok güzel", "kırmızı renkli", "çok hızlı gidiyor", "aşık oldu", "beni seviyor", "kayboldu", "çamura battı", "bozuldu", "tamirde", "park yerinde yok"]
SACMA_EGITIM = [f"{_ICINDE[i % len(_ICINDE)]} {n} var" for i, n in enumerate(_NESNE)] + [f"arabamda {n} var" for n in _NESNE[::2]] \
    + [f"{_ARAC[i % len(_ARAC)]} {o}" for i, o in enumerate(_OLAY)] + [f"arabam {o}" for o in _OLAY[::2]] + """
kaza yaptım
kaza geçirdim ne yapmalıyım
biri arabama çarptı
arabayla adama çarptım
arabanın üstüne ağaç düştü
arabamı çekmişler
arabamın camını kırmışlar
komşum arabamı çizdi
arabam pembe olsun istiyorum
araba kelimesi kaç harfli
araba yarışı izledim
motorla tura çıktım
kamyon şoförü olmak istiyorum
otobüste telefonumu unuttum
takside cüzdanımı düşürdüm
traktörle tarla sürüyorum
arabayla ay a gidilir mi
arabam yüzebilir mi
araba yıkamak keyifli
arabamı kime vereyim
arabada uyudum
arabamda müzik çalmıyor
arabamın adı boncuk
arabaya ne isim koysam
araba oyunu öner
en pahalı araba kimin
elektrikli araba mı benzinli mi alayım
egzozdan duman çıkıyor neden
lastik patladı ne yapayım
far ampulü nasıl değişir
fren balatası nerede satılır
muayene masasındaki doktor
doktor muayene etti
kadın doğum muayenesi
sen insan mısın
beni seviyor musun
adın ne
kim yaptı seni
naber lan
aptal mısın
seni dava edeceğim
canım sıkılıyor
karnım aç
uykum geldi
bugün günlerden ne
iki kere iki kaç
lalala
blabla
qwerty
deneme deneme
test
abc
hmm
ne diyorsun sen
anlamadım
ben bir muzum
mavi masa koşuyor
kalem yedim
birini öldürdüm
banka soydum
evde yangın var
polis beni arıyor
karım beni terk etti
patlıcan biber domates
istanbul çok kalabalık
ankara başkent
izmirde deniz güzel
manisa üzümü
yarın doğum günüm
cumartesi pikniğe gidiyorum
3 ay önce evlendim
2 yıl askerlik yaptım
kredi kartımı kaybettim
telefonum bozuldu
kimliğimi çaldırdım
""".strip().splitlines()

SACMA_GELISTIRME = """
arabamda köpek var
arabam uçurumdan yuvarlandı
bagajda karpuz var
arabam bugün çok mutlu
kamyonum şarkı söylüyor
motosikletimi satsam mı
trafikte biri bana küfretti
arabama kuş pisledi
taksici beni dolandırdı
otobüsü kaçırdım
zürafa dans ediyor
arabamı garajda unuttum
ankarada kar var
3 ay tatil yapacağım
arabam su alıyor
""".strip().splitlines()

# Eğitimden önce yazıldı, seçimde kullanılmadı.
SACMA_SINAV = """
arabamda papağan var
torpidoda bıçak buldum
arabam ağaca tosladı
otomobilim kayaya bindirdi
aracımı hırsız götürmüş
kamyonum dereye yuvarlandı
motorum kıskanç
arabam rüyamda konuştu
arabamın kokusu çok kötü
taksiye bindim
minibüste kavga çıktı
arabam uzaylılar tarafından kaçırıldı
arabaya sığmıyorum
arabama isim arıyorum
traktör yarışına katılacağım
otobüs çok kalabalıktı
arabayla fotoğraf çektirdim
arabamı boyayan usta kayıp
sarhoşum
en sevdiğim renk mor
patates kızartması
dün gece rüya gördüm
hesabımdan para çekilmiş
bana yalan söyleme
bursada kebap yedim
antalyaya tatile gidiyoruz
6 ay hamileyim
pazar kahvaltısı yapalım
cuma namazı kaçta
sandalye uçuyor
""".strip().splitlines()
