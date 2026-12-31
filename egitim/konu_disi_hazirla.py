"""Açık veri setlerinden konu dışı cümleleri seçip data/konu_disi.json dosyasına yazar.

Kullanım: python egitim/konu_disi_hazirla.py <massive tr-TR.jsonl> <ev-charging rows.json>
"""

import json
import random
import sys
from pathlib import Path

HEDEF = Path(__file__).resolve().parent.parent / "data" / "konu_disi.json"
ADET = {"train": 1300, "dev": 300, "test": 400}

rastgele = random.Random(7)
satirlar = [json.loads(s) for s in open(sys.argv[1], encoding="utf-8")]
cikti = {
    "kaynaklar": [
        "Amazon MASSIVE 1.1, tr-TR, CC BY 4.0, https://github.com/alexa/massive",
        "FoodSecuriry/turkish-ev-charging-intents, CC BY 4.0, https://huggingface.co/datasets/FoodSecuriry/turkish-ev-charging-intents",
    ],
    "degisiklik": "Rastgele örnek seçildi, niyet etiketleri 'konu_disi' ile değiştirildi.",
}
for bolum, adet in ADET.items():
    # Selamlaşma cümleleri bizim "selam" niyetimizle çakışır.
    aday = sorted({s["utt"] for s in satirlar if s["partition"] == bolum and s["intent"] != "general_greet"})
    cikti[bolum] = rastgele.sample(aday, adet)
cikti["train"] += [s["row"]["text"] for s in json.load(open(sys.argv[2], encoding="utf-8"))["rows"]]
HEDEF.write_text(json.dumps(cikti, ensure_ascii=False, indent=0), encoding="utf-8")
print({b: len(cikti[b]) for b in ADET})
