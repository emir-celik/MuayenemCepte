"""Belirli sorulara verilen net cevaplar.

Parça kartlarında kusur derecesi elle yazılmaz: madde numarasıyla Bakanlığın tablosundan (data/kusurlar.json) okunur.
"""

import json
import re
from dataclasses import dataclass

from app.bilgi import ARACLAR, CAGRI_MERKEZI, VERI
from app.metin import ascii_yap

_TABLO = json.loads((VERI / "kusurlar.json").read_text(encoding="utf-8"))
MADDE: dict[str, list[str]] = _TABLO["maddeler"]
KUSUR_KAYNAK = ("Bakanlık kusurlar tablosu (1 Haziran 2026)", _TABLO["adres"])
SINIF = {"otobus": "1", "kamyon": "2", "romork": "3", "otomobil": "4", "ticari_otomobil": "4", "kamyonet": "5", "minibus": "6", "traktor": "7", "motosiklet": "8"}
assert set(SINIF) == set(ARACLAR)

@dataclass(frozen=True)
class Kart:
    baslik: str
    ust: tuple[str, ...]  # Bağlı olduğu genel konular; ilki cevapta kullanılır
    satirlar: tuple[tuple[str, str, str], ...] = ()  # madde numaraları, kısa anlatım, sorudaki ipucu
    metin: tuple[str, ...] = ()
    kaynak: str | None = None  # app.bilgi.KAYNAK anahtarı; satırlı kartta kusurlar tablosu

def _parca(baslik, *satirlar, ust=(), metin=()):
    return Kart(baslik, (*ust, "kusur", "kontrol"), tuple(satirlar), tuple(metin))

def _soru(baslik, ust, kaynak, *metin):
    return Kart(baslik, ust if isinstance(ust, tuple) else (ust,), (), metin, kaynak)

