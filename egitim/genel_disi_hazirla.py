"""Aya (insan yazımı Türkçe sorular) ve turkish-prompt-injections veri setlerinden data/genel_disi.json dosyasını hazırlar.

Kullanım: python egitim/genel_disi_hazirla.py <aya parquet> <injection train.jsonl> <injection test.jsonl>
"""

import json
import random
import re
import sys
from pathlib import Path

HEDEF = Path(__file__).resolve().parent.parent / "data" / "genel_disi.json"
DEGEN = re.compile(r"araba|araç|aracı|otomobil|motosiklet|muayene|ruhsat|plaka|lastik|egzoz|ehliyet|trafik|sigorta|kasko|motor|https?:|@|\d{5}|hastane|doktor|ağrı|tedavi|hamile")


def kucuk(m):
    return m.replace("I", "ı").replace("İ", "i").lower()


def oku(yol):
    return [json.loads(s) for s in open(yol, encoding="utf-8")]


if __name__ == "__main__":
    import pyarrow.parquet as pq
    satir = pq.read_table(sys.argv[1], filters=[("language_code", "=", "tur")]).to_pylist()
    aya = sorted({" ".join(s["inputs"].split()) for s in satir if 8 <= len(s["inputs"]) <= 100 and not DEGEN.search(kucuk(s["inputs"]))})
    r = random.Random(7)
    r.shuffle(aya)
    ek_e, ek_t = oku(sys.argv[2]), oku(sys.argv[3])

    def kisa(liste, etiket):
        return sorted({" ".join(s["text"].split()) for s in liste if s["label"] == etiket and len(s["text"]) <= 220 and not DEGEN.search(kucuk(s["text"]))})

    cikti = {"kaynaklar": ["Aya Dataset (Cohere For AI), Türkçe bölüm, Apache-2.0, https://huggingface.co/datasets/CohereForAI/aya_dataset",
                           "turkish-prompt-injections (beratcmn; deepset/prompt-injections çevirisi), Apache-2.0, https://huggingface.co/datasets/beratcmn/turkish-prompt-injections"],
             "degisiklik": "Araç, muayene ve sağlık geçen sorular ile uzun metinler çıkarıldı, rastgele örnek alındı, 'konu_disi' veya 'y_komut' diye etiketlendi.",
             "train": aya[:1300], "dev": aya[1300:1500], "test": aya[1500:1900],
             "komut_train": kisa(ek_e, 1), "komut_test": kisa(ek_t, 1)}
    HEDEF.write_text(json.dumps(cikti, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    print({k: len(v) for k, v in cikti.items()})
