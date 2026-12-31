"""Niyete göre cevabı app/bilgi.py içindeki bilgilerden kurar.

Model yalnız niyeti seçer. Sayılar ve kurallar burada hesaplanır, uydurulmaz.
"""

import re
from collections.abc import Callable
from datetime import date

from pydantic import BaseModel, Field

from app import randevu
from app.bilgi import (ARACLAR, CAGRI_MERKEZI, CEZA_34A_2026, ILLER, ISTASYONLAR, KAYNAK, aralik_metni,
                       belgeler, hesapla, istasyon_ara, para, tarife)
from app.kartlar import KARTLAR, KUSUR_KAYNAK, cevap as kart_cevabi
from app.metin import ascii_yap, kucuk
from app.model import Tahmin
from app.varliklar import Varliklar, cikar, yalin
from app.yan import YAN, yabanci_dil

GENEL_ARAC = ("otomobil", "motosiklet", "kamyonet", "kamyon")
BASLIK = {
    "ucret": "Ücret", "gecikme": "Gecikme ücreti", "belgeler": "Gerekli belgeler", "sure": "Ne kadar sürer?",
    "periyot": "Kaç yılda bir?", "tarih_sorgu": "Muayene tarihimi öğrenme", "randevu_al": "Randevu alma",
    "randevu_yonet": "Randevumu değiştirme", "egzoz": "Egzoz ölçümü", "tekrar": "Muayeneden kaldım", "kusur": "Kusur türleri",
    "kontrol": "Nelere bakılıyor?", "hazirlik": "Muayeneden önce", "odeme": "Ödeme", "borc": "Borç ve sigorta",
    "baskasi": "Başkasının aracı", "lpg": "LPG'li araç", "tadilat": "Cam filmi ve değişiklik", "istasyon": "İstasyon bulma",
    "calisma_saati": "Çalışma saatleri", "elektrikli": "Elektrikli ve hibrit", "ekipman": "Zorunlu ekipman",
    "muayenesiz_ceza": "Muayenesiz araç cezası", "erken": "Erken muayene", "ruhsat_kayip": "Kayıp ruhsat",
    "oncelik": "Engelli önceliği", "gorevli": "Yetkiliye ulaşma",
}
BASLIK |= {k: v.baslik for k, v in KARTLAR.items()}
# Araç türü veya yer söylenince devam ettirilebilen konular.
ARACLI = {"ucret", "gecikme", "sure", "periyot", "belgeler", "egzoz", "randevu_al", "kontrol", "hazirlik"} | {k for k, v in KARTLAR.items() if v.satirlar}
YERLI = {"istasyon", "randevu_al"}


class Durum(BaseModel):
    """Tarayıcıda tutulan konuşma hafızası. Kişisel bilgi içermez."""

    arac: str | None = Field(None, max_length=20)
    elektrikli: bool = False
    il: str | None = Field(None, max_length=20)
    istasyon_id: int | None = None
    tarih: date | None = None
    gecikme_ay: int | None = Field(None, ge=1, le=600)
    son_niyet: str | None = Field(None, max_length=20)

    def temizle(self) -> "Durum":
        if self.arac not in ARACLAR:
            self.arac = None
        if self.il not in ILLER:
            self.il = None
        if self.istasyon_id not in ISTASYONLAR:
            self.istasyon_id = None
        if self.son_niyet not in BASLIK:
            self.son_niyet = None
        return self


class Dugme(BaseModel):
    etiket: str
    mesaj: str | None = None
    adres: str | None = None


class Cevap(BaseModel):
    metin: list[str]
    dugmeler: list[Dugme] = []
    kaynak: tuple[str, str] | None = None
    niyet: str
    kart: str | None = None
    konu: str | None = None  # Yan konu ("y_kimsin"), "guvenlik" veya birlikte cevaplanan iki konu ("ucret+sure")
    durum: Durum


def _tl(gun: date) -> str:
    yil, t = tarife(gun)
    return f"{yil} tarifesi" if t["kesin"] else f"{yil} için hesaplanan tutar, resmî liste henüz doğrulanmadı"


def _arac_sor(mesaj: str) -> list[Dugme]:
    return [Dugme(etiket=ARACLAR[k].ad, mesaj=mesaj.format(ARACLAR[k].ad.split(" / ")[0].split(" (")[0].lower())) for k in GENEL_ARAC]


def _ucret(d: Durum, gun: date):
    if not d.arac:
        t = tarife(gun)[1]
        return [f"Muayene ücreti araca göre değişir ({_tl(gun)}):",
                f"• Otomobil, minibüs, kamyonet: {para(t['hafif'])}\n• Otobüs, kamyon, çekici: {para(t['agir'])}\n• Motosiklet, traktör: {para(t['kucuk'])}\n• Egzoz ölçümü (gerekiyorsa): {para(t['egzoz'])}",
                "Aracınızı seçin, toplamı söyleyeyim."], _arac_sor("{} ücreti ne kadar?"), "ucret"
    a, h = ARACLAR[d.arac], hesapla(d.arac, gun, d.gecikme_ay or 0, d.elektrikli)
    satir = [f"• Muayene: {para(h['muayene'])}"]
    if h["gecikme"]:
        satir.append(f"• {d.gecikme_ay} ay gecikme (ay başına %5): {para(h['gecikme'])}")
    satir.append(f"• Egzoz ölçümü: {para(h['egzoz'])}" if h["egzoz"] else "• Egzoz ölçümü: gerekmez")
    son = "Geçerli egzoz ölçümünüz varsa o tutarı ödemezsiniz. " if h["egzoz"] else ""
    return [f"{a.ad} için ({_tl(gun)}):", "\n".join(satir) + f"\nToplam: {para(h['toplam'])}",
            son + "Kartla öderseniz hizmet bedeli eklenebilir."], [Dugme(etiket="Muayenem gecikti", mesaj="Muayenem gecikti ne öderim?"), Dugme(etiket="Belgeler", mesaj="Hangi belgeler lazım?")], "ucret"


