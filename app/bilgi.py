"""Kaynaklı muayene bilgileri ve hesaplar.

Asistan ve sayfalar bütün sayıları buradan alır. Kontrol tarihi: 2026-12-31.
"""

import calendar
import json
import math
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from app.metin import ascii_yap

VERI = Path(__file__).resolve().parent.parent / "data"
KONTROL = "31.12.2026"
RESMI_RANDEVU = "https://www.tuvturk.com.tr/hizmetlerimiz/hizli-islemler/arac-muayene-randevusu-alma"
CAGRI_MERKEZI = "0 850 222 8888"
KAYNAK = {
    "ucret": ("TÜVTÜRK fiyat listesi", "https://www.tuvturk.com.tr/hizmetlerimiz/muayene-hizmetleri/arac-muayene-fiyatlari"),
    "belge": ("TÜVTÜRK gerekli belgeler", "https://www.tuvturk.com.tr/muayene-rehberi/gerekli-belgeler"),
    "sss": ("TÜVTÜRK soru-cevap", "https://www.tuvturk.com.tr/muayene-rehberi/sss"),
    "periyot": ("TÜVTÜRK periyodik muayene", "https://www.tuvturk.com.tr/hizmetlerimiz/muayene-hizmetleri/periyodik-arac-muayenesi"),
    "egzoz": ("TÜVTÜRK egzoz ölçümü", "https://www.tuvturk.com.tr/hizmetlerimiz/muayene-hizmetleri/egzoz-gazi-emisyon-olcumu"),
    "tadilat": ("TÜVTÜRK tadilat muayenesi", "https://www.tuvturk.com.tr/hizmetlerimiz/muayene-hizmetleri/tadilat-sonrasi-muayene"),
    "yonetmelik": ("Araç Muayene Yönetmeliği", "https://www.resmigazete.gov.tr/eskiler/2021/01/20210106-5.htm"),
    "kanun": ("Karayolları Trafik Kanunu", "https://www.mevzuat.gov.tr/MevzuatMetin/1.5.2918.htm"),
    "trafik_yon": ("Karayolları Trafik Yönetmeliği", "https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.8182.htm"),
    "borc_teblig": ("Tahsilat Genel Tebliği, 3 Aralık 2026", "https://www.resmigazete.gov.tr/eskiler/2026/12/20261203-4.htm"),
    "motosiklet": ("TÜVTÜRK motosiklet istasyonları", "https://www.tuvturk.com.tr/istasyonlar/motosiklet-muayene-istasyonlari"),
    "harita": ("OpenStreetMap katkıcıları (ODbL), ilçe merkezleri ve bazı istasyon konumları", "https://www.openstreetmap.org/copyright"),
    "istasyon": ("TÜVTÜRK istasyonlar", "https://www.tuvturk.com.tr/istasyonlar/arac-muayene-istasyonlari"),
}


@dataclass(frozen=True)
class Arac:
    kod: str
    ad: str
    grup: str  # Ücret grubu: agir, hafif, kucuk
    ilk_yil: int
    tekrar_yil: int
    egzoz: bool
    asgari_dk: str  # Yönetmelikteki en az ortalama
    tipik_dk: str | None  # Basın ve sigorta sitelerindeki yaklaşık aralık
    ayir: str  # Bizim önerimiz


ARACLAR = {a.kod: a for a in (
    Arac("otomobil", "Otomobil (hususi)", "hafif", 3, 2, True, "15", "15-30", "1 saat"),
    Arac("ticari_otomobil", "Taksi / ticari otomobil", "hafif", 1, 1, True, "15", "15-30", "1 saat"),
    Arac("kamyonet", "Kamyonet / panelvan", "hafif", 1, 1, True, "15", "30-45", "1 saat 15 dakika"),
    Arac("minibus", "Minibüs", "hafif", 1, 1, True, "15", "30-45", "1 saat 15 dakika"),
    Arac("motosiklet", "Motosiklet / motorlu bisiklet", "kucuk", 3, 2, False, "7", "10-20", "45 dakika"),
    Arac("traktor", "Traktör", "kucuk", 3, 3, False, "7", None, "45 dakika"),
    Arac("otobus", "Otobüs", "agir", 1, 1, True, "25-30", "45-60", "1 saat 30 dakika"),
    Arac("kamyon", "Kamyon / çekici / tanker", "agir", 1, 1, True, "25-30", "45-60", "1 saat 30 dakika"),
    Arac("romork", "Römork / yarı römork", "hafif", 1, 1, False, "20", None, "1 saat"),
)}

