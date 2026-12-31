import re
from datetime import timedelta

import pytest

from app import bilgi, randevu

ACIK = ["/", "/ucretler", "/belgeler", "/muayene-gunu", "/istasyonlar", "/randevu", "/sorular", "/gizlilik", "/giris", "/kayit"]
KISI = {"ad": "Deneme Kişi", "eposta": "site@ornek.com", "sifre": "gizli-sifre1", "onay": True}


@pytest.fixture
def girisli(istemci):
    istemci.cookies.clear()
    assert istemci.post("/api/kayit", json=KISI).status_code == 200
    yield istemci
    istemci.cookies.clear()


def _denetle(y):
    assert y.status_code == 200 and y.text.count("<h1") == 1
    assert "demo" not in re.sub(r"<[^>]+>", " ", y.text).lower() and 'name="robots" content="noindex"' in y.text
    assert "script-src" not in y.headers["content-security-policy"] and "default-src 'self'" in y.headers["content-security-policy"]
    assert not re.search(r"<script(?![^>]*src=)|\sstyle=|\son\w+=", y.text)
    idler = re.findall(r'\sid="([^"]+)"', y.text)
    assert len(idler) == len(set(idler))
    assert set(re.findall(r'\sfor="([^"]+)"', y.text)) <= set(idler)


@pytest.mark.parametrize("yol", ACIK)
def test_sayfa(istemci, yol):
    _denetle(istemci.get(yol))


def test_uye_sayfalari(girisli):
    for yol in ("/hesabim", "/randevu", "/"):
        _denetle(girisli.get(yol))
    assert girisli.get("/giris", follow_redirects=False).headers["location"] == "/hesabim"


def test_ic_baglantilar(istemci):
    adres = {a.split("#")[0] for y in ACIK for a in re.findall(r'(?:href|src)="(/[^"]*)"', istemci.get(y).text)}
    for a in adres:
        assert istemci.get(a.replace("&amp;", "&")).status_code == 200, a


def test_hatalar(istemci):
    y = istemci.get("/yok")
    assert y.status_code == 404 and "Ana sayfaya dön" in y.text
    assert istemci.get("/api/yok").json() == {"hata": "İstek yapılamadı."}
    assert istemci.get("/api/hesap?arac=ufo").status_code == 400
    assert istemci.get("/api/hesap?arac=otomobil&gecikme=-1").status_code == 422
    assert istemci.get("/api/tarih?arac=otomobil&gun=2999-01-01").status_code == 400
    assert istemci.get("/api/belgeler?arac=otomobil&yakit=kola").status_code == 400
    assert istemci.get("/api/takvim?istasyon=999999").status_code == 400
    assert istemci.get("/istasyonlar?il=<script>alert(1)</script>").text.count("alert(1)") == 0
    assert istemci.get("/api/saatler?istasyon=99999999999999999999&tarih=2027-01-05").status_code in (400, 422)
    assert "evil" not in istemci.get("/giris?sonra=//evil.example").text


def test_hic_muayene_olmayan_araca_tarih_sorulmaz(istemci):
    y = istemci.get("/api/tarih?arac=otomobil").json()
    assert y["ilk_yil"] == 3 and y["yillar"][-1] == {"model": bilgi.bugun().year, "muayene": bilgi.bugun().year + 3}


def test_randevu_uyelik_ister(istemci):
    istemci.cookies.clear()
    veri = {"istasyon": 115, "arac": "otomobil", "plaka": "35 ABC 123", "tarih": "2027-01-05", "saat": "09:00"}
    assert istemci.post("/api/randevu", json=veri).status_code == 401
    assert istemci.post("/api/randevu/iptal", json={"kod": "ABC"}).status_code == 401
    assert istemci.get("/hesabim", follow_redirects=False).status_code == 303


def test_randevu_api(girisli):
    gun = randevu.ilk_acik_gun(bilgi.bugun() + timedelta(days=2)).isoformat()
    veri = {"istasyon": 115, "arac": "otomobil", "plaka": "35 ABC 123", "tarih": gun, "saat": "09:00"}
    assert girisli.post("/api/randevu", json=veri | {"plaka": "2 ASD 23"}).status_code == 400
    assert "Geçmiş" in girisli.post("/api/randevu", json=veri | {"tarih": "2020-01-06"}).json()["hata"]
    k = {"kod": girisli.post("/api/randevu", json=veri).json()["kod"]}
    assert "35 ABC 123" in girisli.get("/hesabim").text
    assert girisli.post("/api/randevu/degistir", json=k | {"tarih": gun, "saat": "10:00"}).json()["saat"] == "10:00"
    assert girisli.post("/api/randevu/iptal", json=k).json()["durum"] == "iptal"


def test_baska_siteden_istek_reddedilir(girisli):
    assert girisli.post("/api/cikis", json={}, headers={"origin": "https://evil.example"}).status_code == 403
    assert girisli.post("/api/cikis", data={"a": "b"}).status_code == 403
    assert girisli.post("/api/cikis", json={}, headers={"origin": "http://testserver"}).status_code == 200
    assert girisli.get("/hesabim", follow_redirects=False).status_code == 303


def test_cerez_betikten_okunamaz(istemci):
    istemci.cookies.clear()
    c = istemci.post("/api/kayit", json=KISI).headers["set-cookie"].lower()
    istemci.cookies.clear()
    assert "httponly" in c and "samesite=lax" in c
    assert istemci.post("/api/kayit", json=KISI | {"eposta": "b@ornek.com", "onay": False}).status_code == 400


def test_giris_hiz_siniri(istemci):
    g = {"eposta": "yok@ornek.com", "sifre": "yanlis-sifre"}
    kod = [istemci.post("/api/giris", json=g).status_code for _ in range(7)]
    assert kod == [400] * 5 + [429] * 2


def test_sohbet_api(istemci):
    y = istemci.post("/api/sohbet", json={"mesaj": "arabamın muayenesi ne kadar"}).json()
    assert y["niyet"] == "ucret" and y["durum"]["arac"] == "otomobil"
    assert istemci.post("/api/sohbet", json={"mesaj": "x" * 301}).status_code == 422
    assert istemci.post("/api/sohbet", json={"mesaj": "   "}).status_code == 400
    assert istemci.post("/api/sohbet", json={"mesaj": "#yok"}).status_code == 200
    assert istemci.post("/api/sohbet", json={"mesaj": "🚗🚗 ' OR 1=1 --"}).status_code == 200