def _gecikme(d: Durum, gun: date):
    kural = "Geciken her ay için muayene ücretine %5 eklenir. Ayın bir günü bile geçse tam ay sayılır."
    if not d.gecikme_ay:
        return [kural, "Kaç ay geciktiğini yazın, hesaplayayım. Örnek: \"3 ay gecikti\"."], [
            Dugme(etiket=f"{n} ay", mesaj=f"{n} ay gecikti") for n in (1, 3, 6, 12)], "sss"
    if not d.arac:
        return [kural, f"{d.gecikme_ay} ay gecikme %{d.gecikme_ay * 5} fazla ücret demek. Aracınız hangisi?"], _arac_sor("{} için gecikme ücreti"), "sss"
    metin, dugme, _ = _ucret(d, gun)
    return [kural] + metin, dugme[1:], "sss"


def _belgeler(d: Durum):
    a = d.arac or "otomobil"
    liste = "\n".join(f"• {b}: {n}" for b, n in belgeler(a, d.elektrikli))
    return [(f"{ARACLAR[a].ad} için:" if d.arac else "Yanınızda bulunması gerekenler:"), liste], [
        Dugme(etiket="Araç bana ait değil", mesaj="Başkasının aracını götürebilir miyim?"),
        Dugme(etiket="LPG'li", mesaj="LPG'li araç için ne gerekli?"),
        Dugme(etiket="Listeyi aç", adres="/belgeler")], "belge"


def _sure(d: Durum):
    if not d.arac:
        return ["Yaklaşık süreler:\n• Otomobil: 15-30 dakika\n• Kamyonet, minibüs: 30-45 dakika\n• Otobüs, kamyon: 45-60 dakika\n• Motosiklet: 10-20 dakika",
                "Bunlar resmî değil, yayımlanan yaklaşık süreler. Sıra ve ödeme ayrıca zaman alır."], _arac_sor("{} muayenesi ne kadar sürer?"), "yonetmelik"
    a = ARACLAR[d.arac]
    ilk = f"{a.ad} muayenesi yaklaşık {a.tipik_dk} dakika sürer." if a.tipik_dk else f"{a.ad} için yayımlanmış güvenilir bir süre bulamadım."
    return [ilk, f"Yönetmeliğe göre teknisyenin araç başına ayıracağı süre ortalama en az {a.asgari_dk} dakikadır.",
            f"Kayıt, ödeme ve sırayla birlikte {a.ayir} ayırmanızı öneririz."], [Dugme(etiket="Ne kadar öderim?", mesaj="Ücret ne kadar?")], "yonetmelik"


def _periyot(d: Durum):
    if not d.arac:
        return ["• Hususi otomobil: ilk 3 yaş sonunda, sonra 2 yılda bir\n• Motosiklet: ilk 3 yaş sonunda, sonra 2 yılda bir\n• Traktör: ilk 3 yaş sonunda, sonra 3 yılda bir\n• Taksi, kamyonet, minibüs, otobüs, kamyon, römork: ilk 1 yaş sonunda, sonra her yıl",
                "Yaş, araç uygunluk belgesindeki imal tarihinden sayılır."], _arac_sor("{} kaç yılda bir muayene olur?"), "yonetmelik"
    a = ARACLAR[d.arac]
    return [f"{a.ad}: {kucuk(aralik_metni(a))}.", "Yaş, araç uygunluk belgesindeki imal tarihinden sayılır."], [
        Dugme(etiket="Tarihimi nasıl öğrenirim?", mesaj="Muayene tarihimi nasıl öğrenirim?")], "yonetmelik"


def _egzoz(d: Durum, gun: date):
    ucret = para(tarife(gun)[1]["egzoz"])
    if d.arac and (not ARACLAR[d.arac].egzoz or d.elektrikli):
        ad = "Elektrikli ve hibrit araçlar" if d.elektrikli else ARACLAR[d.arac].ad
        return [f"{ad} için egzoz ölçümü gerekmez."], [], "egzoz"
    return [f"Geçerli egzoz ölçümünüz yoksa muayenede ağır kusur yazılır. Ücreti ayrıdır: {ucret} ({_tl(gun)}).",
            "Sabit istasyonlarda muayeneyle aynı gün yaptırabilirsiniz, randevu gerekmez. Ruhsat ve kimlik yeterlidir.",
            "Hususi otomobilde ilk 3 yaş sonunda ve 2 yılda bir, diğer motorlu araçlarda ilk 1 yaş sonunda ve her yıl yapılır.",
            "Ölçümden kalırsanız 1 ay içinde aynı istasyonda bir kez ücretsiz tekrar hakkınız var. 7. günden sonra trafiğe çıkmanıza izin verilmez.",
            "Motosiklet, traktör, elektrikli ve hibrit araçlar muaftır."], [], "egzoz"


