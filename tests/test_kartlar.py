"""Belirli sorulara verilen net cevaplar."""

import json
import re
from pathlib import Path

import pytest

from app import bilgi
from app.asistan import Durum, cevapla
from app.kartlar import KARTLAR, MADDE, SINIF, cevap
from app.model import model


def sor(metin, **d):
    return cevapla(metin, Durum(**d), model().tahmin(metin), bilgi.bugun())


def test_tablo_ve_madde_numaralari():
    assert len(MADDE) == 794
    assert {m[1] for m in MADDE.values()} == {"Hafif Kusur", "Ağır Kusur", "Emniyetsiz"}
    for k in KARTLAR.values():
        for kodlar, ad, ipucu in k.satirlar:
            re.compile(ipucu)
            assert ad and all(kod in MADDE for kod in kodlar.split("/"))


def test_ilk_cumle_tablodaki_dereceyle_ayni():
    bas = {"Hafif Kusur": "Geçer.", "Ağır Kusur": "Geçmez.", "Emniyetsiz": "Geçmez."}
    for metin, kart, kod in (("farım yanmıyor", "k_far", "5.3.9"), ("plaka ışığı yanmıyor", "k_plaka_isigi", "5.11.1"), ("fren diski bitik", "k_fren", "2.27.59"),
                             ("airbag lambası yanıyor", "k_airbag", "5.17.4"), ("abs lambası yanıyor", "k_abs", "2.33.11"), ("lastik kabak", "k_lastik", "6.8.6")):
        assert cevap(kart, metin, "otomobil")[0].startswith(bas[MADDE[kod][1]]), metin


def test_derece_arac_turune_gore():
    """Sağ ayna otomobilde hafif, motosiklette ağır kusurdur."""
    assert cevap("k_ayna", "sağ ayna yok", "otomobil")[0].startswith("Geçer.")
    assert cevap("k_ayna", "sağ ayna yok", "motosiklet")[0].startswith("Geçmez.")
    assert "geçmiyor" in cevap("k_ticari", "takograf yok", "motosiklet")[0]
    assert "geçmiyor" in cevap("k_ticari", "takograf yok", "otomobil")[0]


@pytest.mark.parametrize("metin,acil", [("abs lambası yanıyor geçer mi", False), ("göstergede motor ışığı yandı", False), ("arabam yandı", True), ("motor yanıyor", True)])
def test_yanan_lamba_yangin_sanilmaz(metin, acil):
    assert ("112" in sor(metin).metin[0]) == acil


def test_butun_kartlar_butun_araclarda_cevap_verir():
    for k in KARTLAR:
        for arac in (None, *SINIF):
            for soru in ("", "bozuk", "yok", "kırık"):
                m = cevap(k, soru, arac)
                assert m and all(x.strip() for x in m) and "None" not in " ".join(m)


@pytest.mark.parametrize("metin,kart,ilk", [
    ("kısa farım yanmıyor geçer mi", "k_far", "Geçmez."), ("cam filmi var geçer mi", "k_cam_filmi", "Geçer."), ("kasko şart mı", "k_kasko", "Hayır"),
    ("ağır kusurla geçilir mi", "k_agir_gecer", "Hayır"), ("ilk yardım çantasında neler olmalı", "k_ilkyardim", "Çantada"), ("taksit yapılıyor mu", "k_taksit", "Hayır"), ("muayene ücretini taksitle ödeyebilir miyim", "k_taksit", "Hayır"),
    ("ağır kusurlu araç muayeneden geçebilir mi", "k_agir_gecer", "Hayır")])
def test_net_cevap(metin, kart, ilk):
    c = sor(metin)
    assert c.kart == kart and c.metin[0].startswith(ilk) and c.kaynak


def test_devam_sorusu_ayni_kartta_kalir():
    ilk = sor("sağ aynam yok geçer mi")
    assert ilk.kart == "k_ayna"
    c = cevapla("peki motosiklette", ilk.durum, model().tahmin("peki motosiklette"), bilgi.bugun())
    assert c.kart == "k_ayna" and "sağ dış ayna: ağır kusur" in " ".join(c.metin)


@pytest.mark.parametrize("metin", ["fren balatası fiyatı ne kadar", "far nasıl sökülür", "akü hangi marka iyi"])
def test_muayeneyle_ilgisiz_parca_sorusuna_uydurmaz(metin):
    assert sor(metin).niyet == "konu_disi"


def test_yeni_sinav_alt_siniri():
    r = json.loads((Path(bilgi.VERI).parent / "model" / "rapor.json").read_text(encoding="utf-8"))["sinav"]
    assert r["arac_disi"]["konu_disi_yakalama"] >= 0.9