KARTLAR: dict[str, Kart] = {
    # Işıklar
    "k_far": _parca("Farlar",
        ("5.4.12/5.4.16", "Yanmayan uzun far", r"uzun"),
        ("5.7.20", "Yanmayan gündüz farı", r"gunduz"),
        ("5.3.22", "Bozuk far ayarı", r"ayar"),
        ("5.3.10", "Zayıf yanan far", r"zayif|az yan|los|sonuk|kisik"),
        ("5.1.5", "Matlaşmış far reflektörü", r"\bmat|sarar|\bsari|buzlu|soluk"),
        ("5.1.16", "Çatlak far camı", r"catla"),
        ("5.1.11", "Kırık far", r"kiri|kirdi|parcala"),
        ("5.3.9/5.3.23", "Tek bir kısa farın bile yanmaması", r"yanm|calism|bozu|patla|kisa|gitti|gitmis|sonm|sondu|gecmez")),
    "k_led": _parca("LED ve xenon far",
        ("5.3.19/5.1.9", "Otomatik yükseklik ayarı olmayan xenon far", r"xenon|zenon|ksenon"),
        ("5.5.27", "Onaysız takılan LED veya xenon sis farı", r"sis"),
        ("5.2.8", "Kurallara uymayan renkte ışık", r"renk|mavi|kirmizi|yesil|mor|serit"),
        ("5.1.9", "Onaysız far (sonradan takılan LED ampul gibi)", r"."),
        ("5.3.24", "Işık çizgisi belirsiz veya çok yüksek LED far", r"$^"), ust=("tadilat",)),
    "k_sis": _parca("Sis farı",
        ("5.10.13", "Yanlış renkte arka sis lambası", r"arka.*renk|renk.*arka"),
        ("5.10.1", "Çalışmayan arka sis lambası", r"arka"),
        ("5.5.18", "Çalışmayan ön sis farı", r"."),
        ("5.10.11", "Arka sis lambasının olmaması", r"$^")),
    "k_stop": _parca("Fren (stop) lambası",
        ("5.9.21", "Yanmayan üçüncü fren lambası", r"ucuncu|3|orta|arka cam|ust"),
        ("5.9.24", "Frene basmadan sürekli yanan fren lambası", r"surekli|hep yan|sonmuyor|basmadan"),
        ("5.7.10", "Yanmayan arka park lambası", r"park"),
        ("5.9.2", "Tek bir fren lambasının bile yanmaması", r".")),
    "k_sinyal": _parca("Sinyal ve dörtlü",
        ("5.15.1", "Çalışmayan dörtlü ikaz", r"dortlu|flasor"),
        ("5.14.22", "Çalışmayan yan sinyal", r"yan sinyal|aynadaki|camurluk"),
        ("5.14.8", "Rengi solmuş sinyal", r"solm|soluk"),
        ("5.14.21", "Yanlış renkte sinyal", r"renk|beyaz|kirmizi"),
        ("5.14.16", "Hatalı (hızlı) yanıp sönen sinyal", r"hizli|cok hiz"),
        ("5.14.1", "Tek bir sinyalin bile yanmaması", r".")),
    "k_geri_vites": _parca("Geri vites lambası",
        ("5.13.16", "Çalışmayan geri vites sesli uyarısı", r"ses|bip|uyari"),
        ("5.13.17", "Sürekli yanan geri vites lambası", r"surekli|hep|sonm"),
        ("5.13.15", "Yanmayan geri vites lambası", r".")),
    "k_plaka_isigi": _parca("Plaka lambası",
        ("5.11.9", "Yanlış renkte plaka ışığı", r"renk|mavi|led"),
        ("5.11.1", "Yanmayan plaka lambası", r".")),
    # Görüş
    "k_cam": _parca("Cam çatlağı ve hasarı",
        ("4.1.46", "Açılmayan sürücü camı", r"acilm|inm|dugme|otomatik|indir|acm"),
        ("4.1.57", "Tavan camının olmaması", r"(tavan|sunroof).*yok"),
        ("4.1.58", "Hasarlı tavan camı", r"tavan|sunroof"),
        ("4.1.53", "Arka camda ağır hasar", r"arka cam.*(kiri|kiril|patla|yok)"),
        ("4.1.55", "Arka camda küçük hasar", r"arka cam"),
        ("4.1.52", "Yan camda ağır hasar", r"yan cam.*(kiri|patla|yok)|kapi cami.*(kiri|patla|yok)"),
        ("4.1.54", "Yan camda küçük hasar", r"yan cam"),
        ("4.1.51", "Görüşü engellemeyen küçük hasar (taş izi gibi)", r"tas|kucuk|ufak|nokta|kose|kenar|cizik|minik"),
        ("4.1.41", "Ön camda görüşü engelleyen çatlak", r".")),
    "k_cam_filmi": _parca("Cam filmi",
        ("4.1.50", "Ön cama yapıştırılan renkli film", r"on cam"),
        ("4.1.43", "Sonradan boyanmış cam", r"boya"),
        ("4.1.42", "Cam filmi", r"."), ust=("tadilat",), metin=("Trafik denetimindeki kurallar ayrıdır.",)),
    "k_silecek": _parca("Silecek ve cam suyu",
        ("4.3.23", "Boş cam suyu deposu", r"su(yu)? (yok|bit)|bos|doldur"),
        ("4.3.22", "Çalışmayan cam yıkama", r"su|fiskiye|fiskir|yikama|puskur"),
        ("4.3.19", "Yıpranmış silecek lastiği", r"lasti|supurge|eski|yipra|\biz\b|kotu sil"),
        ("4.3.20", "Sileceğin olmaması", r"yok|sokuk|kopt|kirik|kirildi"),
        ("4.3.21", "Çalışmayan silecek", r".")),
    "k_ayna": _parca("Aynalar",
        ("4.2.19", "İç aynanın olmaması", r"ic ayna|icerideki|iceri|ic dikiz"),
        ("4.2.28/4.2.29", "Olmayan veya iş görmeyen sağ dış ayna", r"sag"),
        ("4.2.27", "Az hasarlı sol dış ayna", r"sol.*(cizik|catla|hafif)"),
        ("4.2.26", "Olmayan veya iş görmeyen sol dış ayna", r"sol|yok|kopt|dustu"),
        ("4.2.3", "Hasarlı ayna", r"kiri|catla|hasar"),),
    # Lastik ve jant
    "k_lastik": _parca("Lastikler",
        ("6.7.15", "Yanağı balon yapmış lastik", r"balon|sis(ik|lik|m)|yumru"),
        ("6.7.6", "Lastiğe batmış çivi gibi yabancı madde", r"civi|vida|cam parca|batm|batti"),
        ("6.7.17/6.7.18", "Yanağı tamir edilmiş lastik", r"yama|tamir"),
        ("6.7.14", "Yarık, yırtık veya kesik lastik", r"yari|yirt|kesik|kesil|catla"),
        ("6.7.19", "Patlak lastik", r"patla|inik"),
        ("6.11.8", "Yanlış dönüş yönüne takılmış lastik", r"yon|ters"),
        ("6.11.3", "Aynı aksta farklı ebatta lastik", r"ebat|olcu|boyut"),
        ("6.8.6", "Diş derinliği sınırın altında kalan lastik", r"dis|kabak|asin|bitm|bitik|eski|duz|mm|derin|silik"), ust=("ekipman",),
        metin=("Kabak lastiği muayeneden önce değiştirin.",)),
    "k_farkli_lastik": _soru("Farklı marka lastik", ("ekipman", "kusur", "kontrol"), "sss",
        "Aynı akstaki iki lastiğin birbirinin aynı olması gerekir: iki ön lastik aynı, iki arka lastik aynı olmalı.",
        "Ön ve arka lastikler birbirinden farklı olabilir. Aynı aksta farklı ebat ise ağır kusurdur."),
    "k_kis_lastigi": _soru("Kış lastiği", ("ekipman", "kontrol"), "sss",
        "Muayenede yaz veya kış lastiği kontrolü yapılmaz.", "Lastiğin diş derinliğine, hasarına ve janta uyumuna bakılır. Trafikteki kış lastiği zorunluluğu ayrı bir kuraldır."),
    "k_jant": _parca("Jant ve bijon",
        ("6.14.11", "Eksik bijon", r"bijon.*(yok|eksik|dusm|dustu|kayip|kiri)|eksik bijon"),
        ("6.14.9", "Gevşek bijon", r"bijon|somun"),
        ("6.11.9", "Aracın dışına taşan tekerlek", r"tas(an|ma|iyor|ti|mis)|genis|flans|spacer|disari|buyuk"),
        ("6.11.5", "Janta uymayan lastik", r"uym|uyum"),
        ("6.12.1", "Hasarlı jant", r"hasar|yamuk|egri|catla|kirik|carp|vur|bozuk|ezik"), ust=("tadilat",),
        metin=("Çelik jant tek başına kusur olarak yazılmıyor; ebat, uyum ve taşmaya bakılıyor.",)),
    # Fren
    "k_fren": _parca("Frenler ve balata",
        ("2.30.14", "Göstergede yanan balata uyarısı", r"(balata|fren).*(isik|isig|lamba|uyari|ikaz)"),
        ("2.27.59", "Aşınma sınırına gelmiş fren diski", r"disk"),
        ("2.27.58", "Aşınma sınırına gelmiş kampana", r"kampana"),
        ("2.13.44", "Sınırın altında fren hidroliği", r"hidrolik|fren yag|fren suyu|fren sivi"),
        ("2.19.23", "Fren hortumunda kılcal çatlak", r"hortum.*catla"),
        ("2.5.3", "Sızdıran fren sistemi", r"siz|kac|hortum|boru"),
        ("2.30.13", "Sınırı aşmış (bitmiş) balata", r"balata"),
        ("2.14.4", "Yıpranmış fren pedalı lastiği", r"pedal.*last"),
        ("2.3.10", "Aynı akstaki tekerleklerde %30'dan fazla fren farkı", r"fark|dengesiz|yalpa|esit|cek(iyor|me)|kayiyor|saga|sola|sag|arka"),
        ("2.2.1", "Çok düşük fren etkisi", r"zayif|tutm|dusuk|\baz|kotu"),
        ("2.1.1", "En az fren gücüne bile ulaşamayan araç", r"$^")),
    "k_el_freni": _parca("El freni",
        ("2.6.8", "Çalışmayan elektrikli el freni", r"elektr|dugme"),
        ("2.15.9", "Fazla yukarı çıkan el freni kolu", r"yukari|cok cek|bosluk|kol|dis"),
        ("2.31.8", "Tam bırakmayan el freni", r"birakm|sikis|takil"),
        ("2.6.9", "Yeterince tutmayan el freni", r".")),
    "k_abs": _parca("ABS lambası", ("2.33.14", "Sökülmüş ABS", r"sok|iptal|yok"), ("2.33.11", "ABS arıza lambasının yanması", r".")),
    # Yürüyen aksam
    "k_direksiyon": _parca("Direksiyon",
        ("3.2.5", "Direksiyon çevrilince gelen ses", r"ses|gicir|tikir"),
        ("3.2.1", "Takılan (tutukluk yapan) direksiyon", r"tutuk|takil|kilit"),
        ("3.15.11", "Yanan direksiyon uyarı lambası", r"lamba|isik|isig|ikaz"),
        ("3.15.24", "Düşük direksiyon hidroliği", r"hidrolik|yag"),
        ("3.2.2", "Zor dönen direksiyon", r"zor|sert|agir don"),
        ("3.4.9", "Hasarlı direksiyon simidi", r"simit|simid|deri|soyul|kaplama"),
        ("3.3.1", "Fazla direksiyon boşluğu", r"bosluk|oynuyor|bos")),
    "k_rot": _parca("Rot, rotil ve salıncak",
        ("3.10.27", "Yırtık rot başı toz lastiği", r"rot bas.*(toz|koruk|lasti)"),
        ("6.1.38", "Yırtık rotil toz lastiği", r"toz|koruk|lasti"),
        ("6.1.47", "Boşluk yapmış salıncak", r"salincak|burc|tabla"),
        ("6.2.44", "Kırık veya sökük Z rot", r"z rot|askı rot|aski rot"),
        ("6.1.41", "Rotilde boşluk", r"rotil"),
        ("3.10.28", "Rot başında boşluk", r"rot"),
        ("6.4.1", "Ön tekerlek rulmanında fazla boşluk", r"bilya|rulman|porya"),),
    "k_amortisor": _parca("Amortisör ve yay",
        ("14.9.3", "Yağ kaçıran amortisör", r"yag|kacir|sizdir|akit|terle"),
        ("6.3.6", "Amortisör bağlantısında boşluk", r"bosluk|ses|takoz"),
        ("6.2.35", "Hasarlı yay veya makas", r"(yay|makas|helezon).*(kiri|hasar|catla)|kiri.*(yay|makas)"),
        ("6.3.1", "Amortisörün olmaması", r"yok|sokuk"),
        ("6.3.10", "Kırık veya hasarlı amortisör", r"kiri|hasar|patla|bitik|bitmis|bozuk")),
    "k_basik": _parca("Basık araç",
        ("6.2.36", "Aracın yere çok yakın olması (basık araç)", r"."), ust=("tadilat",),
        metin=("Yaylar hatalı tamir edilmişse veya boşta kalıyorsa sonuç ağır kusurdur; araç muayeneden geçmez.",)),
    "k_aks": _parca("Aks, motor ve vites",
        ("11.2.1", "Yırtık aks körüğü", r"koruk|koru[gk]|aks"),
        ("11.3.19", "Hasarlı şanzıman kulağı", r"sanziman"),
        ("11.3.16", "Hasarlı motor kulağı", r"kulak|kulag|takoz"),
        ("11.1.13", "Debriyaj pedalı lastiğinin olmaması", r"debriyaj|pedal"),
        ("11.1.6", "Hasarlı vites", r"vites")),
    # Kaçak, egzoz
    "k_kacak": _parca("Yağ, su ve yakıt kaçağı",
        ("14.1.4", "Sızdıran yakıt veya gaz borusu, depo", r"benzin|mazot|yakit|depo|gaz"),
        ("14.8.1", "Motor soğutma suyu kaçağı", r"su|radyator|antifriz|hararet"),
        ("14.9.6", "Direksiyon yağ kaçağı", r"direksiyon"),
        ("14.9.2", "Fren hidroliği kaçağı", r"fren|hidrolik"),
        ("14.7.8", "Motor veya şanzıman yağ kaçağı", r".")),
    "k_egzoz_ses": _parca("Egzoz sesi ve hasarı",
        ("14.2.13", "Gevşek veya kırık egzoz askısı", r"aski|sallan|gevse|sark"),
        ("14.3.2", "Kurallara uymayan egzoz", r"varex|spor|modifiye|duz boru|katalizor|susturucu|dpf|partikul|degis"),
        ("14.2.16", "Gürültülü çalışan egzoz", r"."), ust=("tadilat", "egzoz")),
    # Gövde
    "k_plaka": _parca("Plaka",
        ("1.2.27", "Ruhsatla uyuşmayan plaka", r"uyusm|tutm|farkli"),
        ("1.2.29", "Takıldığı yer yüzünden okunmayan plaka", r"yeri|kapat|onunde"),
        ("1.2.30/1.2.4", "Eksik plaka", r"yok|eksik|dustu|dusm|kayip|tek plaka|calin"),
        ("1.2.26", "Kurallara uymayan plaka", r"."), metin=("Yeni kayıt, nakil ve icra satışı gibi durumlarda plaka eksikliği kusur sayılmaz; belgesini götürün.",)),
    "k_plaka_vida": _soru("Vidalı plaka", ("kusur",), "sss",
        "Plaka, yönetmelikteki gibi takılmamışsa ağır kusur sayılır; vida plakayı bozuyorsa bu gruba girer.",
        "Böyle bir plakanın değiştirilmesi istenir. Vida yerine plakalık kullanın."),
    "k_pul": _soru("Muayene pulu", ("tarih_sorgu", "kusur"), "sss",
        "Plakadaki muayene pulunun düşmesi sorun olmaz.", "Muayene kaydı elektronik tutulur. Kontrolde sistemdeki kayda ve ruhsata bakılır."),
    "k_renk": _parca("Renk ve kaplama",
        ("1.1.73", "Yalnız tavan veya cam çerçevesinin farklı renkte olması", r"tavan|direk|cerceve"),
        ("1.1.65", "Ruhsattakinden farklı renk", r"."), ust=("tadilat",),
        metin=("Rengi değiştirdiyseniz rengin yazdığı faturayla muayeneyi yenileyin. Ardından 1 ay içinde noterde ruhsata işletin.",)),
    "k_kaporta": _soru("Göçük, çizik ve boya", ("kusur", "kontrol"), None,
        "Göçük, çizik veya boyasız parça için kusur tablosunda ayrı bir madde yok.",
        "Ağır kusur sayılanlar: keskin veya yaralayabilecek kenar, tekerleğe sürten çamurluk, taşıyıcı parçada çatlak veya kırık."),
    "k_pas": _soru("Pas ve çürük", ("kusur", "kontrol"), None,
        "Yüzeydeki pas için ayrı bir kusur maddesi yok; ama paslanıp keskinleşen parça ağır kusurdur.",
        "Taşıyıcı parçada çatlak veya kırık oluştuysa bu da ağır kusurdur ve araç muayeneden geçmez."),
    "k_tampon": _parca("Tampon ve çamurluk",
        ("7.6.12", "Tekerleğe sürten çamurluk", r"camurluk|davlumbaz"),
        ("7.5.6", "Keskin kenarlı tampon bağlantısı", r"keskin|braket"),
        ("7.5.19", "Darbe emmeyen veya onaysız değiştirilmiş tampon", r"."), metin=("Yaralama tehlikesi olan sarkık veya kesici parça ağır kusurdur.",)),
    "k_kapi": _parca("Kapı, kaput ve bagaj",
        ("10.3.25", "Kilitlenmeyen bagaj kapağı", r"bagaj"),
        ("10.3.19", "Kilidi çalışmayan motor kaputu", r"kaput"),
        ("10.3.18", "İçeriden açılmayan sürücü kapısı", r"iceriden|icerden|sofor|surucu"),
        ("10.3.22", "Kullanılamayan kapı kolu", r"kol"),
        ("10.3.20", "Kilidi çalışmayan kapı", r".")),
    "k_koltuk": _parca("Koltuklar",
        ("1.1.66", "Ruhsattakinden farklı koltuk sayısı", r"sok|cikar|sayi|eksik|ekle|iptal|yok"),
        ("10.4.19", "Ayarlanamayan sürücü koltuğu", r"ayar|kaym"),
        ("10.4.6", "Hasarlı koltuk", r"."), ust=("tadilat",), metin=("Koltuk sökmek veya eklemek tadilattır; otomobilde de ruhsata işletmeniz gerekir.",)),
    "k_kemer": _parca("Emniyet kemeri",
        ("13.1.16", "Olmayan veya kullanılamayan arka kemer", r"arka"),
        ("13.1.15", "Olmayan veya kullanılamayan ön kemer", r"on |sofor|surucu"),
        ("13.1.15", "Olmayan veya kullanılamayan kemer", r".")),
    "k_airbag": _parca("Hava yastığı",
        ("13.2.5", "Hasarlı (açılmış) hava yastığı", r"acil|patla|hasar|yok|sokuk|cikma"),
        ("5.17.4", "Yanan airbag lambası", r".")),
    "k_korna": _parca("Korna ve çakar",
        ("5.2.6", "İzinsiz çakar, siren veya sesli uyarı", r"cakar|siren|tepe"),
        ("13.6.11", "Araçta sonradan takılmış korna düzeneği", r"hava|melod|farkli korna|tak|degis"),
        ("13.6.3", "Sesi bozuk korna", r"kisik|\baz\b|zayif|\bses|bazen|arada"),
        ("13.6.1", "Çalışmayan korna", r".")),
    # İçeri
    "k_ariza_lamba": _soru("Motor arıza lambası", ("kusur", "kontrol"), None,
        "Motor arıza lambası için kusur tablosunda ayrı bir madde yok, tek başına kalma sebebi olarak yazılmıyor.",
        "Yine de arıza egzoz ölçümünü bozabilir; geçerli egzoz ölçümü olmaması ağır kusurdur. Gitmeden arızayı baktırın.",
        "Diğer lambalar: ABS lambası ağır kusur, airbag lambası hafif kusur."),
    "k_kalorifer": _parca("Kalorifer",
        ("13.3.13", "Ön camın buğusunu çözmeyen kalorifer", r"bugu|cam"),
        ("13.3.12", "Çalışmayan kalorifer", r".")),
    "k_klima": _soru("Klima", ("kusur", "kontrol"), None,
        "Bozuk klima muayeneden kalma sebebi değildir; tabloda yalnız onaysız klima montajı yer alıyor (hafif kusur).",
        "Kalorifer ayrıdır: çalışmaması veya ön cam buğusunu çözmemesi ağır kusurdur."),
    "k_km": _parca("Kilometre ve hız göstergesi",
        ("13.9.3", "Önceki muayeneye göre düşük kilometre", r"dusur|dusuk|geri|oynan|\baz"),
        ("13.9.6", "Çalışmayan hız göstergesi", r"hiz"),
        ("13.9.7", "Çalışmayan kilometre sayacı", r".")),
    "k_aku": _parca("Akü ve kablolar",
        ("5.20.3", "Hasarlı elektrik kablosu", r"kablo.*(hasar|soyul|yirt|kopuk|yanik|acik)|tesisat"),
        ("5.20.4", "Düzgün döşenmemiş kablo", r"kablo"),
        ("5.19.6", "Artı kutup kapağının olmaması", r"kutup|kapak|kapag"),
        ("5.19.9", "İyi sabitlenmemiş akü", r"gevse|sabit|oynu|sallan|bagla")),
    "k_sensor": _soru("Park sensörü ve kamera", ("kusur", "kontrol"), None,
        "Park sensörü veya geri görüş kamerasının bozuk olması için tabloda ayrı bir madde yok.",
        "Karıştırılmasın: yanmayan geri vites lambası ağır kusurdur. Sürücü destek sisteminin arıza lambası hafif kusurdur."),
    "k_aksesuar": _soru("Telefon tutucu ve aksesuar", ("kusur", "tadilat"), None,
        "Telefon tutucu, araç kamerası veya süs için kusur tablosunda ayrı bir madde bulamadım.",
        "Görüşünüzü kapatmaması gerekir. Emin olmak için muayeneye girerken çıkarın."),
    "k_maddesiz": _soru("Tabloda olmayan parçalar", ("kusur", "kontrol"), None,
        "Radyo, anten, panjur, turbo ve benzeri parçalar için kusur tablosunda ayrı bir madde bulamadım.",
        "Yaralayabilecek keskin veya kopuk parça ağır kusurdur. Motor arızası egzoz ölçümünü bozabilir."),
    "k_duman": _soru("Egzozdan duman çıkması", ("egzoz", "kusur"), None,
        "Duman, egzoz ölçümünden kalmanıza yol açabilir; geçerli egzoz ölçümü olmaması muayenede ağır kusurdur.",
        "Önce aracı servise gösterin, sonra egzoz ölçümüne girin."),
    # Ekipman
    "k_ekipman_yok": _parca("Eksik ekipman",
        ("15.8.11", "Yangın tüpünün olmaması", r"yangin|tup"),
        ("15.16.3", "İlk yardım çantasının olmaması", r"ilk ?yardim|canta"),
        ("5.16.15", "Üçgen reflektörün olmaması", r"ucgen|reflektor"),
        ("6.16.12/6.16.11", "Stepne veya yerine geçen tamir seti olmaması", r"stepne|yedek last|tamir kiti|kopuk|kit"),
        ("8.2.16", "Çekme kancasının olmaması", r"cekme|kanca|halka"),
        ("13.5.1", "Takozun olmaması", r"takoz"),
        ("12.2.5", "Motosiklette kaskın olmaması", r"kask"), ust=("ekipman",), metin=("Süresi geçmiş yangın tüpü için tabloda ayrı bir madde yok; yine de yenileyin.",)),
    "k_ilkyardim": _soru("İlk yardım çantasının içi", "ekipman", "sss",
        "Çantada olması gerekenler: 3 üçgen sargı bezi, 2 büyük sargı bezi, 1 kutu gaz kompresi, 10 yara bandı, 10 çengelli iğne, flaster, makas, 2 eldiven, yanık örtüsü, turnike, esmark bandajı, antiseptik solüsyon ve el feneri.",
        "Çantanın hiç olmaması hafif kusurdur."),
    "k_ceki": _parca("Çeki demiri",
        ("8.4.25", "Ruhsata işlenmemiş çeki demiri", r"ruhsat|islet|islen|isli|proje|tak"),
        ("8.4.17", "Onaysız çeki demiri", r"."), ust=("tadilat",), metin=("Önce onaylı proje ve tadilat sonrası muayene, sonra noterde ruhsata işletme gerekir.",)),
    # Numara, motor, gaz
    "k_sasi_no": _parca("Şasi ve motor numarası",
        ("1.1.58", "Ruhsatla uyuşmayan motor numarası", r"motor"),
        ("1.1.36", "Bulunamayan şasi numarası", r"yok|bulunam"),
        ("1.1.41", "Okunmayan şasi numarası", r".")),
    "k_cikma_motor": _soru("Motor değişimi", ("tadilat", "kusur"), "sss",
        "Çıkma motor tek başına kusur sayılmaz; ama motor numarası ruhsatla uyuşmuyorsa hafif kusur yazılır.",
        "Motorun faturasını saklayın ve yeni numarayı ruhsata işletin. Yakıt türü değiştiyse bu ağır kusurdur."),
    "k_lpg_ruhsat": _parca("Ruhsata işlenmemiş LPG",
        ("1.1.60", "Yakıt türünün ruhsatla uyuşmaması (işlenmemiş LPG)", r"."), ust=("lpg",),
        metin=("LPG'yi işletmek için Yakıt Sistemi Montaj Belgesi ve onaylı projeyle muayeneye girin, sonra notere gidin.",)),
    "k_lpg_tank": _parca("LPG tankının süresi",
        ("14.1.26", "LPG tankı etiketinin okunmaması", r"etiket|okunm"),
        ("14.1.34", "Kullanım süresi dolmuş LPG tankı", r"."), ust=("lpg",),
        metin=("Tankı değiştirince montaj belgesini ve tank faturasını getirin.",)),
    "k_lpg_yeni": _soru("Yeni takılan LPG", "lpg", "sss",
        "LPG takılınca, geçerli muayeneniz olsa da yeniden muayene olup LPG'yi noterde ruhsata işletmeniz gerekir.",
        "Yakıt Sistemi Montaj Belgesi ile yetkili mühendisin çizdiği proje istenir. Muayeneden sonra notere gidin."),
    "k_elektrikli_parca": _parca("Batarya ve şarj soketi",
        ("15.20.10", "Hasarlı batarya koruması", r"koruma|muhafaza|alt|cizik"),
        ("15.20.5", "Hasarlı batarya gövdesi", r"batarya|pil"),
        ("15.20.7", "Hasarlı yüksek voltaj kablosu", r"kablo|voltaj"),
        ("15.20.4", "Hasarlı şarj soketi", r"."), ust=("elektrikli",)),
    # Araç türüne özel
    "k_motosiklet": _parca("Motosiklet parçaları",
        ("12.5.7", "Yan ayağın olmaması", r"ayak|ayag|sehpa"),
        ("12.2.6", "Kask vizörünün hasarlı olması", r"vizor"),
        ("12.2.5", "Kaskın olmaması", r"kask|eldiven"),
        ("11.2.17", "Aşınmış zincir", r"zincir"),
        ("12.6.5", "Hasarlı sele", r"sele|koltuk"), ust=("ekipman",)),
    "k_ticari": _parca("Takograf ve taksimetre",
        ("15.14.13", "Muayenesi geçmiş taksimetre", r"taksimetre"),
        ("15.12.4", "Taksi levhasının olmaması", r"levha|tabela"),
        ("13.10.3", "Muayenesi geçmiş takograf", r"muayene|kalib|gecm|damga|bit"),
        ("13.10.1", "Takografın olmaması", r"takograf")),
    "k_okul": _parca("Okul servisi",
        ("10.5.30", "Yaş sınırını geçmiş okul servisi", r"yas|eski|model"),
        ("10.5.35", "Şeffaf olmayan (filmli) servis camı", r"cam|film"),
        ("10.5.34", "Kamera ve kayıt cihazının olmaması", r"kamera"),
        ("1.1.64", "Ruhsatta okul servisi yazmaması", r"ruhsat"),
        ("10.5.24", "Okul servisi yönetmeliğindeki özelliklerin sağlanmaması", r"$^")),
    "k_karavan": _soru("Karavana çevirme", "tadilat", "tadilat",
        "Karavana çevirmek tadilattır: onaylı proje, tadilat sonrası muayene ve ardından ruhsata işletme gerekir.",
        "Projesiz dönüştürülen veya projesiyle uyuşmayan araç ağır kusur alır."),
    # Borç ve sigorta
    "k_kasko": _soru("Kasko", "borc", "sss", "Hayır, kasko şart değil; istenen, zorunlu trafik sigortasıdır.", "Kaskonuz bitmiş olsa da muayene olabilirsiniz."),
    "k_sigorta": _soru("Trafik sigortası", "borc", "sss",
        "Hayır, geçerli trafik sigortası olmadan muayene yapılmaz.", "Sigortayı yenileyip gelin. İstasyon sistemden bakar; görünmezse poliçenin aslını ister."),
    "k_ceza_borcu": _soru("Trafik ve HGS cezası", "borc", "sss",
        "Hayır, ödenmemiş trafik cezası veya kaçak geçiş (HGS/OGS) cezası varken muayene yapılmaz.", "Borcu ödeyin veya vergi dairesine başvurup taksitlendirin. 3 Aralık 2026 tebliğinde son başvuru 5 Şubat 2027."),
    "k_mtv": _soru("MTV borcu", "borc", "sss",
        "Hayır, vergi borcu varken muayene yapılmaz; yalnız ocak ve temmuzda o dönemin vergisi ayın son gününe kadar borç sayılmaz.",
        "Yani ocak ayında, yeni dönemin MTV'sini ödemeden muayene olabilirsiniz. Eski dönem borçları yine engeldir."),
    "k_borc_taksit": _soru("Taksitlendirilmiş borç", "borc", "borc_teblig",
        "Evet, borcunuzu taksitlendirip taksitleri aksatmazsanız tamamını kapatmadan muayene olabilirsiniz; vergi dairesi fenni muayene izin belgesi verir.",
        "3 Aralık 2026 tebliği vadesi 30 Kasım 2026'ya kadar dolmuş MTV, trafik cezası ve geçiş borçlarını kapsar. Son başvuru 5 Şubat 2027, ilk taksit şubat 2027.",
        "Başvuru gib.gov.tr, e-Devlet veya vergi dairesinden yapılır. Aracı satacaksanız borcun tamamını ödemeniz gerekir."),
    # Sonuç ve tekrar
    "k_agirla_surus": _soru("Ağır kusurla trafiğe çıkma", ("kusur", "tekrar"), "sss",
        "Eksikler giderilene kadar aracı trafikte kullanmamanız önerilir.", "Ağır kusurda kesin sürüş yasağı yazılmaz; bu yasak \"emniyetsiz\" sonucunda vardır. 1 ay içinde tamir ettirip tekrar gelin."),
    "k_agir_gecer": _soru("Ağır kusur geçer mi?", ("kusur", "tekrar"), "yonetmelik",
        "Hayır, ağır kusurlu araç muayeneden geçemez.", "1 ay içinde düzeltip tekrar gelirseniz ilk tekrar ücretsizdir."),
    "k_emniyetsiz": _soru("Emniyetsiz çıkan araç", ("kusur", "tekrar"), "yonetmelik",
        "Emniyetsiz yazılan araç, muayenesi tamamlanmadan karayolunda sürülemez.", "Aracı çekiciyle tamire götürün. 1 ay içindeki ilk tekrar muayenesi ücretsizdir."),
    "k_hafif": _soru("Hafif kusur çıkınca", ("kusur", "tekrar"), "yonetmelik",
        "Evet, hafif kusurla muayeneden geçtiniz; tekrar gelmeniz gerekmez.", "Kusur rapora yazılır ve gidermeniz istenir. Tamir etmezseniz bir sonraki muayenede ağırlaşmış olabilir."),
    "k_ikinci": _soru("İkinci kez kalma", ("tekrar", "ucret"), "sss",
        "Evet, ikinci kez kalırsanız sonraki muayene için ücreti yeniden ödersiniz.", "Ücretsiz tekrar hakkı 1 ay içinde ve bir kez kullanılır."),
    "k_bir_ay": _soru("1 aylık süreyi geçirme", ("tekrar", "ucret"), "sss",
        "1 ayı geçirirseniz ücretsiz tekrar hakkınız biter; ücreti yeniden ödeyip baştan muayene olursunuz.", "Bu süre uzatılamaz."),
    "k_tamir": _soru("İstasyonda tamir", ("tekrar", "kontrol"), "yonetmelik",
        "Hayır, istasyonda tamir yapılmaz, parça sökülüp takılmaz.", "İstasyon sizi belli bir servise de yönlendiremez. Tamiri istediğiniz ustada yaptırıp tekrar gelin."),
    "k_rapor": _soru("Kayıp muayene raporu", ("tarih_sorgu",), "sss",
        "Muayene raporunuzu e-Devlet'teki araç muayene raporu sorgulama hizmetinden yeniden alabilirsiniz.", "TÜVTÜRK sitesinde de Dijital Muayene Raporu bölümü var."),
    "k_km_gecmis": _soru("Eski kilometre kayıtları", ("tarih_sorgu",), "sss",
        "Hayır, yalnız araç sizin adınıza kayıtlıyken yapılan muayenelerin kilometresi verilir.", "Önceki sahiplerin muayene bilgileri yasal nedenlerle paylaşılmaz."),
    # Muayene günü
    "k_randevusuz": _soru("Randevusuz gitme", ("randevu_al",), "sss",
        "Muayene randevuyla ve randevu saatinde yapılır; randevu almadan gitmeyin.", "Yalnız egzoz ölçümü için randevu gerekmez."),
    "k_gec_kalma": _soru("Randevuya geç kalma", ("hazirlik", "randevu_yonet"), None,
        "Geç kalmak için yayımlanmış resmî bir süre bulamadım; gecikecekseniz hemen istasyonu arayın.", "Kaçırdıysanız yeni randevu alın. 15-20 dakika erken gitmenizi öneririm."),
    "k_temizlik": _soru("Aracı yıkatma", "hazirlik", None,
        "Aracı yıkatma zorunluluğu yok; ama plaka, farlar ve şasi numarası temiz ve okunur olsun.", "Bagajı da boşaltın; stepne ve yangın tüpüne ulaşılabilmeli."),
    "k_ehliyet": _soru("Ehliyet gerekir mi?", ("baskasi", "belgeler"), "sss",
        "İstasyon sizden kimlik ister; kimlik kartı, ehliyet veya pasaport olur. Ama aracı yolda sürmek için ehliyet gerekir.", "Ehliyetiniz yoksa aracı ehliyeti olan biri götürsün; ruhsat sahibinin gelmesi şart değil."),
    "k_aile": _soru("Aileden birinin aracı", "baskasi", "sss",
        "Evet, aracı siz götürebilirsiniz; bir takvim ayında bir şahıs aracı için vekâlet gerekmez, kendi kimliğiniz yeter.", "Aynı ay ikinci bir araç götürürseniz yetki yazısı veya vekâlet istenebilir."),
    "k_sirket": _soru("Şirket aracı", ("baskasi", "belgeler"), "sss",
        "Şirket aracında ruhsat, geçerli trafik sigortası, götüren kişinin kimliği ve yetki yazısı hazırlayın.", "Yetki yazısı her durumda istenmeyebilir; gitmeden istasyona sorun."),
    "k_logo": _soru("Araca logo işletme", ("tadilat", "belgeler"), "sss",
        "Logo işletmek isteğe bağlıdır: logoyu araca yerleştirin, sonra ruhsat ve kimliğinizle istasyona gidin.", "Aracın geçerli muayenesi olmalı. Şirket aracında yetki yazısı istenebilir."),
    "k_zorunlu": _soru("Polisin gönderdiği muayene", ("muayenesiz_ceza", "belgeler"), "sss",
        "Buna zorunlu muayene denir; polisin verdiği tutanakla istasyona gidin.", "Belgeler ve ücret normal muayeneyle aynıdır. Trafik polisiyle birlikte gelen araca öncelik verilir."),
    "k_korse": _soru("Boyun korsesi", "ekipman", "sss",
        "Hayır, özel araçta boyun korsesi gerekmez.", "Yalnız yetki belgeli yolcu taşıtlarında her 10 koltuk için 1 tane gerekir."),
    # Ödeme
    "k_taksit": _soru("Taksit", "odeme", "sss", "Hayır, taksit yok; ücret tek seferde ödenir.", "Bir kısmı nakit, bir kısmı kart da olmaz."),
    "k_yabanci_kart": _soru("Yabancı kart", "odeme", "sss", "Hayır, yalnız yerli bankaların Visa, Mastercard ve TROY kartları geçer.", "American Express ve yurt dışı kartları kabul edilmez. Nakit ödeyebilirsiniz."),
    # Süre ve özel durumlar
    "k_sifir": _soru("Sıfır aracın ilk muayenesi", "periyot", "periyot",
        "Sıfır hususi otomobilin ilk muayenesi 3 yaş sonunda, sonra 2 yılda bir yapılır.", "Motosiklet ve traktörde de ilk muayene 3 yaş sonundadır. Taksi, kamyonet, minibüs, otobüs ve kamyonda 1 yaş sonundadır.",
        "Yaş, uygunluk belgesindeki imal tarihinden sayılır."),
    "k_satis": _soru("Muayenesiz araç satışı", ("tarih_sorgu", "muayenesiz_ceza"), None,
        "Yayımlanan rehberlere göre noter, muayenesi geçmiş aracın satışını yapmıyor; bunu resmî metinden doğrulayamadım.", "Satıştan önce muayeneyi yenileyin veya notere sorun. Çekme belgeli araçta durum farklı olabilir."),
    "k_yurtdisi": _soru("Yurt dışında geçen süre", "gecikme", "yonetmelik",
        "Hayır, muayene araç yurt dışındayken bittiyse o süre için gecikme alınmaz.", "Bunun için girişten sonra 1 ay içinde muayene olun ve yurt dışında kaldığı süreyi belgeleyin."),
    "k_cekme": _soru("Çekme belgeli araç", ("belgeler", "gecikme"), "sss",
        "Çekme belgeli araç trafiğe çıkmadan muayene olmalı: geçerli trafik sigortası ve kimlik gerekir, borç olmamalı.",
        "Aracın çekili kaldığı süre için gecikme alınmaz.", "Son muayene TÜVTÜRK'te yapılmadıysa tarihini belgeyle göstermeniz gerekir."),
    "k_egzoz_kalma": _soru("Egzoz ölçümünden kalma", "egzoz", "egzoz",
        "1 ay içinde aynı istasyonda bir kez ücretsiz tekrar ölçtürebilirsiniz.", "7. günden sonra trafiğe çıkmanıza izin verilmez. Önce arızayı serviste düzelttirin."),
    "k_egzoz_yil": _soru("Egzoz ölçümü kaç yılda bir?", "egzoz", "sss",
        "Hususi otomobilde ilk ölçüm 3 yaş sonunda, sonra 2 yılda bir yapılır; diğer motorlu araçlarda 1 yaş sonunda ve her yıl.", "Motosiklet, traktör, elektrikli ve hibrit araçlar muaftır."),
    "k_itiraz": _soru("Sonuca itiraz", "gorevli", "sss",
        f"Sonuca itiraz için çağrı merkezini arayın: {CAGRI_MERKEZI}.", "Pazar hariç 08.00-20.00 arası açık. Muayene raporunu yanınızda bulundurun."),
    # Alışılmadık sorular
    "k_muaf": _soru("Muayeneye girmeyen araçlar", "periyot", "kanun",
        "Muayene motorlu araçlar içindir; bisiklet, at arabası, oyuncak araba ve tekerlekli sandalye için araç muayenesi istenmez.",
        "Motoru 0,25 kW'ı ve hızı 25 km/saati geçmeyen, pedal destekli elektrikli bisiklet de kanunda bisiklet sayılır. Elektrikli skuter (e-skuter) muayene ücret listesinde yer almaz.",
        "Motorlu bisiklet (50 cc'ye ve 45 km/saate kadar) muayeneye girer. Tekne ve uçak bu istasyonların işi değildir."),
    "k_is_makinesi": _soru("İş makinesi muayenesi", "periyot", "trafik_yon",
        "Hayır, iş makineleri bu istasyonlarda değil, tescilini yapan kuruluşta muayene edilir.",
        "Tarımda kullanılanları ziraat odası, diğerlerini üyesi olduğunuz ticaret veya sanayi odası tescil eder. Forklift, kepçe veya biçerdöver için önce bu kuruluşa sorun."),
    "k_klasik": _soru("Klasik ve çok eski araç", "periyot", "yonetmelik",
        "Evet, trafiğe çıkan eski araç da muayene olur; yaşı büyük diye muafiyet bulamadım.",
        "Hususi otomobil kaç yaşında olursa olsun 2 yılda bir muayene edilir. Müzelik veya klasik tescilli araçta farklı bir durum varsa çağrı merkezine sorun."),
    "k_hurda": _soru("Hurdaya ayrılacak araç", "muayenesiz_ceza", "kanun",
        "Hurda işlemi için muayene istendiğini yazan bir kural bulamadım; işlemi yapacağınız yere sorun.",
        "Araç hurda durumuna geldiyse 1 ay içinde tescilinin silinmesi için başvurulur. Hurdaya çıkarılmış aracı karayolunda sürmek yasaktır."),
    "k_garaj": _soru("Kullanılmayan araç", ("gecikme", "muayenesiz_ceza"), "kanun",
        "Araç yola çıkmadıkça muayenesizlik cezası kesilmez; ama gecikme ücreti garajda dururken de işler.",
        "Muayeneye götürdüğünüzde geciken her ay için ücrete %5 eklenir. Çekme belgeli geçen süre için gecikme alınmaz."),
    "k_plaka_kayip": _soru("Kayıp veya çalıntı plaka", ("kusur", "belgeler"), None,
        "Plakasız araç muayeneden geçmez ve trafiğe çıkamaz; önce polise veya jandarmaya bildirip yeni plaka çıkarın.",
        "Basım için noterin düzenlediği belge ve şoförler odası gerekir. Çalınan plaka başka araçta kullanılabileceği için bildirimi geciktirmeyin.",
        "Bu adımları basında ve sigorta sitelerinde yayımlanan rehberlerden derledim; gitmeden notere sorun."),
    "k_cekici": _soru("Çekiciyle muayeneye gelme", ("hazirlik", "muayenesiz_ceza"), None,
        "Çekiciyle gelmeyi yasaklayan bir kural bulamadım; muayenesi geçmiş araç için güvenli yol da budur.",
        "Ama araç istasyonda çalışır ve yürür durumda olmalı: frenler cihazda denenir, ışıklara bakılır. Çalışmıyorsa önce tamir ettirin."),
    "k_yolda": _soru("Muayeneye giderken yakalanma", ("muayenesiz_ceza",), "kanun",
        "Evet, ceza yazılabilir: süresi geçmiş araçla istasyona giderken de trafiğe çıkmış olursunuz; kanunda bunun için istisna bulamadım.",
        "Randevunuzu süre dolmadan alın veya aracı çekiciyle götürün. Durdurulursanız randevu bilginizi gösterin; polis muayene için izin belgesiyle süre verebilir."),
    "k_izleme": _soru("Muayeneyi izleme", "kontrol", "yonetmelik",
        "Muayeneyi istasyonun teknisyeni yapar; aracın yanında durup duramayacağınızı istasyondaki görevli söyler.",
        "Muayeneler kamerayla kaydedilir ve kayıtlar en az 6 ay saklanır. Sonuç size muayene raporuyla verilir."),
    "k_video": _soru("Muayenede video çekme", "kontrol", None,
        "İzin almadan çekmeyin; basına yansıyan istasyon tabelalarında görüntü ve ses kaydının izne bağlı olduğu yazıyor.",
        "Muayeneyi istasyon zaten kamerayla kaydeder. Sorun yaşarsanız kaydın incelenmesini isteyin."),
    "k_yaninda": _soru("Çocuk, evcil hayvan ve eşya", "hazirlik", None,
        "Yanınızda çocuk veya bir yakınınızın gelmesini yasaklayan bir kural bulamadım; ama muayene sırasında araç boş olsun.",
        "Evcil hayvanı araçta bırakmayın. Bagajı boşaltın; stepneye, yangın tüpüne ve LPG tankına ulaşılabilmeli. Bebek koltuğu için kusur tablosunda ayrı madde bulamadım."),
    "k_hasar": _soru("Muayenede araca zarar gelmesi", "gorevli", "yonetmelik",
        "Muayene işlemi sırasında oluşan hasardan istasyonu işleten firma sorumludur.",
        "İstasyondan ayrılmadan hasarı görevliye gösterip tutanak isteyin. Kamera kayıtları en az 6 ay saklanır; kaydın incelenmesini isteyin.",
        f"Çözülmezse çağrı merkezini arayın: {CAGRI_MERKEZI}."),
    "k_hava": _soru("Yağmurda ve karda muayene", ("calisma_saati", "randevu_yonet"), None,
        "Yağmur veya kar yüzünden muayenenin durduğunu yazan bir kural bulamadım; istasyon açıksa randevunuz geçerlidir.",
        f"Yollar kapalıysa gitmeden istasyonu veya {CAGRI_MERKEZI} numarasını arayın. Plaka, farlar ve şasi numarası çamursuz olsun."),
    "k_tekrar_kapsam": _soru("Tekrarda nelere bakılır?", ("tekrar", "kontrol"), "yonetmelik",
        "Tekrar muayenesinde raporunuzda yazan kusurların giderilip giderilmediğine bakılır.",
        "Raporu yanınızda götürün. 1 ay içindeki ilk tekrar ücretsizdir; araçta tadilat yaptıysanız özel muayene ve tam ücret gerekir."),
    "k_seri_no": _soru("Seri no eşleşmiyor hatası", "randevu_al", None,
        "Ruhsattaki 2 harf ve 6 rakamlık belge seri numarasını boşluksuz yazın; O harfi ile 0 rakamını karıştırmayın.",
        f"Ruhsat yenilendiyse eski belgenin numarası çalışmaz. Hata sürerse {CAGRI_MERKEZI} numarasını arayın. Bu sitede seri numarası istenmez."),
}