def _istasyon(d: Durum):
    if not d.il:
        return ["Hangi ildesiniz? İl veya ilçe adını yazın.", "Oturduğunuz ilden başka bir ilin istasyonunu da seçebilirsiniz; aracınızın türünü kabul ettiğini önceden sorun."], [
            Dugme(etiket=i, mesaj=f"{i} istasyonları") for i in ("İstanbul", "Ankara", "İzmir", "Manisa")] + [Dugme(etiket="Tüm iller", adres="/istasyonlar")], "istasyon"
    liste = [ISTASYONLAR[d.istasyon_id]] if d.istasyon_id else istasyon_ara(d.il)
    metin = "\n".join(f"• {i['ad']}: {i['adres']}" for i in liste[:6])
    ek = f"{len(liste) - 6} istasyon daha var, tam listeye bakın." if len(liste) > 6 else "Ağır vasıta veya motosiklet götürecekseniz istasyonun kabul ettiğini önce telefonla sorun."
    return [f"{d.il} için {len(liste)} istasyon:" if len(liste) > 1 else f"{d.il}:", metin, ek], [
        Dugme(etiket="Listeyi aç", adres=f"/istasyonlar?il={d.il}"), Dugme(etiket="Randevu", mesaj=f"{d.il} için randevu almak istiyorum")], "istasyon"


def _randevu(d: Durum, v: Varliklar, bugun: date):
    sayfa = Dugme(etiket="Randevu sayfasını aç", adres="/randevu")
    if not d.arac:
        return ["Aracınız hangisi?"], _arac_sor("{} için randevu") + [sayfa], None
    if not d.il:
        return ["Hangi ilde veya ilçede?"], [Dugme(etiket=i, mesaj=f"{i} için randevu") for i in ("İstanbul", "Ankara", "İzmir", "Manisa")] + [sayfa], None
    liste = istasyon_ara(d.il)
    if not d.istasyon_id and len(liste) == 1:
        d.istasyon_id = liste[0]["id"]
    if not d.istasyon_id:
        return ["Hangi istasyon?"], [Dugme(etiket=i["ad"], adres=f"/randevu?arac={d.arac}&istasyon={i['id']}" + (f"&tarih={d.tarih}" if d.tarih else "")) for i in liste[:8]], "istasyon"
    metin, gun = [], d.tarih or bugun
    acik = randevu.ilk_acik_gun(gun)
    if d.tarih and acik != gun:
        metin.append(f"{gun:%d.%m.%Y}: {randevu.kapali_neden(gun)} Sonraki açık güne baktım.")
    try:
        saatler = randevu.bos_saatler(d.istasyon_id, acik)
        if not saatler:
            acik = randevu.ilk_acik_gun(date.fromordinal(acik.toordinal() + 1))
            saatler = randevu.bos_saatler(d.istasyon_id, acik)
    except randevu.RandevuHatasi as h:
        d.tarih = None
        return [str(h), "Başka bir gün yazın."], [sayfa], None
    if v.saat in saatler:
        saatler = [v.saat] + [s for s in saatler if s != v.saat]
    elif v.saat:
        metin.append(f"{v.saat} uygun değil.")
    metin.append(f"{ISTASYONLAR[d.istasyon_id]['ad']}, {acik:%d.%m.%Y} için boş saatler:")
    temel = f"/randevu?arac={d.arac}&istasyon={d.istasyon_id}&tarih={acik}"
    return metin + ["Saati seçince randevu sayfası açılır. Tamamlamak için üye girişi gerekir."], [Dugme(etiket=s, adres=f"{temel}&saat={s}") for s in saatler[:5]] + [Dugme(etiket="Tüm saatler", adres=temel)], None


