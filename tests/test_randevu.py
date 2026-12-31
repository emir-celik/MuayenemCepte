from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import pytest

from app import randevu as r
from app import uyelik

AN = datetime(2027, 1, 4, 10, 10)  # Pazartesi
GUN = date(2027, 1, 5)
IST = 115


@pytest.fixture
def al(uye_id):
    return lambda plaka="35 ABC 123", gun=GUN, saat="09:00", an=AN, uye=uye_id: r.olustur(uye, IST, "otomobil", plaka, gun, saat, an)


@pytest.fixture
def uyeler():
    return [uyelik.uye(uyelik.kaydol("Deneme Kişi", f"d{n}@ornek.com", "gizli-sifre1"))["id"] for n in range(12)]


def test_kapali_gunler():
    assert r.kapali_neden(date(2027, 1, 3)) and r.kapali_neden(date(2027, 1, 1)) and r.kapali_neden(date(2027, 3, 10))
    assert r.ilk_acik_gun(date(2027, 1, 1)) == date(2027, 1, 2)
    for g in (date(2027, 1, 3), date(2027, 1, 10), date(2027, 6, 1)):
        with pytest.raises(r.RandevuHatasi):
            r.bos_saatler(IST, g, AN)


def test_gecmis_secilemez(al):
    s = r.bos_saatler(IST, AN.date(), AN)
    assert s[0] == "10:30" and s[-1] == "17:00"
    for k in ({"gun": date(2027, 1, 2)}, {"gun": AN.date(), "saat": "10:00"}, {"saat": "09:15"}):
        with pytest.raises(r.RandevuHatasi):
            al(**k)


def test_takvim(al):
    t = {g["tarih"]: g for g in r.takvim(IST, AN)}
    assert min(t) == "2027-01-04" and len(t) == r.UFUK_GUN + 1
    assert t["2027-01-10"]["bos"] == 0 and t["2027-01-10"]["neden"]
    al()
    assert {g["tarih"]: g["bos"] for g in r.takvim(IST, AN)}["2027-01-05"] == t["2027-01-05"]["bos"] - 1


def test_degistir_iptal(al, uye_id):
    k = al()["kod"]
    d = r.degistir(uye_id, k, date(2027, 1, 6), "11:00", AN)
    assert (d["tarih"], d["saat"], d["kod"]) == ("2027-01-06", "11:00", k)
    assert r.iptal(uye_id, k, AN)["durum"] == "iptal"
    with pytest.raises(r.RandevuHatasi, match="değiştirilemez"):
        r.degistir(uye_id, k, date(2027, 1, 7), "11:00", AN)
    assert al()["durum"] == "etkin" and [x["durum"] for x in r.listele(uye_id, AN)] == ["etkin", "iptal"]


def test_baskasinin_randevusuna_erisilmez(al, uyeler):
    k = al()["kod"]
    assert r.listele(uyeler[0], AN) == []
    for is_ in (lambda: r.iptal(uyeler[0], k, AN), lambda: r.degistir(uyeler[0], k, GUN, "11:00", AN)):
        with pytest.raises(r.RandevuHatasi, match="bulunamadı"):
            is_()


def test_plaka_tek_randevu_ve_gecmis(al, uye_id):
    al()
    with pytest.raises(r.RandevuHatasi, match="zaten"):
        al(saat="10:00")
    sonra = datetime(2027, 1, 7, 9, 0)
    assert r.listele(uye_id, sonra)[0]["durum"] == "gecti"
    assert al(gun=date(2027, 1, 8), an=sonra)["durum"] == "etkin"


def _dene(is_):
    try:
        return bool(is_())
    except r.RandevuHatasi:
        return False


def test_uye_siniri_ayni_anda(al):
    with ThreadPoolExecutor(8) as h:
        s = list(h.map(lambda n: _dene(lambda: al(f"35 ABC {100 + n}", saat=f"{9 + n:02d}:00")), range(8)))
    assert sum(s) == r.EN_COK_ETKIN


def test_ayni_anda_kapasite_asilmaz(al, uyeler):
    with ThreadPoolExecutor(12) as h:
        s = list(h.map(lambda n: _dene(lambda: al(f"35 ABC {100 + n}", uye=uyeler[n])), range(12)))
    assert sum(s) == r.KAPASITE and "09:00" not in r.bos_saatler(IST, GUN, AN)


def test_ayni_plaka_ayni_anda(al, uyeler):
    with ThreadPoolExecutor(8) as h:
        s = list(h.map(lambda t: _dene(lambda: al(saat=f"{t + 9:02d}:00", uye=uyeler[t])), range(8)))
    assert sum(s) == 1


def test_dolu_saate_tasinmaz(al, uye_id):
    for n in range(3):
        al(f"35 ABC 20{n}", saat="11:00")
    k = al()["kod"]
    with pytest.raises(r.RandevuHatasi, match="doldu"):
        r.degistir(uye_id, k, GUN, "11:00", AN)
    assert next(x for x in r.listele(uye_id, AN) if x["kod"] == k)["saat"] == "09:00"
