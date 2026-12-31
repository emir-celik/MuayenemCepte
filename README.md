# MuayenemCepte

Türkiye'deki araç muayenesi için ücret hesabı, belge listesi, konuma en yakın istasyon, üyelikli randevu, araç takibi, istasyon çalışanları için yetkili paneli ve kendi eğitilen Türkçe asistan. Bağımsız bir demo projedir. TÜVTÜRK veya bir kamu kurumuyla bağlantısı yoktur ve gerçek randevu almaz.

Ücretli model, API veya servis kullanmaz. Asistan işlemcide çalışır; bu bilgisayarda bir soru yaklaşık 6 ms sürdü.

## Çalıştırma

Gerekenler: [uv](https://docs.astral.sh/uv/), Docker ve Git LFS.

```powershell
docker compose up -d --wait
uv sync
uv run uvicorn app.main:app --port 8000
```

Site: http://127.0.0.1:8000. Test: `uv run pytest` (ayrı `muayene_test` veritabanını kullanır).

Test dosyalarını aynı anda çalıştırmak için her birine ayrı veritabanı verin: `TEST_DB=muayene_test_2`.

## Yetkili paneli

Adres: `/yetkili`. İlk yöneticiyi siz eklersiniz, diğer çalışanları yönetici panelden ekler:

```powershell
uv run python -m app.yetkili kullanici.adi "Ad Soyad"
```

- Yönetici, başka bir yöneticinin şifresini panelden değiştiremez. Unutulan yönetici şifresi yukarıdaki komutla, aynı kullanıcı adı yazılarak yenilenir.
- Çalışanlar üye giriş sayfasından da kullanıcı adıyla girebilir.
- **Yönetici** bütün istasyonları görür, çalışan ekler, giriş kapatır. **Görevli** ve **denetçi** yalnız kendi istasyonunu görür.
- Panel; geleni, gelmeyeni, sonucu, kalma nedenini, aracı denetleyeni ve alınan ücreti gösterir. Ücreti sunucu hesaplar, her işlem kişi ve saatle kaydedilir.
- Örnek çalışan ve randevular: `uv run python -m app.ornek_veri`. Silmek için sonuna `--sil` yazın. Şifreler, depoya girmeyen `yerel-hesaplar.txt` dosyasına yazılır.

## Asistan nasıl çalışır?

1. BERTurk tabanlı model, sorunun 120 konudan hangisi olduğunu veya konu dışı kaldığını bulur.
2. `app/varliklar.py` araç, il, tarih, saat ve gecikme süresini kurallarla çıkarır.
3. `app/asistan.py` cevabı `app/bilgi.py` içindeki kaynaklı bilgilerden kurar. Model metin veya fiyat üretmez.
4. "Farım yanmıyor geçer mi", "kasko şart mı" gibi belirli sorulara `app/kartlar.py` ilk cümlede net cevap verir. Kusurun hafif mi ağır mı olduğu elle yazılmaz; madde numarası ve araç türüyle Bakanlığın tablosundan (`data/kusurlar.json`, 794 madde, 1 Haziran 2026) okunur.

Modelin karıştırdığı durumlar `_niyet_sec` içinde kuralla düzeltilir. "Arabamda ceset var" gibi mesajlar ücret cevabı almaz; acil durum ve kaza mesajları 112'ye yönlendirilir (`_guvenlik`).

## Ölçüm

Siteye konan int8 ONNX dosyasıyla, kurallar olmadan ölçüldü (`model/rapor.json`):

| Sınav | Cümle | Doğru konu | Yanlış cevap | Konu dışını yakalama |
| --- | --- | --- | --- | --- |
| Günlük dille yazılmış sorular | 119 | %98,1 | %1,9 | %85,7 (14 cümlede 12) |
| TÜVTÜRK soru-cevap başlıkları | 40 | %92,5 | %7,5 | - |
| MASSIVE, konu dışı | 400 | - | - | %98,2 |
| Araç kelimesi geçen saçma cümleler | 30 | - | - | %96,7 |
| Muayeneyle ilgisiz araç soruları (WebFAQ) | 250 | - | - | %100 |

Bu iki eski sınav genel konularla etiketli; o konunun altındaki belirli cevap da doğru sayıldı.

Cevabın kendisi de ölçüldü (`egitim/sinav_net.py`, kurallarla birlikte). "Net": ilk cümle soruyu doğrudan yanıtlıyor.

| Sınav | Soru | Önceki sürüm | Bu sürüm |
| --- | --- | --- | --- |
| Yeni belirli sorular | 120 | %15,8 net | %99,2 net |
| WebFAQ'daki gerçek muayene soruları | 16 | %50 net | %93,8 net |
| Cevaplanmaması gereken araç soruları | 20 | 4 yanlış cevap | 2 yanlış cevap |

Bu soruları, eğitim örneklerini yazan kişi yazdı ve sonuçlara bakılıp birkaç kez düzeltme yapıldı; %99,2 iyimser bir sayıdır. Sınavdakilere çok benzeyen örnekler eğitimden çıkarıldı.

Sınırlar: Eğitim ve günlük dil sınavını aynı kişi yazdı, gerçek kullanıcı sorusu yok. Sonuç gerçek kullanımda daha düşük olabilir. Sınav, eğitim sırasında dört kez çalıştırıldı; model ve eşik seçimi ayrı geliştirme kümesiyle yapıldı. Bu sürümde sınav hatalarına bakılarak resmî dilli eğitim örnekleri ve birkaç kural da eklendi. Sınavdaki "ehliyetimi kaybettim" hatası için kural var.

Yeniden eğitmek için (NVIDIA ekran kartı gerekir):

```powershell
uv sync --group egitim
uv run python -m egitim.egit
```

## Bilgiler ve güncelleme

- Ücretler: `data/ucretler.json`. **2027 tutarları resmî liste değildir**, %27,83 yeniden değerleme oranıyla hesaplandı. Resmî liste çıkınca tutarları yazıp `kesin` değerini `true` yapın.
- Dinî bayramlar yalnız 2027 için girildi: `app/randevu.py`.
- 220 istasyon ve 7 motosiklet istasyonu: `data/istasyonlar.json`, kontrol 31.12.2026. Konumlar TÜVTÜRK istasyon sayfalarındandır, OpenStreetMap ile karşılaştırıldı. Kırklareli Merkez ve Köseköy konumu OpenStreetMap'ten alındı; İskenderun yalnız ilçe merkezi olarak yaklaşıktır.
- 973 ilçe ve merkez konumları: `data/ilceler.json`, OpenStreetMap'ten alındı. İstasyonun ilçesi harita sınırına göre yazıldı; Kırıkhan adresine göre düzeltildi. İstasyonu olmayan ilçede, ilçe merkezine en yakın 3 istasyon gösterilir.
- En yakın istasyon tarayıcıda hesaplanır, kuş uçuşudur; konum sunucuya gitmez. Tarayıcı yalnız kaba konum verirse (1 km'den kötü, örneğin Opera) çevredeki 12 ilçe sorulur ve seçilen ilçenin merkezi kullanılır. Tarayıcılar konumu yalnız HTTPS'te ve localhost'ta verir.
- "Yaklaşık süre" değerleri basın ve sigorta sitelerinden derlendi, resmî değildir.

## Yayına almadan önce

Varsayılan veritabanı şifresi yalnız yerel kullanım içindir; `DATABASE_URL` tanımlayın. Hız sınırı tek sunucu belleğinde tutulur; ters vekil arkasında gerçek istemci adresini iletin. Randevular istasyon takvimine bağlı değildir ve istasyona iletilmez. Siteyi başkaları görecekse `DEMO_UYARI=1` tanımlayın; sayfa altında ve randevu onayında bunu yazar. E-posta servisi olmadığı için adres doğrulama ve şifre sıfırlama yoktur. Site HTTPS arkasında çalışmalı; çerez ancak o zaman `Secure` olur.

## Görseller

`static/gorsel/` içindeki 3B görseller bu proje için Blender 5.3 ile üretildi, dışarıdan görsel alınmadı:

```powershell
blender -b --factory-startup -P gorsel/uret.py
uv run --no-project --with pillow --with numpy python gorsel/kenar.py static/gorsel/arac-otomobil.webp
```

`kenar.py` yalnız yeni üretilen dosyalara bir kez uygulanır.

## Lisans ve atıf

- İlçe adları ve merkezleri, iki istasyonun konumu: © [OpenStreetMap katkıcıları](https://www.openstreetmap.org/copyright), ODbL.
- Konu dışı cümleler: [Amazon MASSIVE](https://github.com/alexa/massive) ve [turkish-ev-charging-intents](https://huggingface.co/datasets/FoodSecuriry/turkish-ev-charging-intents), CC BY 4.0. Örnek seçildi, etiketler değiştirildi.
- Temel model: [BERTurk](https://huggingface.co/dbmdz/bert-base-turkish-cased), MIT.
- Muayeneyle ilgisiz araç soruları: [WebFAQ](https://huggingface.co/datasets/PaDaS-Lab/webfaq), Türkçe bölüm, CC BY 4.0. Süzüldü, örnek seçildi ve "konu dışı" diye etiketlendi (`egitim/arac_disi_hazirla.py`).
- Kusurlar tablosu: [Ulaştırma ve Altyapı Bakanlığı](https://uhdgm.uab.gov.tr/sayfalar/arac-muayene/), 1 Haziran 2026'dan itibaren geçerli.
- Yazı tipi: Overpass, SIL OFL (`static/font/OFL.txt`).