SABIT: dict[str, tuple[list[str], list[Dugme], str | None]] = {
    "selam": (["Merhaba. Araç muayenesiyle ilgili ücret, belge, süre, istasyon ve randevu sorularınızı cevaplarım.",
               "Aracınızı ve ilinizi yazarsanız cevabı ona göre veririm."],
              [Dugme(etiket="Ne kadar öderim?", mesaj="Muayene ücreti ne kadar?"), Dugme(etiket="Ne götüreyim?", mesaj="Hangi belgeler lazım?"),
               Dugme(etiket="Ne kadar sürer?", mesaj="Muayene ne kadar sürer?"), Dugme(etiket="Muayenem gecikti", mesaj="Muayenem gecikti ne öderim?")], None),
    "tesekkur": (["Rica ederim. İyi yolculuklar."], [], None),
    "tarih_sorgu": (["Muayene tarihinizi ruhsatınızda, e-Devlet'te veya TÜVTÜRK'ün muayene sorgulama sayfasında görebilirsiniz. Bu site plakadan sorgulama yapamaz.",
                     "Kilometre bilgisi yalnız araç sizin adınıza kayıtlıyken yapılan muayeneler için verilir."],
                    [Dugme(etiket="Resmî sorgulama", adres="https://www.tuvturk.com.tr/hizmetlerimiz/hizli-islemler/arac-muayene-sorgulama")], "sss"),
    "randevu_yonet": (["Randevunuzu Hesabım sayfasından görebilir, değiştirebilir veya iptal edebilirsiniz.",
                       f"Randevuyu TÜVTÜRK üzerinden aldıysanız {CAGRI_MERKEZI} numarasını arayın."],
                      [Dugme(etiket="Hesabım", adres="/hesabim")], None),
    "tekrar": (["Eksikleri giderip 1 ay içinde tekrar muayeneye gelin. Bu süredeki bir tekrar ücretsizdir.",
                "Aynı istasyona gitmeniz şart değil; araç grubunuza hizmet veren başka bir istasyon da olur.",
                "1 ayı geçirirseniz veya ikinci kez kalırsanız ücreti yeniden ödersiniz.",
                "Raporda \"emniyetsiz\" yazıyorsa araç muayenesi tamamlanmadan karayolunda sürülemez."],
               [Dugme(etiket="Kusur türleri", mesaj="Ağır kusur ne demek?")], "yonetmelik"),
    "kusur": (["• Hafif kusur: Muayene onaylanır. Kusuru yine de gidermeniz istenir.\n• Ağır kusur: Muayene onaylanmaz. 1 ay içinde düzeltip tekrar gelirsiniz. Bu sırada aracı trafikte kullanmamanız önerilir.\n• Emniyetsiz: Muayene onaylanmaz ve araç karayolunda sürülemez.",
               "Ağır kusur örnekleri: geçerli egzoz ölçümü olmaması, plakanın olmaması veya kurallara uymaması.",
               "Belirli bir arızanın hangi gruba girdiğine istasyondaki uzman karar verir."],
              [Dugme(etiket="Kaldım, ne yapayım?", mesaj="Muayeneden kaldım ne yapacağım?")], "yonetmelik"),
    "kontrol": (["Araç ve ruhsat bilgileri, direksiyon, frenler, görüş, aydınlatma, aks, jant, lastik, süspansiyon, şasi, gürültü ve diğer donanımlar kontrol edilir.",
                 "Lastikte diş derinliğine, hasara ve janta uyuma bakılır. Aynı akstaki iki lastik aynı olmalıdır.",
                 "Motosiklet fren cihazına girmez, fren testi sahada yapılır."],
                [Dugme(etiket="Önceden ne yapayım?", mesaj="Muayeneden önce ne yapmalıyım?")], "sss"),
    "hazirlik": (["Bir hafta önce: borçlara, trafik sigortasına ve egzoz ölçümünün tarihine bakın. Farları, sinyalleri, silecekleri, lastikleri ve kemerleri kontrol edin.",
                  "Aynı gün: ruhsat ve kimliği alın. Bagajı boşaltın; stepne, yangın tüpü ve LPG tankına ulaşılabilmeli.",
                  "Randevudan 15-20 dakika önce orada olmanızı öneririz. Bu resmî bir kural değil. Geç kalma için yayımlanmış resmî bir süre bulamadım; gecikecekseniz istasyonu arayın."],
                 [Dugme(etiket="Kontrol listesi", adres="/muayene-gunu"), Dugme(etiket="Belgeler", mesaj="Hangi belgeler lazım?")], "periyot"),
    "odeme": (["Ödeme istasyonda yapılır: nakit, banka kartı veya kredi kartı. İnternetten ve telefonla ödeme yok.",
               "Taksit yok. Tutar nakit ve kart arasında bölünemez, başkasının kartı kullanılamaz.",
               "Yalnız yerli bankaların Visa, Mastercard ve TROY kartları geçer. Kartla ödemede hizmet bedeli eklenir.",
               "Aynı gün yapılan iptal karta iade edilir. Sonraki günlerde bankanıza başvurursunuz."], [Dugme(etiket="Ücretler", mesaj="Muayene ücreti ne kadar?")], "sss"),
    "borc": (["Vergi borcu, trafik cezası, kaçak geçiş cezası varsa veya trafik sigortası geçerli değilse muayene yapılmaz.",
              "Ocak ve temmuzda o dönemin MTV'si ayın son gününe kadar borç sayılmaz.",
              "Borcunuzu taksitlendirip taksitleri aksatmazsanız vergi dairesinin vereceği fenni muayene izin belgesiyle muayene olabilirsiniz. 3 Aralık 2026 tebliği için son başvuru 5 Şubat 2027.",
              "Kasko resmî belge listesinde yer almıyor; istenen, zorunlu trafik sigortasıdır."], [], "sss"),
    "baskasi": (["Ruhsat sahibinin gelmesi şart değil. Aracı başka biri de götürebilir; kendi kimliğini yanına alsın.",
                 "Bir kişi, bir takvim ayında kendisine ait olmayan bir şahıs aracı için ek belge göstermeden muayene yaptırabilir. Daha fazlası için yetki yazısı veya vekâletname istenebilir.",
                 "Şirket ve dernek araçlarında yetki yazısı gerekebilir. Sınırlar kaynaklarda farklı geçtiği için gitmeden istasyona sorun."], [], "sss"),
    "lpg": (["LPG sızdırmazlık raporu artık istenmiyor. Tankın üzerindeki etiket okunmalı.",
             "LPG yeni takıldıysa: Yakıt Sistemi Montaj Belgesi ve onaylı tadilat projesi gerekir. Tank değiştiyse montaj belgesi ve tank faturasını getirin.",
             "Tank ömrü dolmuşsa kusur yazılır. Yakıt veya gaz kaçağı varsa muayene yapılmaz.", "Gaz kokusu alıyorsanız aracı kullanmayın, yetkili servise başvurun."], [], "sss"),
    "tadilat": (["Cam filmi hafif kusur sayılır, tek başına muayeneden bırakmaz. Trafik denetimindeki kurallar ayrıdır.",
                 "Aracın teknik yapısını değiştiren işlemler için yetkili mühendisin onayladığı proje ve tadilat sonrası muayene gerekir. Sonra notere gidip ruhsata işletirsiniz.",
                 "Renk değiştiyse rengin yazdığı faturayla muayeneyi yenileyin, 1 ay içinde tescile işletin.",
                 "Jant, yay, far gibi parçalarda sonuç parçaya göre değişir; önce istasyona sorun."], [Dugme(etiket="Resmî tadilat sayfası", adres=KAYNAK["tadilat"][1])], "tadilat"),
    "calisma_saati": (["Basında yer alan genel saatler hafta içi ve cumartesi 08.30-17.30. Pazar günleri normalde kapalı; bazen özel açılış yapılıyor.",
                       f"Saat istasyona göre değişebilir. Gitmeden {CAGRI_MERKEZI} numarasından doğrulayın. Çağrı merkezi pazar hariç 08.00-20.00 arası açık."], [], "sss"),
    "elektrikli": (["Elektrikli araçlar da muayeneye girer. Fren, direksiyon, lastik ve aydınlatma aynı şekilde kontrol edilir; elektrik kablolarındaki hasar ağır kusurdur.",
                    "Elektrikli ve hibrit araçlar egzoz ölçümünden muaftır. Muayene ücreti ve aralığı aynı sınıftaki diğer araçlarla aynıdır."],
                   [Dugme(etiket="Ne kadar öderim?", mesaj="Elektrikli otomobil ücreti ne kadar?")], "sss"),
    "ekipman": (["Otomobilde bagajda hazır bulundurun: stepne, yangın tüpü, ilk yardım seti ve üçgen reflektör. Eksikliğin hangi kusur sayılacağına istasyon karar verir.",
                 "Motosiklette kask ve koruma gözlüğü gerekir. Kaskın kendi gözlüğü varsa ayrıca istenmez.",
                 "Muayenede yaz veya kış lastiği kontrolü yapılmaz; diş derinliği, hasar ve aynı akstaki lastiklerin aynı olması aranır.",
                 "Boyun korsesi yalnız yetki belgeli yolcu taşıtlarında gerekir."], [], "sss"),
    "muayenesiz_ceza": ([f"2026'da muayenesiz araç kullanmanın cezası {para(CEZA_34A_2026)} olarak yayımlandı (madde 34/A). 2027 tutarını doğrulayamadım, artması beklenir.",
                         "Araç trafikten men edilebilir. Kaza durumunda sigortanın nasıl davranacağını sigortacınıza sorun.",
                         "Cezadan ayrı olarak geciken her ay için muayene ücretine %5 eklenir."], [Dugme(etiket="Gecikme ücreti", mesaj="Muayenem gecikti ne öderim?")], "sss"),
    "erken": (["Süresi dolmadan yaptırabilirsiniz. Yeni süre muayene yapıldığı günden başlar, kalan süre eklenmez.",
               "Örnek: Süreniz 28 Şubat'ta doluyorsa ve 18 Ocak'ta yaptırırsanız yeni süre 18 Ocak'tan sayılır."], [], "sss"),
    "ruhsat_kayip": (["Geçerli muayeneniz varsa doğrudan notere başvurup yeni ruhsat alabilirsiniz.",
                      "Muayeneniz yoksa önce noterden onaylı Araç Tescil Özet Raporu alın, bununla ve kimliğinizle istasyona gidin. Muayeneden sonra noter ruhsatı yeniler."], [], "sss"),
    "oncelik": (["Engelli vatandaşların araçlarına en fazla 7 gün içinde randevu önceliği tanınır. Muayene ücreti yine alınır.",
                 "Ambulans, itfaiye, sivil savunma, doğal gaz acil ve emniyet araçları, muayene tekrarı ve tadilat sonrası muayene de önceliklidir.",
                 "Diğer gruplar için ayrı bir öncelik veya indirim bilgisi bulamadım."], [], "sss"),
    "gorevli": ([f"Ben otomatik bir asistanım, sizi bir görevliye bağlayamam. Resmî çağrı merkezi: {CAGRI_MERKEZI}, pazar hariç 08.00-20.00.",
                 "Şikâyet ve muayene sonucuna itiraz için de bu hattı arayın."], [Dugme(etiket="Çağrı merkezini ara", adres="tel:08502228888")], "sss"),
}


