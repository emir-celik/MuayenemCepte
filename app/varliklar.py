"""Mesajdan araç türü, yer, tarih, saat ve gecikme süresini çıkarır."""

import re
from dataclasses import dataclass
from datetime import date, timedelta

from app.bilgi import ILLER, ISTASYONLAR
from app.metin import ascii_yap

# Sıra önemli: "ticari taksi" otomobilden, "motorlu bisiklet" motosikletten önce denenir.
_ARAC = [
    ("romork", r"(yari )?romork\w*|dorse\w*"),
    ("traktor", r"traktor\w*"),
    ("otobus", r"otobus\w*|midibus\w*"),
    ("kamyonet", r"kamyonet\w*|panelvan\w*|pikap\w*|pick ?up\w*|doblo\w*|transit\w*|fiorino\w*|caddy\w*|kangoo\w*"),
    ("kamyon", r"kamyon\w*|cekici\w*|tanker\w*|tir|tira|tirin|tirim\w*|tirlar\w*"),
    ("minibus", r"minibus\w*|dolmus\w*|servis arac\w*"),
    ("motosiklet", r"motosiklet\w*|motorsiklet\w*|motorlu bisiklet\w*|scooter\w*|moped\w*|motor|motorum\w*|motorun|motoru|motora|motorda|motorla|motorlar\w*"),
    ("ticari_otomobil", r"taksi\w*|ticari (araba|otomobil|arac)\w*"),
    ("otomobil", r"otomobil\w*|araba\w*|binek\w*|hususi\w*|jip\w*|suv|clio\w*|egea\w*|corolla\w*|megane\w*|civic\w*|passat\w*|golf\w*|togg\w*|tesla\w*"),
]
_ELEKTRIK = r"elektrikli\w*|hibrit\w*|hybrid\w*|togg\w*|tesla\w*"
_EK = r"(?:d[ae]|t[ae]|d[ae]n|t[ae]n|n?in|n?un|y?[aeiu]|d[ae]ki|t[ae]ki|l[iu]|m?erkez)?"
_GUN = {"pazartesi": 0, "sali": 1, "carsamba": 2, "persembe": 3, "cuma": 4, "cumartesi": 5, "pazar": 6}
_AY = {a: i for i, a in enumerate("ocak subat mart nisan mayis haziran temmuz agustos eylul ekim kasim aralik".split(), 1)}
_SAYI = {"bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6, "yedi": 7, "sekiz": 8, "dokuz": 9, "on": 10, "yarim": 0.5}
_SAYI_RE = r"(\d{1,3}|" + "|".join(sorted(_SAYI, key=len, reverse=True)) + r")"

_ILCE: dict[str, set[int]] = {}
for _i in ISTASYONLAR.values():
    for _k in re.findall(r"\w{4,}", ascii_yap(_i["ad"])):
        if _k not in {ascii_yap(x) for x in ILLER} | {"merkez", "lojistik", "kemal", "yolu", "onuncu", "yuzuncu"}:
            _ILCE.setdefault(_k, set()).add(_i["id"])


@dataclass
class Varliklar:
    arac: str | None = None
    elektrikli: bool = False
    il: str | None = None
    istasyon_id: int | None = None
    tarih: date | None = None
    saat: str | None = None
    ay_sayisi: int | None = None


def _yer(m: str, v: Varliklar) -> None:
    for il in ILLER:
        if re.search(rf"\b{ascii_yap(il)}{_EK}\b", m) or (il == "Afyonkarahisar" and re.search(rf"\bafyon{_EK}\b", m)):
            v.il = il
            break
    for ilce, idler in _ILCE.items():
        if re.search(rf"\b{ilce}{_EK}\b", m):
            uygun = [i for i in idler if v.il in (None, ISTASYONLAR[i]["il"])]
            if len({ISTASYONLAR[i]["il"] for i in uygun}) == 1:
                v.il = ISTASYONLAR[uygun[0]]["il"]
                v.istasyon_id = uygun[0] if len(uygun) == 1 else None
                break


def _tarih(m: str, bugun: date) -> date | None:
    if re.search(r"\b(obur gun|yarindan sonra)\b", m):
        return bugun + timedelta(days=2)
    if re.search(r"\byarin\w*\b", m):
        return bugun + timedelta(days=1)
    if re.search(r"\bbugun\w*\b", m):
        return bugun
    if e := re.search(r"\b(\d{1,2})[ ./](\d{1,2})(?:[ ./](20\d\d))?\b", m):
        g, a, y = int(e[1]), int(e[2]), e[3]
    elif e := re.search(rf"\b(\d{{1,2}}) ({'|'.join(_AY)})\w*(?: (20\d\d))?\b", m):
        g, a, y = int(e[1]), _AY[e[2]], e[3]
    else:
        haftaya = bool(re.search(r"\b(haftaya|gelecek hafta|onumuzdeki hafta)\b", m))
        for ad, no in sorted(_GUN.items(), key=lambda x: -len(x[0])):
            if re.search(rf"\b{ad}(?:ye|ya|yi|si|ne|a|n)?\b", m):
                fark = (no - bugun.weekday()) % 7 or 7
                if haftaya and fark <= 6 - bugun.weekday():
                    fark += 7
                return bugun + timedelta(days=fark)
        return bugun + timedelta(days=7) if haftaya else None
    try:
        t = date(int(y) if y else bugun.year, a, g)
        return t if y or t >= bugun else date(bugun.year + 1, a, g)
    except ValueError:
        return None


def cikar(metin: str, bugun: date) -> Varliklar:
    v = Varliklar()
    ham = " ".join(re.sub(r"[^\w./:]+", " ", ascii_yap(metin)).split())
    m = " ".join(re.sub(r"[^\w]+", " ", ham).split())
    for kod, desen in _ARAC:
        if re.search(rf"\b(?:{desen})\b", m):
            v.arac = kod
            break
    v.elektrikli = bool(re.search(rf"\b(?:{_ELEKTRIK})\b", m))
    _yer(m, v)
    if e := re.search(r"\b([01]?\d|2[0-3])[:.]([0-5]\d)\b(?![./]\d)", ham):
        v.saat = f"{int(e[1]):02d}:{e[2]}"
        ham = ham.replace(e[0], " ")
    elif e := re.search(r"\bsaat (\d{1,2})\b", ham):
        if int(e[1]) < 24:
            v.saat = f"{int(e[1]):02d}:00"
    v.tarih = _tarih(" ".join(ham.split()), bugun)
    toplam, bulundu = 0.0, False
    for birim, kat in (("yil|sene", 12), ("ay", 1), ("hafta", 7 / 30), ("gun", 1 / 30)):
        if e := re.search(rf"\b{_SAYI_RE} ?(?:{birim})(?:dir|lik|i|a|dan|den|e|ligina)?\b", m):
            toplam += (int(e[1]) if e[1].isdigit() else _SAYI[e[1]]) * kat
            bulundu = True
    if bulundu and toplam > 0:
        v.ay_sayisi = min(600, max(1, int(-(-round(toplam, 4) // 1))))
    return v


_DOLGU = {"icin", "peki", "ya", "ise", "benim", "bir", "var", "mi", "mu", "olsun", "olan", "arac", "aracim", "saat", "gun", "gunu", "ay", "yil", "hafta", "haftaya", "gelecek", "onumuzdeki",
          "yarin", "bugun", "obur", "hususi", "gecti", "gecikti", "gecmis", "sabah", "aksam", "de", "da", "ve", "lpgli", "modelim", "sonra", "ilcesi", "ili", "il", "evet"}


def yalin(metin: str) -> bool:
    """Mesaj yalnız araç, yer, tarih ve bağlaçtan mı oluşuyor? "arabamda ceset var" için hayır."""
    m = " ".join(re.sub(r"[^\w]+", " ", ascii_yap(metin)).split())
    for desen in [d for _, d in _ARAC] + [_ELEKTRIK]:
        m = re.sub(rf"\b(?:{desen})\b", " ", m)
    yer = [ascii_yap(i) for i in ILLER] + ["afyon", *_ILCE]
    gun = [*_GUN, *_AY, *_SAYI]
    return all(k.isdigit() or k in _DOLGU or any(re.fullmatch(rf"{y}{_EK}", k) for y in yer) or any(re.fullmatch(rf"{g}(?:ye|ya|yi|si|ne|a|n|i)?", k) for g in gun) for k in m.split())