_ist = json.loads((VERI / "istasyonlar.json").read_text(encoding="utf-8"))
ILLER: list[str] = sorted(_ist["iller"], key=ascii_yap)
ISTASYONLAR = {i["id"]: i for i in _ist["istasyonlar"]}
# İl: [ilçe adı, merkezin enlemi, boylamı]. Büyükşehir olmayan illerin merkez ilçesi "Merkez" adını taşır.
ILCELER: dict[str, list] = json.loads((VERI / "ilceler.json").read_text(encoding="utf-8"))["ilceler"]
MOTOSIKLET: list[dict] = _ist["motosiklet"]
UCRETLER = {int(y): u for y, u in json.loads((VERI / "ucretler.json").read_text(encoding="utf-8"))["yillar"].items()}

CEZA_34A_2026 = 2719


def simdi() -> datetime:
    return datetime.now(ZoneInfo("Europe/Istanbul")).replace(tzinfo=None)


def bugun() -> date:
    return simdi().date()


def tarife(gun: date) -> tuple[int, dict]:
    """Verilen günün tarifesi. Yıl listede yoksa en yakın yıl kesin olmayan tarife sayılır."""
    if gun.year in UCRETLER:
        return gun.year, UCRETLER[gun.year]
    yil = min(max(gun.year, min(UCRETLER)), max(UCRETLER))
    return yil, {**UCRETLER[yil], "kesin": False}


def para(tutar: float) -> str:
    tam = f"{tutar:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return tam.removesuffix(",00") + "\u00a0TL"  # Tutar ile TL ayrı satıra düşmesin.


def ay_ekle(gun: date, ay: int) -> date:
    yil, sifir = divmod(gun.month - 1 + ay, 12)
    yil += gun.year
    return date(yil, sifir + 1, min(gun.day, calendar.monthrange(yil, sifir + 1)[1]))


def geciken_ay(son_gun: date, muayene_gunu: date) -> int:
    """Ay kesirleri tam ay sayılır (2918 sayılı Kanun, madde 35)."""
    ay = 0
    while ay_ekle(son_gun, ay) < muayene_gunu:
        ay += 1
    return ay


def hesapla(kod: str, gun: date, gecikme_ay: int = 0, elektrikli: bool = False, egzoz_gecerli: bool = False) -> dict:
    a = ARACLAR[kod]
    yil, t = tarife(gun)
    muayene = t[a.grup]
    # Yarım kuruş yukarı yuvarlanır; round() çift sayıya yuvarlar.
    gecikme = math.floor(muayene * 5 * gecikme_ay + 0.5) / 100
    egzoz = t["egzoz"] if a.egzoz and not elektrikli and not egzoz_gecerli else 0.0
    return {"yil": yil, "kesin": t["kesin"], "muayene": muayene, "gecikme": gecikme, "egzoz": egzoz,
            "toplam": round(muayene + gecikme + egzoz, 2)}


def sonraki_muayene(kod: str, imal: date | None = None, son: date | None = None) -> date:
    a = ARACLAR[kod]
    if son:
        return ay_ekle(son, 12 * a.tekrar_yil)
    return ay_ekle(imal, 12 * a.ilk_yil)


def aralik_metni(a: Arac) -> str:
    tekrar = "her yıl" if a.tekrar_yil == 1 else f"{a.tekrar_yil} yılda bir"
    return f"İlk muayene {a.ilk_yil}. yaşın sonunda, sonra {tekrar}"


def istasyon_ara(il: str) -> list[dict]:
    return [i for i in ISTASYONLAR.values() if i["il"] == il]


