"""Sorular sayfası. Her soru: başlık, tek cümlelik cevap, ayrıntı maddeleri."""

from app.bilgi import CAGRI_MERKEZI, CEZA_34A_2026, para

SORULAR = [
    ("randevu", "Randevu", "takvim", [
        ("Randevu almadan önce", [
            ("Süresi dolmadan muayene olabilir miyim?", "Evet, istediğiniz zaman olabilirsiniz.", ["Yeni süre, muayene olduğunuz günden başlar.", "Eski süreden kalan günler yeni süreye eklenmez."]),
            ("Başka bir ilde muayene olabilir miyim?", "Evet, oturduğunuz ilden başka bir ilin istasyonunu da seçebilirsiniz.", ["Kamyon, otobüs veya motosiklet götürecekseniz istasyonun kabul ettiğini önceden sorun."]),
            ("İstasyonlar hafta sonu açık mı?", "Cumartesi genelde açık, pazar kapalı.", ["Yayımlanan genel saatler 08.30-17.30.", f"Saatler istasyona göre değişebilir. Bilgi: {CAGRI_MERKEZI}."])]),
        ("Randevu aldıktan sonra", [
            ("Randevumu değiştirebilir miyim?", "Evet, Hesabım sayfasından gününü ve saatini değiştirebilir veya iptal edebilirsiniz.", []),
            ("Randevuya geç kalırsam ne olur?", "Bunun için yayımlanmış resmî bir süre bulamadık.", ["15-20 dakika erken gidin.", "Gecikecekseniz istasyonu arayın."]),
            ("Siteyi telefona nasıl eklerim?", "Tarayıcının menüsünden “Ana ekrana ekle” seçeneğine basın.", ["iPhone'da Safari'yi açın, Paylaş düğmesine basın, sonra “Ana Ekrana Ekle”yi seçin."]),
            ("Engelli araçlarına öncelik var mı?", "Evet, en fazla 7 gün içinde randevu önceliği tanınır.", ["Muayene ücreti yine alınır."])])]),
    ("belge", "Belgeler ve borç", "belge", [
        ("Belgeler", [
            ("Ruhsatımı kaybettim, ne yapmalıyım?", "Önce notere gidin.", ["Muayeneniz geçerliyse noter doğrudan yeni ruhsat verir.", "Muayeneniz bitmişse noterden Araç Tescil Özet Raporu alın ve onunla muayeneye gidin."]),
            ("Araç sahibinin gelmesi şart mı?", "Hayır, aracı başka biri de götürebilir.", ["Götüren kişi kendi kimliğini yanına almalı.", "Birden fazla araç veya şirket aracı için yetki yazısı istenebilir."]),
            ("LPG'li araçta ek belge gerekir mi?", "Sızdırmazlık raporu artık istenmiyor.", ["Tankın üzerindeki etiket okunmalı.", "LPG yeni takıldıysa montaj belgesi ve onaylı proje gerekir."])]),
        ("Borç ve sigorta", [
            ("Borcum varsa muayene olur mu?", "Hayır, önce borcu ödemeniz veya taksitlendirmeniz gerekir.", ["Vergi, trafik cezası ve kaçak geçiş cezası borcuna bakılır.", "Ocak ve temmuzda o dönemin vergisi ayın son gününe kadar borç sayılmaz."]),
            ("Borcumu taksitlendirirsem muayene olur mu?", "Evet, taksitleri aksatmadıkça muayene olabilirsiniz.", ["MTV, trafik cezası ve geçiş borcu için yeni taksit başvurusu 5 Şubat 2027'ye kadar.", "Başvuru gib.gov.tr, e-Devlet veya vergi dairesinden yapılır; vergi dairesi muayene izin belgesi verir.", "Aracı satacaksanız borcun tamamını ödemeniz gerekir. Dayanak: 3 Aralık 2026 tarihli Resmî Gazete."]),
            ("Trafik sigortası şart mı?", "Evet, geçerli trafik sigortası olmadan muayene yapılmaz.", ["Kasko, resmî belge listesinde yer almıyor."])])]),
    ("ucret", "Ücret ve ödeme", "para", [
        ("Ödeme", [
            ("Nasıl ödeme yapılır?", "Ücret istasyonda nakit veya kartla ödenir.", ["Taksit ve internetten ödeme yok.", "Yerli bankaların Visa, Mastercard ve TROY kartları geçer.", "Kartla ödemede hizmet bedeli eklenir. Başkasının kartı kullanılamaz."]),
            ("Tekrar muayene için yeniden para öder miyim?", "1 ay içindeki ilk tekrar ücretsizdir.", ["1 ay geçerse veya ikinci kez kalırsanız ücreti yeniden ödersiniz."])]),
        ("Gecikme ve ceza", [
            ("Muayenem gecikti, ne kadar fazla öderim?", "Her ay için muayene ücretinin %5'i eklenir.", ["Bir gün bile geçse o ay tam sayılır."]),
            ("Muayenesiz araç kullanmanın cezası nedir?", f"2026'da {para(CEZA_34A_2026)} olarak yayımlandı.", ["2027 tutarını doğrulayamadık, artması beklenir.", "Ceza araç sahibine yazılır.", "Araç trafikten men edilir. Muayeneye götürmeniz için süreli izin verilir."]),
            ("Muayeneye giderken polis ceza yazar mı?", "Süreniz bittiyse yazabilir.", ["Kanunda istasyona gidiş için istisna bulamadık.", "Randevuyu süreniz bitmeden alın veya aracı çekiciyle götürün."]),
            ("Kullanmadığım araç için de öder miyim?", "Ceza ödemezsiniz, ama gecikme ücreti işler.", ["Ceza, araç trafiğe çıkınca kesilir.", "Geciken her ay için muayenede %5 fazla ödersiniz."]),
            ("Aracım trafikten çekilmişti, gecikme öder miyim?", "Aracın çekme belgeli olduğu dönem için gecikme eklenmez.", ["Çekme belgesinin tarihlerini gösteren belgeyi yanınızda götürün.", "Çekme öncesi ve sonrasında geciken aylar yine sayılır."])])]),
    ("arac", "Araç ve kontrol", "kontrol", [
        ("Muayenede bakılanlar", [
            ("Nelere bakılıyor?", "Fren, direksiyon, far, lastik, süspansiyon ve şasi kontrol edilir.", ["Ruhsattaki bilgilerle araç karşılaştırılır.", "Aynı akstaki iki lastik aynı olmalı.", "Yaz veya kış lastiği kontrolü yapılmaz."]),
            ("Hangi ekipmanlar gerekli?", "Stepne, yangın tüpü, ilk yardım seti ve üçgen reflektör bulundurun.", ["Motosiklette kask ve koruma gözlüğü gerekir."])]),
        ("Özel durumlar", [
            ("Cam filmi sorun olur mu?", "Cam filmi hafif kusurdur, tek başına muayeneden bırakmaz.", ["Trafik denetimindeki kurallar ayrıdır."]),
            ("Araçta değişiklik yaptırdım, ne gerekir?", "Teknik değişiklikte onaylı proje ve tadilat sonrası muayene gerekir.", ["Ardından notere gidip ruhsata işletirsiniz.", "Renk değiştiyse rengin yazdığı faturayı getirin."]),
            ("Gezici istasyon nedir?", "Sabit istasyona uzak yerlere belli günlerde giden muayene aracıdır.", ["77 ilde hizmet verir ve yalnız randevuyla çalışır.", "Otomobil, traktör ve motosiklet için uygundur. Havalı frenli araçlar sabit istasyona gider.", f"Günü ve yeri öğrenmek için: {CAGRI_MERKEZI}."]),
            ("Motosikletimi nereye götürmeliyim?", "Motosiklete özel istasyonlar Ankara, Antalya, İstanbul, İzmir ve Muğla'da var.", ["Adresleri İstasyonlar sayfasında bulabilirsiniz.", "Başka istasyona gidecekseniz motosiklet kabul ettiğini önceden sorun.", "Kaskınızı götürün, fren denemesi sürüşle yapılır."]),
            ("Bisiklet ve elektrikli skuter muayeneye girer mi?", "Hayır, muayene motorlu araçlar içindir.", ["50 cc'ye kadar motorlu bisiklet muayeneye girer.", "Forklift ve kepçe gibi iş makineleri, tescilini yapan odada muayene edilir."]),
            ("Muayenede araca zarar gelirse kim öder?", "İstasyonu işleten firma sorumludur.", ["Hasarı ayrılmadan görevliye gösterin ve tutanak isteyin.", "Kamera kayıtları en az 6 ay saklanır."]),
            ("Elektrikli araçlar da girer mi?", "Evet. Egzoz ölçümü dışında kontroller aynıdır.", ["Elektrikli ve hibrit araçlar egzoz ölçümünden muaftır."])])]),
    ("sonuc", "Sonuç ve tekrar", "sonuc", [
        ("Sonucu anlama", [
            ("Hafif kusur ne demek?", "Muayeneyi geçtiniz, ama küçük bir eksik var.", ["Eksiği yine de giderin."]),
            ("Ağır kusur ne demek?", "Muayeneyi geçemediniz.", ["1 ay içinde düzeltip tekrar gelin.", "Örnek: geçerli egzoz ölçümünün olmaması."]),
            ("Emniyetsiz ne demek?", "Araç bu haliyle yolda sürülemez.", ["Tamir edilip tekrar muayene olmalı."])]),
        ("Muayeneden kalınca", [
            ("Aynı istasyona mı gitmeliyim?", "Hayır, araç türünüze bakan başka bir istasyon da olur.", ["Egzoz ölçümünün ücretsiz tekrarı ise aynı istasyonda yapılır."]),
            ("Tekrarda her şeye yeniden bakılır mı?", "Raporunuzda yazan kusurların giderilip giderilmediğine bakılır.", ["Raporu yanınızda götürün."]),
            ("Sonuca itiraz edebilir miyim?", f"Çağrı merkezini arayın: {CAGRI_MERKEZI}.", ["Pazar hariç 08.00-20.00 arası açık."])])]),
]
