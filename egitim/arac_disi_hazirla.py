"""WebFAQ'dan (CC BY 4.0) muayeneyle ilgisiz araç sorularını seçip data/arac_disi.json dosyasına yazar.

Asistan "balata bitti" ile "balata kaç lira" sorularını bunlarla ayırmayı öğrenir.
Kullanım: python egitim/arac_disi_hazirla.py <webfaq tur.jsonl>
"""

import json
import random
import re
import sys
from pathlib import Path

HEDEF = Path(__file__).resolve().parent.parent / "data" / "arac_disi.json"
ADET = {"train": 1100, "dev": 200, "test": 250}
PARCA = re.compile(r"\b(lasti[kğ]|far(lar|ı)?\b|balata|akü|debriyaj|amortisör|egzoz|motor yağı|cam filmi|jant|silecek|şanzıman|triger|rot |direksiyon|fren|airbag|abs|"
                   r"lpg|klima gazı|dizel|benzinli|hız sabitleyici|oto cam|antifriz|radyatör|katalizör|koltuk kılıfı|far ampul|sis farı|araç kaplama|oto ekspertiz|oto yıkama)")
ARAC = re.compile(r"\b(kasko|trafik sigorta|ehliyet|sürücü belgesi|araba|araç kirala|ikinci el araç|elektrikli araç|otomobil)")
# Muayeneye değen veya bizim de cevapladığımız konular ayıklanır; kalanı güvenle "konu dışı" sayılabilir.
DEGEN = re.compile(r"muaye|tüvtürk|kusur|emisyon|geçer mi|zorunlu|vize|kayb|çalın|ceza|yasak|yasal|trafiğe|tadilat|proje|ruhsat|plaka|noter|vekalet|vekâlet|randevu|uygun mu|bisiklet|https?:|@|\d{5}|0\d{3}|iş ilan|kaç saat sürer|ne kadar yakar|yolculuğu|araba ile git|arabayla git|fren(ch|k|ch )|karcher|telefon numara")

def kucuk(m):
    return m.replace("I", "ı").replace("İ", "i").lower()

if __name__ == "__main__":
    gorulen, parca, arac = set(), [], []
    for satir in open(sys.argv[1], encoding="utf-8"):
        s = json.loads(satir)["question"].strip()
        k = kucuk(s)
        if not 12 <= len(s) <= 90 or k in gorulen or DEGEN.search(k):
            continue
        gorulen.add(k)
        if PARCA.search(k):
            parca.append(s)
        elif ARAC.search(k):
            arac.append(s)
    r = random.Random(7)
    toplam = sum(ADET.values())
    secilen = r.sample(sorted(parca), toplam * 7 // 10) + r.sample(sorted(arac), toplam - toplam * 7 // 10)
    r.shuffle(secilen)
    cikti = {"kaynaklar": ["WebFAQ (PaDaS-Lab), Türkçe bölüm, CC BY 4.0, https://huggingface.co/datasets/PaDaS-Lab/webfaq"],
             "degisiklik": "Araçla ilgili ama muayeneyle ilgisiz sorular süzüldü, rastgele örnek alındı ve 'konu_disi' olarak etiketlendi."}
    bas = 0
    for b, n in ADET.items():
        cikti[b] = secilen[bas:bas + n]
        bas += n
    HEDEF.write_text(json.dumps(cikti, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    print(len(parca), len(arac), {b: len(cikti[b]) for b in ADET})
