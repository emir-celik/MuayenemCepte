"""Eğitim, geliştirme ve sınav kümelerini kurar."""

import json
import random
import re
from difflib import SequenceMatcher
from pathlib import Path

from app.kartlar import KARTLAR
from app.metin import ascii_yap, duzelt
from egitim.ek_ornekler import EK
from egitim.ek_konu_disi import SACMA_EGITIM, SACMA_GELISTIRME, SACMA_SINAV
from egitim.kart_ornekler import DISI_PARCA, DISI_SON, GENEL, PARCA, SAHIP, SON, SORU, TASIMA
from egitim.ornekler import KONU_DISI_ZOR, ORNEKLER
from egitim.sinav import GELISTIRME, RESMI, YAZILAN
from egitim.sinav_net import DISARIDA, GERCEK, YENI, oku
from egitim.sinav_zor import oku as zor_oku
from egitim.sinav_zor2 import ZOR2
from egitim.sinav_zor3 import ZOR3
from egitim.yan_ornekler import EK_SORU, IKINCI_TUR, KART_SORU, UCUNCU_TUR, YAN_SORU, etiketle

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


def yerlestir(c, niyet):
    """Artık daha net cevabı olan eski örneği o cevabın kartına taşır."""
    if niyet not in ("selam", "tesekkur", "konu_disi"):
        for desen, kart in TASIMA:
            if niyet in KARTLAR[kart].ust and re.search(desen, c.lower()):
                return kart
    return niyet

def kabul(tahmin, beklenen):
    """Eski sınavlar genel konu adlarıyla etiketli: o konunun altındaki kart da doğru sayılır."""
    if tahmin.startswith("y_"):  # Yan konular eski sınavlarda "konu_disi", tanışma cümleleri "selam" diye etiketli.
        return beklenen in (tahmin, "konu_disi") or beklenen == "selam" and tahmin in ("y_kimsin", "y_yetenek", "y_sohbet")
    return tahmin == beklenen or tahmin in KARTLAR and beklenen in KARTLAR[tahmin].ust

def kumeler(kopya=7, tohum=7):
    r = random.Random(tohum)
    disi = json.loads((KOK / "data" / "konu_disi.json").read_text(encoding="utf-8"))
    genel = json.loads((KOK / "data" / "genel_disi.json").read_text(encoding="utf-8"))
    sinav = {
        "yazilan": [(duzelt(c), n) for n, cs in YAZILAN.items() for c in cs],
        "resmi": [(duzelt(c), n) for c, n in RESMI],
        "massive": [(duzelt(c), "konu_disi") for c in disi["test"]],
    }
    sinav["sacma"] = [(duzelt(c), "konu_disi") for c in SACMA_SINAV]
    sinav_metin = [ascii_yap(c) for k in ("yazilan", "resmi", "sacma") for c, _ in sinav[k]]
    sinav_metin += [ascii_yap(duzelt(c)) for c, _ in oku(YENI) + oku(GERCEK)] + [ascii_yap(duzelt(c)) for c in DISARIDA]
    sinav_metin += [ascii_yap(duzelt(c)) for c, _ in zor_oku() + zor_oku(ZOR2) + zor_oku(ZOR3)]
    sinav["genel"] = [(duzelt(c), "konu_disi") for c in genel["test"]]
    sinav["komut"] = [(duzelt(c), "konu_disi") for c in genel["komut_test"]]
    sinav_metin += [ascii_yap(duzelt(c)) for cs in GELISTIRME.values() for c in cs]

    def sizar(c):
        # Sınavdaki bir cümleye çok benzeyen eğitim cümlesi, sonucu olduğundan iyi gösterir.
        a = ascii_yap(duzelt(c))
        m = SequenceMatcher(None, "", a)
        for s in sinav_metin:
            m.set_seq1(s)
            if m.real_quick_ratio() >= 0.85 and m.quick_ratio() >= 0.85 and m.ratio() >= 0.85:
                return True
        return False

    egitim, atilan = [], []
    gelistirme = [(duzelt(c), yerlestir(c, n)) for n, cs in GELISTIRME.items() for c in cs]
    kaynak = {k: s.split("|") for k, s in SORU.items()}
    for n, cs in ORNEKLER.items():
        for c in cs + EK[n].split("|"):
            kaynak.setdefault(yerlestir(c, n), []).append(c)
    for ek in (GENEL, YAN_SORU, KART_SORU, EK_SORU, IKINCI_TUR, UCUNCU_TUR):
        for n, s in ek.items():
            kaynak.setdefault(n, []).extend(s.split("|"))
    kaynak["konu_disi"] = KONU_DISI_ZOR + SACMA_EGITIM
    # Yeni yan konulara taşınanlar eski konularında kalırsa model iki farklı cevap öğrenir.
    for n in ("konu_disi", "selam"):
        for c in list(kaynak[n]):
            if (yeni := etiketle(c, n)) != n:
                kaynak[n].remove(c)
                kaynak.setdefault(yeni, []).append(c)
    for niyet, cumleler in kaynak.items():
        temiz = [c for c in cumleler if not sizar(c)]
        atilan += [c for c in cumleler if c not in temiz]
        r.shuffle(temiz)
        ayrilan = round(len(temiz) * 0.08)
        gelistirme += [(duzelt(doldur(c, r)), niyet) for c in temiz[:ayrilan]]
        for c in temiz[ayrilan:]:
            egitim.append((duzelt(doldur(c, r)), niyet))
            egitim += [(duzelt(boz(doldur(c, r), r)), niyet) for _ in range(kopya * (2 if "{arac}" in c else 1) - 1)]
    for kart, parcalar in PARCA.items():
        parcalar = parcalar.split("|")
        r.shuffle(parcalar)
        ayrilan = max(1, round(len(parcalar) * 0.08))
        gelistirme += [(duzelt(f"{c} {r.choice(SON)}".strip()), kart) for c in parcalar[:ayrilan]]
        for c in parcalar[ayrilan:]:
            for son in r.sample(SON, 10):
                tam = f"{r.choice(SAHIP) + ' ' if r.random() < 0.18 else ''}{c} {son}".strip()
                if sizar(tam):
                    atilan.append(tam)
                else:
                    egitim.append((duzelt(boz(tam, r)), kart))
    arac_disi = json.loads((KOK / "data" / "arac_disi.json").read_text(encoding="utf-8"))
    sinav["arac_disi"] = [(duzelt(c), "konu_disi") for c in arac_disi["test"]]
    uretilen = [f"{p} {s}" for p in DISI_PARCA for s in r.sample(DISI_SON, 5)]
    egitim += [(duzelt(boz(c, r)), "y_ariza") for c in uretilen if not sizar(c)]
    egitim += [(duzelt(c), etiketle(c, "konu_disi")) for c in disi["train"] + arac_disi["train"] + genel["train"] if not sizar(c)]
    egitim += [(duzelt(c), "y_komut") for c in genel["komut_train"] if not sizar(c)]
    gelistirme_disi = [(duzelt(c), "konu_disi") for c in disi["dev"] + arac_disi["dev"] + genel["dev"] + SACMA_GELISTIRME]
    ozel = {c for c, n in egitim if n != "konu_disi"}
    egitim = sorted({(c, n) for c, n in egitim if n != "konu_disi" or c not in ozel})
    r.shuffle(egitim)
    return egitim, gelistirme, gelistirme_disi, sinav, atilan