SINIF_AD = {"1": "otobüs", "2": "kamyon", "3": "römork", "4": "otomobil", "5": "kamyonet", "6": "minibüs", "7": "traktör", "8": "motosiklet"}

def _uygun(kodlar: str, sinif: str) -> str | None:
    return next((k for k in kodlar.split("/") if sinif in MADDE[k][2]), None)

def _turler(kod: str) -> str:
    return ", ".join(SINIF_AD[c] for c in MADDE[kod][2])

def _satir(kodlar: str, ad: str, sinif: str | None) -> tuple[str, str] | None:
    """Araç türüne uyan madde. Araç söylenmediyse otomobil sayılır; otomobilde olmayan maddenin yanına türleri yazılır."""
    if sinif:
        kod = _uygun(kodlar, sinif)
        return (kod, ad) if kod else None
    if kod := _uygun(kodlar, "4"):
        return kod, ad
    kod = kodlar.split("/")[0]
    return kod, f"{ad} ({_turler(kod)} için)"

def _basla(kod: str, ad: str) -> str:
    derece = MADDE[kod][1]
    if derece == "Hafif Kusur":
        return f"Geçer. {ad} hafif kusurdur; başka ağır kusur yoksa muayene onaylanır."
    if derece == "Ağır Kusur":
        return f"Geçmez. {ad} ağır kusurdur; düzeltip 1 ay içinde tekrar gelin."
    return f"Geçmez. {ad} emniyetsiz sayılır; araç tamir edilmeden yolda sürülemez."