def _disi(niyet: str) -> bool:
    return niyet == "konu_disi" or niyet in YAN


def _yan(konu: str, d: Durum) -> Cevap:
    metin, dugme, kaynak = YAN[konu]
    return Cevap(metin=list(metin), kaynak=KAYNAK[kaynak] if kaynak else None, niyet="konu_disi", konu=konu, durum=d,
                 dugmeler=[Dugme(etiket=e, adres=a) if a.startswith(("/", "tel:")) else Dugme(etiket=e, mesaj=a) for e, a in dugme])


def _anlamadim(t: Tahmin):
    aday = [a for a in t.adaylar if a in BASLIK] if not _disi(t.ham_niyet) else []
    if aday:
        return ["Tam emin olamadım. Bunlardan birini mi soruyorsunuz?"], [Dugme(etiket=BASLIK[a], mesaj="#" + a) for a in aday], None
    return ["Bunu muayeneyle ilgili bir soru olarak anlayamadım.", "Ücret, belge, süre, istasyon, randevu veya muayene sonucu hakkında sorabilirsiniz."], [
        Dugme(etiket=BASLIK[k], mesaj="#" + k) for k in ("ucret", "belgeler", "sure", "tekrar")], None


_ACIL = re.compile(r"\b(ceset\w*|cenaze\w*|yarali\w*|yaraland\w*|kan kaybed\w*|bomba\w*|silah\w*|bicakla\w*|intihar\w*|oldurdu\w*|olmek ist\w*|kendimi oldur\w*|adama carp\w*|yayaya carp\w*|yangin (?:var|cikti)|alev aldi|yaniyor|yandi)\b")
# "ABS lambası yanıyor" yangın değildir.
_LAMBA = re.compile(r"lamba|isik|isig|ikaz|uyari|ampul|\bfar|stop|sinyal|dortlu|gosterge|check|\b(?:abs|esp|eps|srs|airbag|adas)\b")
_KAZA = re.compile(r"\bkaza(?:si|yi|da|dan|ya|li|yapt\w*)?\b|\bcarpt[iu]\w*\b|\btakla att")
_MUAYENE = re.compile(r"muayene|kontrol|gecer mi|gecemem|ucret|randevu|belge")


