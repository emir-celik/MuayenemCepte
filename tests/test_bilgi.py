from datetime import date

import pytest

from app import bilgi as b
from app.varliklar import cikar

BUGUN = date(2026, 12, 31)  # Perşembe


def test_resmi_2026_ucretleri():
    g = date(2026, 12, 31)
    assert b.hesapla("otomobil", g) == {"yil": 2026, "kesin": True, "muayene": 3288, "gecikme": 0, "egzoz": 460, "toplam": 3748}
    assert b.hesapla("kamyon", g)["muayene"] == 4446
    assert b.hesapla("motosiklet", g)["toplam"] == 1674


def test_gecikme_ve_egzoz():
    g = date(2026, 6, 1)
    assert b.hesapla("otomobil", g, 3)["gecikme"] == 493.2
    assert b.hesapla("otomobil", g, elektrikli=True)["egzoz"] == 0
    assert b.hesapla("otomobil", g, egzoz_gecerli=True)["toplam"] == 3288
    assert b.hesapla("romork", g)["egzoz"] == 0


def test_yeni_yil_kesin_degil():
    assert not b.hesapla("otomobil", date(2027, 1, 4))["kesin"]
    assert not b.hesapla("otomobil", date(2030, 1, 4))["kesin"]
    for g in ("agir", "hafif", "kucuk", "egzoz"):
        assert b.UCRETLER[2027][g] == round(b.UCRETLER[2026][g] * 1.2783, 2)


@pytest.mark.parametrize("son,gun,ay", [
    (date(2026, 5, 10), date(2026, 5, 10), 0), (date(2026, 5, 10), date(2026, 5, 11), 1),
    (date(2026, 5, 10), date(2026, 6, 10), 1), (date(2026, 5, 10), date(2026, 6, 11), 2),
    (date(2026, 1, 31), date(2026, 2, 28), 1), (date(2026, 1, 31), date(2026, 3, 1), 2)])
def test_ay_kesri_tam_ay(son, gun, ay):
    assert b.geciken_ay(son, gun) == ay


def test_sonraki_muayene():
    assert b.sonraki_muayene("otomobil", son=date(2024, 2, 29)) == date(2026, 2, 28)
    assert b.sonraki_muayene("otomobil", imal=date(2025, 3, 1)) == date(2028, 3, 1)
    assert b.sonraki_muayene("ticari_otomobil", imal=date(2025, 3, 1)) == date(2026, 3, 1)
    assert b.sonraki_muayene("traktor", son=date(2025, 3, 1)) == date(2028, 3, 1)


def test_para_ve_istasyon():
    assert b.para(4203.05) == "4.203,05\u00a0TL" and b.para(3288) == "3.288\u00a0TL"
    assert len(b.ILLER) == 81 and len(b.ISTASYONLAR) == 220
    assert all(b.istasyon_ara(il) for il in b.ILLER)


def test_belgeler():
    egzoz = lambda *a: any("egzoz" in x[0] for x in b.belgeler(*a))
    assert egzoz("otomobil") and not egzoz("otomobil", True) and not egzoz("motosiklet")


@pytest.mark.parametrize("metin,alan,deger", [
    ("motosikletim", "arac", "motosiklet"), ("motorlu taşıtlar vergisi", "arac", None), ("motor yağı", "arac", "motosiklet"),
    ("ticari taksi", "arac", "ticari_otomobil"), ("TIR'ım", "arac", "kamyon"), ("minibüsüm", "arac", "minibus"), ("yarı römork", "arac", "romork"),
    ("İZMİR'de", "il", "İzmir"), ("akhisarda", "il", "Manisa"), ("vanda", "il", "Van"), ("ordu", "il", "Ordu"),
    ("yarın", "tarih", date(2027, 1, 1)), ("öbür gün", "tarih", date(2027, 1, 2)), ("cuma günü", "tarih", date(2027, 1, 1)),
    ("haftaya salı", "tarih", date(2027, 1, 5)), ("5 ocak", "tarih", date(2027, 1, 5)), ("15.01.2027", "tarih", date(2027, 1, 15)), ("31 şubat", "tarih", None),
    ("saat 10", "saat", "10:00"), ("14:30", "saat", "14:30"), ("saat 99", "saat", None),
    ("3 ay", "ay_sayisi", 3), ("2 yıl 3 ay", "ay_sayisi", 27), ("bir yıl", "ay_sayisi", 12), ("10 gün", "ay_sayisi", 1), ("iki hafta", "ay_sayisi", 1), ("2027 yılı", "ay_sayisi", None),
])
def test_varlik(metin, alan, deger):
    assert getattr(cikar(metin, BUGUN), alan) == deger


def test_belge_listesi_celismez():
    ad = lambda *a, **k: [x["ad"] for x in b.belge_listesi(*a, **k)]
    assert ad("otomobil")[0].startswith("Ruhsat")
    for r in ("yeni", "kayip"):
        assert not any(x.startswith("Ruhsat") for x in ad("otomobil", ruhsat=r))
    assert not any("egzoz" in x for x in ad("otomobil", "elektrik", tadilat=True) + ad("motosiklet", tadilat=True))
    assert not any("LPG" in x for x in ad("traktor", "lpg")) and any("LPG" in x for x in ad("otomobil", "lpg"))
    for a in b.ARACLAR:
        for y in b.YAKIT:
            for r in b.RUHSAT:
                assert len(l := ad(a, y, r, True, True)) == len(set(l))
