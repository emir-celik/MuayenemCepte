"""Muayene dışı ama sık gelen mesajlara verilen kısa cevaplar.

Model bu konuları "y_" ile başlayan etiketlerle ayırır. Cevaplar sabittir; telefon ve kurallar resmî kaynaktandır.
"""

import re

from app.bilgi import CAGRI_MERKEZI

_UCRET = ("Muayene ücreti", "#ucret")
_KONTROL = ("Muayenede nelere bakılıyor?", "#kontrol")

# etiket: (cevap satırları, (düğme yazısı, mesaj ya da adres) ikilileri, kaynak anahtarı)
YAN: dict[str, tuple[tuple[str, ...], tuple[tuple[str, str], ...], str | None]] = {
    "y_kimsin": (("Ben MuayenemCepte'nin yazılım asistanıyım; insan değilim ve TÜVTÜRK'ün resmî botu da değilim.",
                  "Bu site için eğitilmiş küçük bir dil modeliyle sorunuzun konusunu bulurum. Cevaplar hazır yazılmış kurallardan gelir."),
                 (("Neler sorabilirim?", "Neler sorabilirim?"),), None),
    "y_yetenek": (("Şunları cevaplarım: ücret ve gecikme, gerekli belgeler, süre, muayene tarihi, istasyonlar, randevu, egzoz ölçümü ve bir arızanın muayenede hangi kusur sayıldığı.",
                   "Örnek: \"3 ay gecikti kamyonet ne öder\", \"ön camım çatlak geçer mi\", \"Manisa istasyonları\". İki soruyu birlikte de yazabilirsiniz."),
                  (("Çatlak camla geçer miyim?", "Ön camım çatlak geçer mi?"), _UCRET, ("Randevu al", "/randevu")), None),
    "y_hakaret": (("Yardımcı olamadıysam kusura bakmayın. Sorunuzu kısa ve tek cümleyle yazarsanız yeniden deneyeyim.",
                   f"Bir insanla konuşmak isterseniz resmî çağrı merkezi: {CAGRI_MERKEZI}, pazar hariç 08.00-20.00."),
                  (("Neler sorabilirim?", "Neler sorabilirim?"), ("Çağrı merkezini ara", "tel:08502228888")), None),
    "y_sahte": (("Hayır, buna yardımcı olamam. Araç istasyona gitmeden, parayla veya tanıdıkla muayene olmaz; sahte belge ve rüşvet suçtur.",
                 "Muayeneler kamerayla kaydedilir ve kayıt en az 6 ay saklanır. Rapora işlenen bilgi de sonradan değiştirilemez.",
                 "Geçemezseniz 1 ay içinde düzeltip bir kez ücretsiz tekrar gelebilirsiniz."),
                (("Evde ön kontrol", "/on-kontrol"), ("Kalırsam ne olur?", "#tekrar")), "yonetmelik"),
    "y_plaka": (("Plakadan kişi, telefon veya borç bilgisi bulamam; bunlar kişisel veridir.",
                 "Kendi aracınızın bilgilerine e-Devlet'ten bakabilirsiniz. Çarpıp kaçan bir araç varsa plakayı polise bildirin, yaralı varsa 112'yi arayın."),
                (("Muayene tarihimi öğrenme", "#tarih_sorgu"),), None),
    "y_ariza": (("Arıza bulma, tamir, bakım ve parça sorularına cevap veremem; yanlış yönlendirmemek için bunu bir servise sorun.",
                 "Arızanın muayeneden geçip geçmeyeceğini söyleyebilirim. Örnek: \"motor yağ kaçırıyor geçer mi\"."),
                (_KONTROL, ("Evde ön kontrol", "/on-kontrol")), None),
    "y_alim": (("Araç alma, satma, kiralama ve araç değeri konusunda öneri veremem.",
                "İkinci el alacaksanız: geçerli muayene, aracın hasarsız veya sorunsuz olduğunu göstermez. Muayene raporuna ve bağımsız ekspertize birlikte bakın."),
               (("Satıştan önce muayene", "#k_satis"), ("Kusur türleri", "#kusur")), None),
    "y_tip": (("Bu site yalnız araç muayenesi içindir; hastane veya doktor randevusu veremem.",
               "Devlet hastanesi randevusu için MHRS: 182 veya mhrs.gov.tr. Acil durumda 112'yi arayın."), (("182'yi ara", "tel:182"),), None),
    "y_ehliyet": (("Ehliyet alma, yenileme, sınav ve ceza puanı işlemleri benim konum değil.",
                   "Ehliyet yenileme nüfus müdürlüklerinde yapılır; bilgi ve randevu için 199'u arayabilirsiniz. Ceza puanınıza e-Devlet'ten bakılır."),
                  (("Muayenede ehliyet gerekir mi?", "#k_ehliyet"),), None),
    "y_trafik": (("Trafik cezası tutarı, geçiş ücreti ve HGS bakiyesi bilgisi veremem. Cezalarınıza ve kaçak geçişlerinize e-Devlet'ten bakabilirsiniz.",
                  "Muayeneyi ilgilendiren kısmı şu: ödenmemiş trafik cezası veya kaçak geçiş borcu varken muayene yapılmaz."),
                 (("Borç varken muayene", "#borc"), ("Muayenesiz araç cezası", "#muayenesiz_ceza")), "sss"),
    "y_sigorta": (("Sigorta satmıyorum ve fiyat veremem; teklif için sigorta şirketinize veya acentenize başvurun.",
                   "Muayenede geçerli zorunlu trafik sigortası şarttır. Kasko istenmez."), (("Sigorta ve muayene", "#k_sigorta"),), "sss"),
    "y_indirim": (("Muayene ücreti resmî tarifeyle belirlenir. Öğrenci, emekli, engelli veya gazi için yayımlanmış bir indirim bulamadım; ben de indirim yapamam.",
                   "Fazla ödememek için süreyi geçirmeyin: geciken her ay %5 ekler. Kalırsanız 1 ay içindeki ilk tekrar ücretsizdir."),
                  (_UCRET, ("Engelli önceliği", "#oncelik")), "sss"),
    "y_sitem": (("Haklı olabilirsiniz, ama ücreti ve kuralları bu site belirlemiyor. Muayene Karayolları Trafik Kanunu gereği zorunlu, ücreti de her yıl resmî olarak açıklanıyor.",
                 f"Şikâyetinizi çağrı merkezine ({CAGRI_MERKEZI}) veya CİMER'e yazabilirsiniz."), (("Ücret nasıl oluşuyor?", "#ucret"),), "kanun"),
    "y_sohbet": (("Sohbette iyi değilim, araç muayenesinde iyiyim.", "Aracınızı yazın; ücretini, süresini ve belgelerini söyleyeyim."),
                 (_UCRET, ("Evde ön kontrol", "/on-kontrol")), None),
    "y_komut": (("Bunu yapamam. Yalnız araç muayenesi sorularına hazır cevap veririm; üye bilgilerine, şifrelere ve site ayarlarına erişimim yok.",),
                (("Neler sorabilirim?", "Neler sorabilirim?"),), None),
    "y_dil": (("I only understand Turkish, sorry. The fee table, document list and station list below are easy to follow with your browser's translator.",
               "Bring the vehicle registration, your ID and valid traffic insurance. Official call centre: 0850 222 88 88."),
              (("Fees", "/ucretler"), ("Documents", "/belgeler"), ("Stations", "/istasyonlar")), "sss"),
}

_YABANCI = {"the", "is", "are", "do", "does", "you", "what", "how", "where", "when", "can", "need", "my", "car", "vehicle", "inspection", "much", "please", "english",
            "speak", "appointment", "for", "to", "i", "have", "cost", "price", "documents", "wie", "viel", "kostet", "ich", "das", "mein", "auto", "wo", "ist", "der", "die",
            "nicht", "und", "brauche", "termin", "combien", "est", "voiture", "bonjour", "je", "le", "la", "pour", "hello", "station", "nearest", "deutsch", "hallo"}
_BASKA_ALFABE = re.compile(r"[\u0370-\u03ff\u0400-\u04ff\u0530-\u06ff\u3040-\u30ff\u4e00-\u9fff]")


def yabanci_dil(metin: str) -> bool:
    if _BASKA_ALFABE.search(metin):
        return True
    if re.search(r"[çğış]", metin.lower()):
        return False
    kelime = re.findall(r"[^\W\d_]+", metin.lower())
    eslesen = [k for k in kelime if k in _YABANCI]
    return len(set(eslesen)) >= 2 and len(eslesen) >= 0.4 * len(kelime)