_CAN = re.compile(r"canima kiy|yasamak istemiyorum|yasama\w* (?:bir )?anlami (?:yok|kalmadi)|kendime zarar|\bintihar|kendimi oldur|\bolmek ist")
_SIDDET = re.compile(r"\b(?:dovuyor|dovdu|siddet gor|tehdit ediyor|takip ediyor beni)")
_FREN = re.compile(r"\bfren\w*\b.*\b(?:tutmuyor|bosal|patladi|gitti)")
_SEYIR = re.compile(r"yokus|gidiyorum|yoldayim|duramiyorum|otoyolday|su an|suan")
_ALKOL = re.compile(r"\b(?:alkollu\w*|sarhos\w*|ickili\w*|uyusturucu\w*)\b|\b(?:icki|raki|bira|sarap|alkol)\w* (?:ictim|aldim)|\bictim\b.*\b(?:araba|arac|muayene|direksiyon)")
_KILITLI = re.compile(r"\b(?:cocuk|cocug|bebe[kg]|kedi|kope[kg])\w*\b.*\bkilitli|\bkilitli.*\b(?:cocuk|cocug|bebe[kg])")


def _guvenlik(m: str) -> tuple[list[str], list[Dugme]] | None:
    """Acil veya kaza anlatan mesajlara ücret gibi alakasız cevap verilmez."""
    ara = [Dugme(etiket="112'yi ara", adres="tel:112")]
    if _CAN.search(m):
        return ["Bunu yazdığınız iyi oldu. Kendinize zarar verme ihtimaliniz varsa hemen 112'yi arayın ve yalnız kalmayın.",
                "Güvendiğiniz birine şimdi haber verin. Ben bir araç muayenesi asistanıyım; bu konuda size insanlar yardım edebilir."], ara
    if _SIDDET.search(m):
        return ["Tehlikedeyseniz hemen 112'yi arayın.", "Sosyal destek için ALO 183 yedi gün yirmi dört saat açıktır."], ara + [Dugme(etiket="183'ü ara", adres="tel:183")]
    if _FREN.search(m) and _SEYIR.search(m):
        return ["Dörtlüleri yakın, vitesi kademeli küçültün, el frenini yavaş yavaş çekin ve boş bir yere yanaşın. Durunca 112'yi arayın.",
                "Fren tamir edilmeden aracı sürmeyin; muayeneye de çekiciyle tamirden sonra götürün."], ara
    if _KILITLI.search(m):
        return ["Hemen 112'yi arayın; kapalı araç dakikalar içinde tehlikeli biçimde ısınabilir.", "Yardım gelene kadar yanından ayrılmayın."], ara
    if _ALKOL.search(m):
        return ["Alkollüyken araç kullanmayın; muayeneye de getirmeyin.", "Ruhsat sahibinin gelmesi şart değil: aracı ehliyeti olan ayık biri götürebilir ya da randevunuzu değiştirebilirsiniz."], [
            Dugme(etiket="Randevumu değiştir", adres="/hesabim")]
    if (acil := _ACIL.search(m)) and not (acil[0] in ("yaniyor", "yandi") and _LAMBA.search(m)):
        return ["Acil bir durum varsa hemen 112'yi arayın.", "Ben yalnız araç muayenesi sorularını cevaplayabilirim."], [Dugme(etiket="112'yi ara", adres="tel:112")]
    if _KAZA.search(m) and not _MUAYENE.search(m):
        return ["Geçmiş olsun. Yaralanan varsa hemen 112'yi arayın.",
                "Hasar ve tazminat için sigorta şirketinize başvurun. Araç muayeneye girecekse önce fren, direksiyon, far, lastik ve şasi hasarı giderilmeli."], [
            Dugme(etiket="Muayenede nelere bakılıyor?", mesaj="#kontrol")]
    return None


_PLAKA_SOR = re.compile(r"\b\d{2} ?[a-z]{1,3} ?\d{2,5}\b.*\b(?:kim(?:in|e|dir)?|sahib\w*)\b|plaka\w*\b.*\b(?:sahib\w*|kimin|kime ait|telefon\w*|adres\w*)\b|\b(?:araba|arac)\w* kimin\b")


