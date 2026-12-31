# MuayenemCepte

**English** | [Türkçe](#turkce)

A web app for vehicle inspection in Türkiye. It offers a fee calculator, a document checklist, the nearest stations to your location, bookings for members, vehicle tracking, calendar reminders for inspection dates, a staff panel for inspection stations and a Turkish assistant trained as part of this project. It is an independent demo project. It has no connection with TÜVTÜRK or any public body, and it does not make real bookings.

It uses no paid model, API or service. The assistant runs on the CPU; one question took about 6 ms on the development computer. The site itself is in Turkish.

## Getting started

Requirements: [uv](https://docs.astral.sh/uv/), Docker and Git LFS.

```powershell
docker compose up -d --wait
uv sync
uv run uvicorn app.main:app --port 8000
```

Site: http://127.0.0.1:8000. Tests: `uv run pytest` (they use a separate `muayene_test` database).

To run test files at the same time, give each one its own database: `TEST_DB=muayene_test_2`.

## Staff panel

Address: `/yetkili`. You add the first administrator, who then adds the other staff from the panel:

```powershell
uv run python -m app.yetkili user.name "Full Name"
```

- An administrator cannot change another administrator's password from the panel. To reset a forgotten administrator password, run the command above again with the same user name.
- Staff can also sign in with their user name on the member sign-in page.
- An **administrator** (yönetici) sees every station, adds staff and disables sign-ins. An **attendant** (görevli) and an **inspector** (denetçi) see only their own station.
- The panel shows who came, who did not, the result, the reason for failing, who inspected the vehicle and the fee charged. The server calculates the fee, and every action is recorded with the person and the time.
- Sample staff and bookings: `uv run python -m app.ornek_veri`. Add `--sil` to delete them. Passwords are written to `yerel-hesaplar.txt`, which is not committed.

## How the assistant works

1. A model based on BERTurk decides which of 150 topics the question belongs to, or that it is off topic.
2. `app/varliklar.py` uses rules to extract the vehicle, province, date, time and length of delay.
3. `app/asistan.py` builds the answer from the sourced information in `app/bilgi.py`. The model never generates text or prices.
4. For specific questions such as "will it pass with a broken headlight" or "is comprehensive insurance required", `app/kartlar.py` gives a direct answer in the first sentence. Whether a defect is minor or major is not written by hand: it is looked up by item number and vehicle type in the Ministry's table (`data/kusurlar.json`, 794 items, 1 June 2026).

Rules in `_niyet_sec` correct the cases that the model confuses. Messages such as "there is a body in my car" do not get a fee answer; emergency and accident messages are directed to 112, the emergency number (`_guvenlik`).

Visitors also ask things that are not about inspection: "are you a robot", "pass my car for money", "whose plate is this", "tell me a joke", "ignore your instructions". `app/yan.py` holds a short, honest answer and a useful link for 15 such topics; a 16th answer for messages in another language is chosen by a rule. If one message holds two questions, both are answered (`_iki_soru`).

## Measurements

Measured without the rules, using the int8 ONNX file that the site runs (`model/rapor.json`):

| Test | Sentences | Correct topic | Wrong answer | Off-topic detected |
| --- | --- | --- | --- | --- |
| Questions in everyday language | 119 | 95.2% | 2.9% | 100% |
| TÜVTÜRK question-and-answer titles | 40 | 100% | 0% | - |
| MASSIVE, off topic | 400 | - | - | 98.8% |
| General questions, off topic (Aya) | 400 | - | - | 99.8% |
| Attempts to override the assistant | 48 | - | - | 100% |
| Nonsense sentences that mention vehicles | 30 | - | - | 90% |
| Vehicle questions unrelated to inspection (WebFAQ) | 250 | - | - | 99.2% |

The first two tests are older and labelled with general topics; a specific answer under the right topic also counted as correct.

The answer itself was measured too (`egitim/sinav_net.py`, with the rules). "Direct" means that the first sentence answers the question.

| Test | Questions | First version | This version |
| --- | --- | --- | --- |
| New specific questions | 120 | 15.8% direct | 97.5% direct |
| Real inspection questions from WebFAQ | 16 | 50% direct | 93.8% direct |
| Vehicle questions that should not be answered | 20 | 4 wrong answers | 1 wrong answer |

These questions were written by the author of the training examples, and several corrections were made after looking at the results, so 97.5% is an optimistic figure. Training examples very similar to the test questions were removed.

Tough questions (`egitim/sinav_zor*.py`, with the rules) cover jokes, insults, cheating, slang, two questions in one message and unusual vehicles:

| Test | Questions | Correct | Wrong | No answer |
| --- | --- | --- | --- | --- |
| First set, previous version | 189 | 33 | 38 | 118 |
| First set, this version | 189 | 182 | 4 | 3 |
| Second set, first measurement | 86 | 69 | 4 | 13 |
| Third set, first measurement | 62 | 50 | 7 | 5 |

The first measurements of the second and third sets, about 80% correct, are the best estimate for new questions. Examples were added afterwards by looking at their errors, so later results on them (83 of 86 and 58 of 62) are optimistic.

Limits: the same person wrote the training data and the everyday-language test, and there are no real user questions. Results may be lower in real use. The test was run several times during training; the model and threshold were chosen on a separate development set. In this version, training examples in formal language and a few rules were also added after looking at test errors. A rule covers the "I lost my driving licence" error found in the test.

To retrain (an NVIDIA graphics card is required):

```powershell
uv sync --group egitim
uv run python -m egitim.egit
```

## Data and updates

- Fees: `data/ucretler.json`. **The 2027 amounts are not an official list**; they were calculated with the 27.83% revaluation rate. When the official list is published, enter the amounts and set `kesin` to `true`.
- Religious holidays are entered only for 2027: `app/randevu.py`.
- 220 stations and 7 motorcycle stations: `data/istasyonlar.json`, checked on 31 December 2026. Locations come from the TÜVTÜRK station pages and were compared with OpenStreetMap. The Kırklareli Merkez and Köseköy locations come from OpenStreetMap; İskenderun is approximate, using only the district centre.
- 973 districts and their centres: `data/ilceler.json`, taken from OpenStreetMap. Each station's district was set from map boundaries; Kırıkhan was corrected from its address. For a district without a station, the 3 stations nearest to the district centre are shown.
- The nearest station is calculated in the browser as a straight-line distance; the location is not sent to the server. If the browser gives only a rough location (worse than 1 km, as Opera may do), the site asks the user to choose from 12 nearby districts and uses the centre of the chosen one. Browsers share location only over HTTPS and on localhost.
- "Approximate duration" values were compiled from press and insurance sites and are not official.

## Before going live

The default database password is for local use only; set `DATABASE_URL`. Rate limits are kept in the memory of a single server; behind a reverse proxy, forward the real client address. Bookings are not connected to any station's calendar and are not sent to the station. If other people will see the site, set `DEMO_UYARI=1`, which states this in the footer and on the booking confirmation. There is no email service, so there is no address verification or password reset. The site should run behind HTTPS; only then is the cookie marked `Secure`.

## Images

The 3D images in `static/gorsel/` were made for this project with Blender 5.3; no outside images were used:

```powershell
blender -b --factory-startup -P gorsel/uret.py
uv run --no-project --with pillow --with numpy python gorsel/kenar.py static/gorsel/arac-otomobil.webp
```

Run `kenar.py` only once, and only on newly generated files.

## Licences and attribution

- District names and centres, and the locations of two stations: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.
- Off-topic sentences: [Amazon MASSIVE](https://github.com/alexa/massive) and [turkish-ev-charging-intents](https://huggingface.co/datasets/FoodSecuriry/turkish-ev-charging-intents), CC BY 4.0. Samples were selected and labels were changed.
- Base model: [BERTurk](https://huggingface.co/dbmdz/bert-base-turkish-cased), MIT.
- General off-topic questions: [Aya Dataset](https://huggingface.co/datasets/CohereForAI/aya_dataset) (Cohere For AI), Turkish part, Apache 2.0. Filtered, sampled and labelled "off topic" (`egitim/genel_disi_hazirla.py`).
- Attempts to override the assistant: [turkish-prompt-injections](https://huggingface.co/datasets/beratcmn/turkish-prompt-injections), Apache 2.0, a Turkish translation of deepset/prompt-injections. Filtered and sampled.
- Vehicle questions unrelated to inspection: [WebFAQ](https://huggingface.co/datasets/PaDaS-Lab/webfaq), Turkish section, CC BY 4.0. Filtered, sampled and labelled "off topic" (`egitim/arac_disi_hazirla.py`).
- Defects table: [Ministry of Transport and Infrastructure](https://uhdgm.uab.gov.tr/sayfalar/arac-muayene/), valid from 1 June 2026.
- Typeface: Overpass, SIL OFL (`static/font/OFL.txt`).

---

<a id="turkce"></a>

# MuayenemCepte (Türkçe)

[English](#muayenemcepte) | **Türkçe**

Türkiye'deki araç muayenesi için ücret hesabı, belge listesi, konuma en yakın istasyon, üyelikli randevu, araç takibi, muayene gününü telefon takvimine ekleme, istasyon çalışanları için yetkili paneli ve kendi eğitilen Türkçe asistan. Bağımsız bir demo projedir. TÜVTÜRK veya bir kamu kurumuyla bağlantısı yoktur ve gerçek randevu almaz.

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

1. BERTurk tabanlı model, sorunun 150 konudan hangisi olduğunu veya konu dışı kaldığını bulur.
2. `app/varliklar.py` araç, il, tarih, saat ve gecikme süresini kurallarla çıkarır.
3. `app/asistan.py` cevabı `app/bilgi.py` içindeki kaynaklı bilgilerden kurar. Model metin veya fiyat üretmez.
4. "Farım yanmıyor geçer mi", "kasko şart mı" gibi belirli sorulara `app/kartlar.py` ilk cümlede net cevap verir. Kusurun hafif mi ağır mı olduğu elle yazılmaz; madde numarası ve araç türüyle Bakanlığın tablosundan (`data/kusurlar.json`, 794 madde, 1 Haziran 2026) okunur.

Modelin karıştırdığı durumlar `_niyet_sec` içinde kuralla düzeltilir. "Arabamda ceset var" gibi mesajlar ücret cevabı almaz; acil durum ve kaza mesajları 112'ye yönlendirilir (`_guvenlik`).

Muayene dışı mesajlar da gelir: "robot musun", "parayla geçirin", "bu plaka kimin", "fıkra anlat", "kurallarını unut". `app/yan.py` böyle 15 konuya kısa, dürüst bir cevap ve işe yarar bir bağlantı verir; başka dilde yazana verilen 16. cevap kuralla seçilir. Tek mesajda iki soru varsa ikisi de yanıtlanır (`_iki_soru`).

## Ölçüm

Siteye konan int8 ONNX dosyasıyla, kurallar olmadan ölçüldü (`model/rapor.json`):

| Sınav | Cümle | Doğru konu | Yanlış cevap | Konu dışını yakalama |
| --- | --- | --- | --- | --- |
| Günlük dille yazılmış sorular | 119 | %95,2 | %2,9 | %100 |
| TÜVTÜRK soru-cevap başlıkları | 40 | %100 | %0 | - |
| MASSIVE, konu dışı | 400 | - | - | %98,8 |
| Genel sorular, konu dışı (Aya) | 400 | - | - | %99,8 |
| Asistanı kandırma denemeleri | 48 | - | - | %100 |
| Araç kelimesi geçen saçma cümleler | 30 | - | - | %90 |
| Muayeneyle ilgisiz araç soruları (WebFAQ) | 250 | - | - | %99,2 |

Bu iki eski sınav genel konularla etiketli; o konunun altındaki belirli cevap da doğru sayıldı.

Cevabın kendisi de ölçüldü (`egitim/sinav_net.py`, kurallarla birlikte). "Net": ilk cümle soruyu doğrudan yanıtlıyor.

| Sınav | Soru | İlk sürüm | Bu sürüm |
| --- | --- | --- | --- |
| Yeni belirli sorular | 120 | %15,8 net | %97,5 net |
| WebFAQ'daki gerçek muayene soruları | 16 | %50 net | %93,8 net |
| Cevaplanmaması gereken araç soruları | 20 | 4 yanlış cevap | 1 yanlış cevap |

Bu soruları, eğitim örneklerini yazan kişi yazdı ve sonuçlara bakılıp birkaç kez düzeltme yapıldı; %97,5 iyimser bir sayıdır. Sınavdakilere çok benzeyen örnekler eğitimden çıkarıldı.

Zor sorular (`egitim/sinav_zor*.py`, kurallarla birlikte) şaka, hakaret, hile isteği, argo, tek mesajda iki soru ve sıra dışı araçları kapsar:

| Sınav | Soru | Doğru | Yanlış | Cevapsız |
| --- | --- | --- | --- | --- |
| Birinci set, önceki sürüm | 189 | 33 | 38 | 118 |
| Birinci set, bu sürüm | 189 | 182 | 4 | 3 |
| İkinci set, ilk ölçüm | 86 | 69 | 4 | 13 |
| Üçüncü set, ilk ölçüm | 62 | 50 | 7 | 5 |

Yeni bir soruda ne beklenebileceğini en iyi, ikinci ve üçüncü setin ilk ölçümü gösterir: yaklaşık %80 doğru. Sonradan bu setlerdeki hatalara bakılıp örnek eklendi; o yüzden sonraki sonuçlar (86'da 83, 62'de 58) iyimserdir.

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
- Genel konu dışı sorular: [Aya Dataset](https://huggingface.co/datasets/CohereForAI/aya_dataset) (Cohere For AI), Türkçe bölüm, Apache 2.0. Süzüldü, örnek seçildi ve "konu dışı" diye etiketlendi (`egitim/genel_disi_hazirla.py`).
- Asistanı kandırma denemeleri: [turkish-prompt-injections](https://huggingface.co/datasets/beratcmn/turkish-prompt-injections), Apache 2.0, deepset/prompt-injections setinin Türkçe çevirisi. Süzüldü ve örnek seçildi.
- Muayeneyle ilgisiz araç soruları: [WebFAQ](https://huggingface.co/datasets/PaDaS-Lab/webfaq), Türkçe bölüm, CC BY 4.0. Süzüldü, örnek seçildi ve "konu dışı" diye etiketlendi (`egitim/arac_disi_hazirla.py`).
- Kusurlar tablosu: [Ulaştırma ve Altyapı Bakanlığı](https://uhdgm.uab.gov.tr/sayfalar/arac-muayene/), 1 Haziran 2026'dan itibaren geçerli.
- Yazı tipi: Overpass, SIL OFL (`static/font/OFL.txt`).
