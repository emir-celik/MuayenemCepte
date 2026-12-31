"""Araçlarım, istasyon konumları, ön kontrol ve ana ekrana ekleme."""

from datetime import timedelta

import pytest

from app import araclarim as a, uyelik
from app.bilgi import ILCELER, ILLER, ISTASYONLAR, MOTOSIKLET, bugun
from app.hata import KullaniciHatasi


def test_arac_ekle_guncelle_sil(uye_id):
    a.kaydet(uye_id, "45asd23", "otomobil", bugun() + timedelta(days=10), None, bugun() - timedelta(days=1))
    l = a.listele(uye_id)
    assert l[0]["plaka"] == "45 ASD 23" and l[0]["tarihler"]["muayene"]["metin"] == "10 gün kaldı" and l[0]["tarihler"]["muayene"]["renk"] == "sari"
    assert l[0]["tarihler"]["sigorta"] is None and l[0]["tarihler"]["egzoz"]["renk"] == "kirmizi"
    a.kaydet(uye_id, "45 ASD 23", "motosiklet", None, bugun(), bugun())
    l = a.listele(uye_id)
    assert len(l) == 1 and l[0]["tarihler"]["egzoz"] is None and l[0]["tarihler"]["sigorta"]["metin"] == "Bugün son gün"
    baska = uyelik.uye(uyelik.kaydol("Başka Kişi", "baska@ornek.com", "gizli-sifre1"))["id"]
    with pytest.raises(a.AracHatasi):
        a.sil(baska, l[0]["id"])
    a.sil(uye_id, l[0]["id"])
    assert a.listele(uye_id) == []


def test_arac_sinirlari(uye_id):
    for v in (("45 ASD", "otomobil", None), ("45 ASD 23", "gemi", None), ("45 ASD 23", "otomobil", bugun() + timedelta(days=3000))):
        with pytest.raises(KullaniciHatasi):
            a.kaydet(uye_id, *v, None, None)
    for n in range(a.EN_COK):
        a.kaydet(uye_id, f"45 ASD {100 + n}", "otomobil", None, None, None)
    with pytest.raises(a.AracHatasi, match="En çok"):
        a.kaydet(uye_id, "45 ASD 200", "otomobil", None, None, None)
    a.randevudan_ekle(uye_id, "45 ASD 200", "otomobil")
    assert len(a.listele(uye_id)) == a.EN_COK


def test_istasyon_konumlari():
    assert len(ISTASYONLAR) == 220 and len(MOTOSIKLET) == 7
    for i in [*ISTASYONLAR.values(), *MOTOSIKLET]:
        assert 35.8 < i["enlem"] < 42.2 and 25.6 < i["boylam"] < 44.9, i["ad"]
    nokta = [(i["enlem"], i["boylam"]) for i in ISTASYONLAR.values()]
    assert len(set(nokta)) == 220
    m = next(i for i in ISTASYONLAR.values() if i["ad"] == "Manisa Merkez")
    assert abs(m["enlem"] - 38.632) < .01 and abs(m["boylam"] - 27.443) < .01


def test_ilceler(istemci):
    assert list(ILCELER) and set(ILCELER) == set(ILLER) and sum(map(len, ILCELER.values())) == 973
    for il, l in ILCELER.items():
        assert len({ad for ad, *_ in l}) == len(l), il
        assert all(35.8 < e < 42.2 and 25.6 < b < 44.9 for _, e, b in l), il
    for i in ISTASYONLAR.values():
        assert i["ilce"] in {ad for ad, *_ in ILCELER[i["il"]]}, i["ad"]
    s = istemci.get("/istasyonlar").text
    assert istemci.get("/api/ilceler").json()["İzmir"] == ILCELER["İzmir"]
    assert 'value="İzmir|Karaburun"' in s and 'data-ilce="Bornova"' in s


def test_uyelik_isteyen_arac_api(istemci, uye_id):
    istemci.cookies.clear()
    v = {"plaka": "45 ASD 23", "arac": "otomobil", "muayene": str(bugun() + timedelta(days=90))}
    assert istemci.post("/api/arac", json=v).status_code == 401
    istemci.cookies.set("oturum", uyelik.giris("deneme@ornek.com", "gizli-sifre1"))
    assert istemci.post("/api/arac", json=v).status_code == 200
    s = istemci.get("/hesabim").text
    assert "90 gün kaldı" in s and 'data-plaka="45 ASD 23"' in istemci.get("/randevu").text
    assert istemci.post("/api/arac/sil", json={"id": a.listele(uye_id)[0]["id"]}).status_code == 200
    istemci.cookies.clear()


def test_on_kontrol_manifest_ve_konum_izni(istemci):
    s = istemci.get("/on-kontrol")
    assert s.status_code == 200 and s.text.count('class="on-soru"') == 16
    m = istemci.get("/manifest.webmanifest").json()
    assert m["display"] == "standalone" and all(istemci.get(i["src"]).status_code == 200 for i in m["icons"])
    assert "geolocation=(self)" in s.headers["permissions-policy"]


def test_hesabimda_takvim_baglantisi(istemci, uye_id):
    istemci.cookies.clear()
    istemci.cookies.set("oturum", uyelik.giris("deneme@ornek.com", "gizli-sifre1"))
    gun = bugun() + timedelta(days=90)
    assert istemci.post("/api/arac", json={"plaka": "45 ASD 23", "arac": "otomobil", "muayene": str(gun)}).status_code == 200
    assert f"/takvim.ics?ad=muayene&amp;gun={gun}" in istemci.get("/hesabim").text.replace("&gun", "&amp;gun")
    istemci.cookies.clear()