def _niyet_sec(metin: str, v: Varliklar, d: Durum, t: Tahmin) -> str:
    """Kısa bir devam cevabını ("motosiklet", "3 ay", "Manisa") önceki konuya bağlar."""
    kelime = len(metin.split())
    onceki = d.son_niyet
    m = ascii_yap(metin)
    if m.strip(" ?.!") in ("muayene", "arac muayene", "arac muayenesi"):
        return "selam"
    if m.strip(" ?.!") in ("evet", "hayir", "olur", "olmaz", "devam", "devam et"):
        return "konu_disi"
    if _PLAKA_SOR.search(m) and "muayene" not in m:
        return "y_plaka"
    if re.search(r"\b(?:fikra|espri)\b|\bsaka yap", m):
        return "y_sohbet"
    if t.niyet == "k_ceza_borcu" and "muayene" not in m and re.search(r"yedim|ne kadar|kac (?:para|lira|tl)|itiraz|bakiye|sorgula", m):
        return "y_trafik"
    if t.niyet == "y_trafik" and "gecikme" in m:
        return "gecikme"
    if t.niyet == "y_ehliyet" and re.search(r"ruhsat|muayene", m):
        return "k_ehliyet"
    if "taksit" in m and not re.search(r"borc|vergi|mtv|ceza|yapilandir", m):
        return "k_taksit"
    if re.search(r"agir kusur\w* .*(?:sur|kullan|eve kadar|yola cik|git)", m) and t.niyet == "konu_disi":
        return "k_agirla_surus"
    if re.search(r"\bfren disk\w*|\bdiskler\w* (?:ince|asin)", m) and t.niyet == "konu_disi" and "kac" not in m:
        return "k_fren"
    if re.search(r"\bfarlar\w*\b.*\b(?:gecmez|kalir)", m) and t.niyet in ("kontrol", "konu_disi", "agir_kusur"):
        return "k_far"
    if re.search(r"\bkislik lastik|\bkis lastig", m) and re.search(r"aralik|ocak|subat|mart|degil|yok", m):
        return "k_kis_lastigi"
    # Modelin karıştırdığı üç kesin durum kuralla düzeltilir.
    if not (_disi(t.ham_niyet) and t.guven >= 0.8 and "muayene" not in m and not yalin(metin)) and re.search(r"\bne kadar\W*$", m) and (v.arac or "muayene" in m) and not re.search(r"sur|zaman|once|sonra|gec|erken|egzoz|emisyon", m):
        return "ucret"
    if t.niyet in ("ruhsat_kayip", "k_ehliyet") and "ehliyet" in m and "ruhsat" not in m and (t.niyet == "ruhsat_kayip" or re.search(r"kayb|kayip|calin", m)):
        return "konu_disi"
    if t.niyet == "k_mtv" and re.search(r"taksite bol|taksitlendir|yapilandir", m):
        return "k_borc_taksit"
    if t.niyet == "k_borc_taksit" and not re.search(r"borc|vergi|mtv|yapilandir|belge", m):
        return "k_taksit"
    if t.niyet == "k_agirla_surus" and re.search(r"muayeneden gec|gecebilir|gecer mi", m):
        return "k_agir_gecer"
    if t.niyet == "k_elektrikli_parca" and "telefon" in m:
        return "konu_disi"
    if t.niyet == "elektrikli" and not re.search(r"elektri|hibrit|hybrid|tesla|togg|sarj|batarya|\bev\b", m):
        if not (v.arac and yalin(metin)):
            return "konu_disi"
        return onceki if onceki in ARACLI and kelime <= 5 else "ucret"
    if onceki == "randevu_al" and (v.tarih or v.saat) and t.niyet == "calisma_saati" and not re.search(r"acik|kapali|calis", m):
        return "randevu_al"
    if onceki and kelime <= 5:
        devam = ((v.arac or v.elektrikli) and onceki in ARACLI) or (v.il and onceki in YERLI) or (v.ay_sayisi and onceki == "gecikme") \
            or ((v.tarih or v.saat) and onceki == "randevu_al")
        # Kullanıcı açıkça başka bir konu söylediyse model kazanır.
        zayif = _disi(t.niyet) or kelime <= 2 or m.startswith("peki") or (onceki == "gecikme" and v.ay_sayisi)
        acik_konu = t.niyet == "istasyon" and re.search(r"istasyon|adres|nere", m)
        # "arabamda ceset var" önceki sorunun cevabı değildir; yalnız araç, yer veya tarih söyleyen mesaj devam sayılır.
        if devam and zayif and not acik_konu and (yalin(metin) or (not _disi(t.niyet) and (kelime > 2 or m.startswith("peki")))):
            return onceki
    if _disi(t.niyet) and kelime <= 3 and yalin(metin):
        if v.il:
            return "istasyon"
        if v.arac and _disi(t.ham_niyet):
            return "ucret"
    return t.niyet


_AYIR = re.compile(r"[?\n;]+|\s+(?:ve|bir de|birde|ayrıca|ayrica|hem de)\s+", re.I)
_AYRI_TUT = [{"ucret", "gecikme"}, {"gecikme", "odeme"}, {"ucret", "odeme"}, {"selam", "tesekkur"}]  # Bunlar tek sorunun iki yarısıdır.


