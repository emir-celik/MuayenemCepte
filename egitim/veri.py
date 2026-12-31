"""Eğitim, geliştirme ve sınav kümelerini kurar."""

import json
import random
from difflib import SequenceMatcher
from pathlib import Path

from app.metin import ascii_yap, duzelt
from egitim.ek_ornekler import EK
from egitim.ek_konu_disi import SACMA_EGITIM, SACMA_GELISTIRME, SACMA_SINAV
from egitim.ornekler import KONU_DISI_ZOR, ORNEKLER
from egitim.sinav import GELISTIRME, RESMI, YAZILAN

KOK = Path(__file__).resolve().parent.parent
ARAC = ["araba", "otomobil", "araç", "motosiklet", "motor", "kamyon", "kamyonet", "minibüs", "otobüs", "traktör", "taksi",
        "çekici", "tır", "römork", "tanker", "panelvan", "pikap", "binek araç", "ticari araç", "şirket aracı", "clio", "doblo",
        "egea", "transit", "scooter", "jip", "karavan"]
IL = ["izmir", "manisa", "istanbul", "ankara", "bursa", "antalya", "akhisar", "bornova", "konya", "adana", "salihli", "gebze",
      "trabzon", "kadıköy", "aydın", "denizli", "gaziantep", "samsun"]
GUN = ["yarın", "bugün", "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "haftaya", "gelecek hafta",
       "5 ocak", "ayın 15i", "öbür gün", "bu hafta"]
SURE = ["1 ay", "2 ay", "3 ay", "6 ay", "10 gün", "bir hafta", "1 yıl", "iki yıl", "üç ay", "birkaç gün", "4 ay"]
AGIZ = [("istiyorum", "istiyom"), ("yapıyorlar", "yapıyolar"), ("alacağım", "alıcam"), ("ne kadar", "nekadar"), ("ne kadar", "ne kdr"),
        ("ne zaman", "ne zmn"), ("değiştirebilir", "değiştirebilr"), ("yapmalıyım", "yapcam"), ("yapmalıyım", "yapayım"), ("oluyor", "oluyo"),
        ("bir şey", "bişey"), ("gerekiyor", "gerekiyo"), ("bakılıyor", "bakıyolar"), ("nerede", "nerde"), ("gerekli mi", "lazım mı"),
        ("araç", "arabam"), ("kaç para", "kaç lira"), ("var mı", "varmı"), ("olur mu", "olurmu")]
ON = ["merhaba", "iyi günler", "selam", "acaba", "bir şey soracağım", "kolay gelsin"]


def doldur(c, r):
    return (c.replace("{arac}", r.choice(ARAC)).replace("{il}", r.choice(IL))
             .replace("{gun}", r.choice(GUN)).replace("{sure}", r.choice(SURE)))


def boz(c, r):
    if r.random() < 0.35:
        for a, b in r.sample(AGIZ, len(AGIZ)):
            if a in c:
                c = c.replace(a, b, 1)
                break
    if r.random() < 0.15:
        c = f"{r.choice(ON)} {c}"
    if r.random() < 0.15 and len(c) > 8:
        i = r.randrange(1, len(c) - 2)
        c = r.choice([c[:i] + c[i + 1:], c[:i] + c[i + 1] + c[i] + c[i + 2:]])
    if r.random() < 0.3:
        c = ascii_yap(c)
    return c


def kumeler(kopya=7, tohum=7):
    r = random.Random(tohum)
    disi = json.loads((KOK / "data" / "konu_disi.json").read_text(encoding="utf-8"))
    sinav = {
        "yazilan": [(duzelt(c), n) for n, cs in YAZILAN.items() for c in cs],
        "resmi": [(duzelt(c), n) for c, n in RESMI],
        "massive": [(duzelt(c), "konu_disi") for c in disi["test"]],
    }
    sinav["sacma"] = [(duzelt(c), "konu_disi") for c in SACMA_SINAV]
    sinav_metin = [ascii_yap(c) for k in ("yazilan", "resmi", "sacma") for c, _ in sinav[k]]
    sinav_metin += [ascii_yap(duzelt(c)) for cs in GELISTIRME.values() for c in cs]

    def sizar(c):
        # Sınavdaki bir cümleye çok benzeyen eğitim cümlesi, sonucu olduğundan iyi gösterir.
        a = ascii_yap(duzelt(c))
        return any(SequenceMatcher(None, a, s).ratio() >= 0.85 for s in sinav_metin)

    egitim, atilan = [], []
    gelistirme = [(duzelt(c), n) for n, cs in GELISTIRME.items() for c in cs]
    kaynak = {n: cs + EK[n].split("|") for n, cs in ORNEKLER.items()}
    for niyet, cumleler in {**kaynak, "konu_disi": KONU_DISI_ZOR + SACMA_EGITIM}.items():
        temiz = [c for c in cumleler if not sizar(c)]
        atilan += [c for c in cumleler if c not in temiz]
        r.shuffle(temiz)
        ayrilan = round(len(temiz) * 0.08)
        gelistirme += [(duzelt(doldur(c, r)), niyet) for c in temiz[:ayrilan]]
        for c in temiz[ayrilan:]:
            egitim.append((duzelt(doldur(c, r)), niyet))
            egitim += [(duzelt(boz(doldur(c, r), r)), niyet) for _ in range(kopya * (2 if "{arac}" in c else 1) - 1)]
    egitim += [(duzelt(c), "konu_disi") for c in disi["train"]]
    gelistirme_disi = [(duzelt(c), "konu_disi") for c in disi["dev"] + SACMA_GELISTIRME]
    egitim = sorted(set(egitim))
    r.shuffle(egitim)
    return egitim, gelistirme, gelistirme_disi, sinav, atilan