_DERECE = {"Hafif Kusur": "hafif kusur", "Ağır Kusur": "ağır kusur", "Emniyetsiz": "emniyetsiz"}

def cevap(anahtar: str, soru: str, arac: str | None) -> list[str]:
    """`soru` boşsa (düğmeyle gelindiyse) belirli bir durum seçilmez, hepsi listelenir."""
    k = KARTLAR[anahtar]
    if not k.satirlar:
        return list(k.metin)
    m, sinif = ascii_yap(soru), SINIF.get(arac or "")
    eslesen = next((s for s in k.satirlar if re.search(s[2], m)), None) if m else None
    secilen = _satir(eslesen[0], eslesen[1], sinif) if eslesen else None
    diger = []
    for kodlar, ad, _ in k.satirlar:
        satir = _satir(kodlar, ad, sinif)
        if satir and (kodlar, ad) != (eslesen or ())[:2] and not (secilen and satir[0] == secilen[0]):
            diger.append(f"• {satir[1]}: {_DERECE[MADDE[satir[0]][1]]}")
    if secilen and not sinif and "4" not in MADDE[secilen[0]][2]:
        metin = [f"{eslesen[1]}: {_turler(secilen[0])} için {_DERECE[MADDE[secilen[0]][1]]}. Otomobil için tabloda böyle bir madde yok."]
    elif secilen:
        metin = [_basla(*secilen)]
    elif eslesen:
        metin = [f"{eslesen[1]}: kusur tablosunda bu madde {ARACLAR[arac].ad} için geçmiyor."]
    elif diger:
        metin = [f"{k.baslik} için sonuç, sorunun ne olduğuna göre değişir:"]
    else:
        return [f"{k.baslik} için kusur tablosunda bu araç türüne ait madde yok ({ARACLAR[arac].ad})."]
    if diger:
        metin.append(("Aynı konudaki diğer durumlar:\n" if eslesen else "") + "\n".join(diger[:5 if eslesen else 11]))
    return metin + list(k.metin)