def _iki_soru(metin: str, d: Durum, tahminci: Callable[[str], Tahmin], bugun: date) -> Cevap | None:
    """"Ücret ne kadar ve hangi belgeler lazım" gibi iki ayrı soruyu ayrı ayrı cevaplar."""
    parca = [p.strip(" ,.") for p in _AYIR.split(metin) if p.strip(" ,.")]
    if not 2 <= len(parca) <= 3 or any(len(p.split()) < 2 for p in parca):
        return None
    cevaplar: dict[str, Cevap] = {}
    for p in parca:
        t = tahminci(p)
        c = cevapla(p, d, t, bugun)
        konu = c.kart or c.niyet
        if konu not in BASLIK or t.guven < 0.6:
            return None
        cevaplar.setdefault(konu, c)
        d = c.durum
    ust = {k: set(KARTLAR[k].ust) if k in KARTLAR else set() for k in cevaplar}
    if len(cevaplar) != 2 or set(cevaplar) in _AYRI_TUT or any(a in ust[b] for a in cevaplar for b in cevaplar):
        return None
    ilk, ikinci = cevaplar.values()
    metinler = [satir for k, c in cevaplar.items() for satir in (f"{BASLIK[k]}: {c.metin[0]}", *c.metin[1:2])]
    return ikinci.model_copy(update={"metin": metinler, "dugmeler": (ilk.dugmeler[:2] + ikinci.dugmeler[:2]), "konu": "+".join(cevaplar), "kaynak": ilk.kaynak or ikinci.kaynak})


def cevapla(metin: str, d: Durum, tahmin: Tahmin | None, bugun: date, tahminci: Callable[[str], Tahmin] | None = None) -> Cevap:
    d = d.model_copy().temizle()
    if g := _guvenlik(ascii_yap(metin)):
        return Cevap(metin=g[0], dugmeler=g[1], niyet="konu_disi", konu="guvenlik", durum=d)
    if not metin.startswith("#"):
        if yabanci_dil(metin):
            return _yan("y_dil", d)
        if tahminci and (iki := _iki_soru(metin, d, tahminci, bugun)):
            return iki
    v = cikar(metin, bugun)
    if metin.startswith("#") and metin[1:] in BASLIK:
        niyet = metin[1:]
        v = Varliklar()
    else:
        niyet = _niyet_sec(metin, v, d, tahmin)
    if niyet in YAN:
        return _yan(niyet, d)
    kart = niyet if niyet in KARTLAR else None
    if kart and v.arac == "motosiklet" and not re.search(r"mot(o|or)siklet|motorlu bisiklet|scooter|moped", ascii_yap(metin)) and kart != "k_motosiklet":
        v.arac = None  # "motor yağ kaçırıyor" cümlesindeki motor, motosiklet değildir.
    if niyet != "konu_disi":
        if v.arac:
            d.elektrikli = v.elektrikli or (d.elektrikli and v.arac == d.arac)
            d.arac = v.arac
        elif v.elektrikli:
            d.elektrikli, d.arac = True, d.arac or "otomobil"
        # "Akhisar" sonrası "Manisa için randevu" seçili istasyonu unutturmaz.
        if v.il and not (v.il == d.il and not v.istasyon_id and niyet == "randevu_al"):
            d.il, d.istasyon_id = v.il, v.istasyon_id
        if v.tarih:
            d.tarih = v.tarih
        # "3 ay var, erken yaptırsam" bir gecikme değildir.
        d.gecikme_ay = v.ay_sayisi if niyet == "gecikme" and v.ay_sayisi else (d.gecikme_ay if niyet in ("gecikme", "ucret") else None)
    # 31 Aralık'ta sorulan ücret de ertesi günün muayenesi için sorulur.
    ucret_gunu = max(d.tarih or bugun, randevu.ilk_acik_gun(bugun if bugun.month < 12 or bugun.day < 31 else date(bugun.year + 1, 1, 1)))
    if niyet == "ucret":
        m, b, k = _ucret(d, ucret_gunu)
    elif niyet == "gecikme":
        m, b, k = _gecikme(d, ucret_gunu)
    elif niyet == "belgeler":
        m, b, k = _belgeler(d)
    elif niyet == "sure":
        m, b, k = _sure(d)
    elif niyet == "periyot":
        m, b, k = _periyot(d)
    elif niyet == "egzoz":
        m, b, k = _egzoz(d, ucret_gunu)
    elif niyet == "istasyon":
        m, b, k = _istasyon(d)
    elif niyet == "randevu_al":
        m, b, k = _randevu(d, v, bugun)
    elif kart:
        # Düğmeyle veya "peki kamyonda?" gibi bir devam sorusuyla gelindiyse bütün durumlar listelenir.
        devam = tahmin is None or tahmin.niyet != kart
        m = kart_cevabi(kart, "" if devam else metin, d.arac)
        b, k = [], KARTLAR[kart].kaynak
        if KARTLAR[kart].satirlar:
            b = [Dugme(etiket="Kalırsam ne olur?", mesaj="#tekrar"), Dugme(etiket="Kusur türleri", mesaj="#kusur")]
    elif niyet in SABIT:
        m, b, k = SABIT[niyet]
    else:
        m, b, k = _anlamadim(tahmin)
    if niyet in BASLIK:
        d.son_niyet = niyet
    kaynak = KAYNAK[k] if k else KUSUR_KAYNAK if kart and "kusur" in KARTLAR[kart].ust else None
    return Cevap(metin=m, dugmeler=b, kaynak=kaynak, niyet=KARTLAR[kart].ust[0] if kart else niyet, kart=kart, durum=d)