BELGELER = {
    "temel": [
        ("Ruhsat (tescil belgesi)", "Aslı yanınızda olmalı."),
        ("Kimlik, ehliyet veya pasaport", "T.C. kimlik numarası görünmeli. Aracı getiren kişinin kimliği yeterli."),
        ("Geçerli trafik sigortası", "Sistemden sorgulanır. Görünmezse poliçenin aslı istenir."),
        ("Geçerli egzoz emisyon ölçümü", "Yoksa muayenede ağır kusur sayılır. Sabit istasyonlarda aynı gün yaptırılabilir."),
        ("Borç olmaması", "Vergi, trafik cezası ve kaçak geçiş cezası borcu varsa muayene yapılmaz. Taksitlendirdiyseniz vergi dairesinden muayene izin belgesi alın."),
    ],
    "noter": [("Noterden alınan geçici belge", "Aracı yeni aldıysanız ve ruhsat çıkmadıysa, süresi dolmamış geçici tescil belgesi.")],
    "baskasi": [("Yetki yazısı veya vekâletname", "Sahibi olmadığınız ilk araçta çoğu zaman gerekmez. Birden fazla araç, dernek veya şirket aracı için istenebilir; gitmeden sorun.")],
    "lpg": [("LPG/CNG tank etiketi", "Üzerindeki bilgiler okunmalı."),
            ("Yakıt Sistemi Montaj Belgesi", "Yalnız sistem yeni takıldıysa veya tank değiştiyse. Tank faturası da gerekir.")],
    "tadilat": [("Onaylı tadilat projesi", "Yetkili mühendis çizer. Malzeme ve işçilik faturası da istenir."),
                ("Yeni egzoz ölçümü", "Proje tarihinden sonra yapılmış olmalı.")],
    "kayip": [("Onaylı Araç Tescil Özet Raporu", "Ruhsat kayıpsa istasyona gitmeden noterden alın. Geçerli muayeneniz varsa noter yeni ruhsat verir.")],
    "motosiklet": [("Kask ve koruma gözlüğü", "Kaskın kendi vizörü veya gözlüğü varsa ayrıca gözlük gerekmez.")],
}
EGZOZ_BELGESI = "Geçerli egzoz emisyon ölçümü"


def belgeler(kod: str = "otomobil", elektrikli: bool = False, ekler: tuple[str, ...] = ()) -> list[tuple[str, str]]:
    a = ARACLAR[kod]
    liste = [b for b in BELGELER["temel"] if b[0] != EGZOZ_BELGESI or (a.egzoz and not elektrikli)]
    if kod == "motosiklet":
        liste += BELGELER["motosiklet"]
    for e in ekler:
        liste += BELGELER[e]
    return liste


RUHSAT = {"var": "Ruhsat bende", "yeni": "Yeni aldım, geçici belgem var", "kayip": "Ruhsatım kayıp"}
YAKIT = {"benzin": "Benzin veya dizel", "lpg": "LPG veya CNG", "elektrik": "Elektrikli veya hibrit"}


def belge_listesi(kod: str, yakit: str = "benzin", ruhsat: str = "var", baskasi: bool = False, tadilat: bool = False) -> list[dict]:
    """Seçilen duruma uyan belgeler. Birbiriyle çelişen belgeler aynı listede yer almaz."""
    yakitli = ARACLAR[kod].egzoz  # Motosiklet, traktör ve römorkta yakıt sorulmaz.
    ekler = (("lpg",) if yakitli and yakit == "lpg" else ()) + (("baskasi",) if baskasi else ()) + (("tadilat",) if tadilat else ())
    liste = belgeler(kod, yakitli and yakit == "elektrik", ekler)
    if not yakitli or yakit == "elektrik":
        liste = [b for b in liste if b[0] != "Yeni egzoz ölçümü"]
    yerine = {"yeni": BELGELER["noter"][0], "kayip": BELGELER["kayip"][0]}.get(ruhsat)
    once = {"Geçerli trafik sigortası", EGZOZ_BELGESI, "Yeni egzoz ölçümü", "Borç olmaması"}
    return [{"ad": ad, "aciklama": n, "grup": "tamamla" if ad in once else "al"} for ad, n in [yerine or liste[0], *liste[1:]]]
