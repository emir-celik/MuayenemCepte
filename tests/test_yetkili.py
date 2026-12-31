from datetime import datetime, timedelta

import pytest

from app import araclarim, db, randevu, uyelik, yetkili as y
from app.bilgi import bugun, hesapla

SIFRE = "panel-sifre1"
MANISA, AKHISAR = 160, 157


def ekip():
    kim = {ad: y.calisan_ekle(None, "Deneme Kişi", ad, SIFRE, gorev, ist) for ad, gorev, ist in (("mudur", "yonetici", None), ("gorevli", "gorevli", MANISA), ("denetci", "denetci", MANISA), ("yabanci", "denetci", AKHISAR))}
    return kim, {ad: y.kim(y.giris(ad, SIFRE)) for ad in kim}


@pytest.fixture
def e(uye_id):
    kim, oturum = ekip()
    gun = randevu.ilk_acik_gun(bugun() + timedelta(days=1))
    r = randevu.olustur(uye_id, MANISA, "otomobil", "45 ASD 23", gun, "10:00")
    with db.baglan() as b:
        no = b.execute("SELECT id FROM randevular WHERE kod = %s", (r["kod"],)).fetchone()[0]
    return {"kim": kim, **oturum, "no": no, "gun": gun, "kod": r["kod"], "an": datetime.combine(gun, datetime.min.time()).replace(hour=10, minute=5), "uye": uye_id}


def kabul(e, **k):
    return y.geldi(e["gorevli"], e["no"], **{"gecikme_ay": 0, "egzoz": False, "tekrar": False, "odeme": "kart", "an": e["an"], **k})


def test_giris_sifre_ve_kapatma():
    kim, o = ekip()
    for ad, s in (("mudur", "yanlis"), ("yok", SIFRE)):
        with pytest.raises(y.YetkiliHatasi, match="yanlış"):
            y.giris(ad, s)
    a = y.giris("GOREVLI", SIFRE)
    y.calisan_durum(o["mudur"], kim["gorevli"], False)
    assert y.kim(a) is None and y.kim(None) is None
    with pytest.raises(y.YetkiliHatasi):
        y.giris("gorevli", SIFRE)
    with pytest.raises(y.YetkiliHatasi, match="Kendi"):
        y.calisan_durum(o["mudur"], kim["mudur"], False)
    a = y.giris("mudur", SIFRE)
    with pytest.raises(y.YetkiliHatasi, match="panelden değiştirilemez"):
        y.calisan_sifre(o["mudur"], kim["mudur"], "yeni-panel22")
    assert y.kim(a)
    a = y.giris("denetci", SIFRE)
    y.calisan_sifre(o["mudur"], kim["denetci"], "yeni-panel22")
    assert y.kim(a) is None and y.kim(y.giris("denetci", "yeni-panel22"))


def test_calisan_islemleri_yalniz_yoneticide():
    kim, o = ekip()
    for i in (lambda: y.calisan_ekle(o["gorevli"], "Yeni Kişi", "yeni", SIFRE, "yonetici", None), lambda: y.calisan_durum(o["gorevli"], kim["denetci"], False), lambda: y.calisan_sifre(o["denetci"], kim["mudur"], "ele-gecti1")):
        with pytest.raises(y.YetkiliHatasi, match="yönetici"):
            i()
    for v in (("A", "abc", SIFRE, "denetci", MANISA), ("Ali Can", "çğ", SIFRE, "denetci", MANISA), ("Ali Can", "ali", SIFRE, "patron", MANISA), ("Ali Can", "ali", SIFRE, "denetci", None), ("Ali Can", "ali", SIFRE, "denetci", 9999), ("Ali Can", "mudur", SIFRE, "yonetici", None)):
        with pytest.raises(y.YetkiliHatasi):
            y.calisan_ekle(o["mudur"], *v)
    assert len(y.calisanlar(o["mudur"])) == 4 and {c["istasyon_id"] for c in y.calisanlar(o["gorevli"])} == {MANISA}


def test_gorevli_baska_istasyonu_goremez(e):
    assert len(y.liste(e["gorevli"], e["gun"], e["gun"])["randevular"]) == 1
    assert y.liste(e["yabanci"], e["gun"], e["gun"], MANISA)["randevular"] == []
    for i in (lambda: y.geldi(e["yabanci"], e["no"], 0, False, False, "kart", e["an"]), lambda: y.gelmedi(e["yabanci"], e["no"], e["an"]), lambda: y.geri_al(e["yabanci"], e["no"]), lambda: y.hesap(e["yabanci"], e["no"], 0, False, False)):
        with pytest.raises(y.YetkiliHatasi, match="bulunamadı"):
            i()
    assert len(y.liste(e["mudur"], e["gun"], e["gun"])["randevular"]) == 1 and y.liste(e["mudur"], e["gun"], e["gun"], AKHISAR)["randevular"] == []
    with pytest.raises(y.YetkiliHatasi, match="31"):
        y.liste(e["mudur"], e["gun"], e["gun"] + timedelta(days=31))


def test_ucret_sunucuda_hesaplanir(e):
    h = hesapla("otomobil", e["gun"], 2)
    r = kabul(e, gecikme_ay=2, egzoz=True, odeme="nakit")
    assert r["asama"] == "iceride" and r["toplam"] == h["toplam"] and r["ucret"]["gecikme"] == h["gecikme"] and r["odeme_ad"] == "Nakit"
    o = y.rapor(e["mudur"], e["gun"], e["gun"])["ozet"]
    assert o["toplam"] == o["nakit"] == h["toplam"] and o["kart"] == 0 and o["iceride"] == 1
    r = y.geri_al(e["gorevli"], e["no"])
    assert r["asama"] == "bekliyor" and r["toplam"] == 0 and len(r["islemler"]) == 2


def test_gelis_kurallari(e):
    with pytest.raises(y.YetkiliHatasi, match="günü gelmeden"):
        kabul(e, an=e["an"] - timedelta(days=1))
    with pytest.raises(y.YetkiliHatasi, match="Ödeme"):
        kabul(e, odeme="")
    with pytest.raises(y.YetkiliHatasi, match="saati gelmeden"):
        y.gelmedi(e["gorevli"], e["no"], e["an"] - timedelta(hours=1))
    with pytest.raises(y.YetkiliHatasi, match="geldiğini"):
        y.sonuc_yaz(e["gorevli"], e["no"], "kusursuz", e["kim"]["denetci"], [], "", e["an"])
    assert y.gelmedi(e["gorevli"], e["no"], e["an"])["asama"] == "gelmedi"
    assert kabul(e)["asama"] == "iceride"  # Geç gelen araç yine kabul edilir.
    with pytest.raises(y.YetkiliHatasi, match="geldi olarak"):
        y.gelmedi(e["gorevli"], e["no"], e["an"])
    for i in (lambda: randevu.iptal(e["uye"], e["kod"]), lambda: randevu.degistir(e["uye"], e["kod"], e["gun"], "11:00")):
        with pytest.raises(randevu.RandevuHatasi, match="işlem yapmış"):
            i()


def test_sonuc_kusur_ve_denetleyen(e):
    kabul(e)
    s = lambda sonuc, d="denetci", k=(), a="": y.sonuc_yaz(e["gorevli"], e["no"], sonuc, e["kim"][d], list(k), a, e["an"])
    for v, m in ((("bilinmez",), "sonucunu"), (("agir",), "kusur"), (("agir", "denetci", ["diger"]), "açıklama"), (("kusursuz", "yabanci"), "Denetleyen"), (("kusursuz", "mudur"), "Denetleyen")):
        with pytest.raises(y.YetkiliHatasi, match=m):
            s(*v)
    r = s("agir", k=["lastik", "fren", "uydurma"], a="  Arka  fren zayıf ")
    assert r["asama"] == "kaldi" and r["kusur_ad"] == ["Fren", "Lastik ve jant"] and r["denetci"] == "Deneme Kişi" and r["aciklama"] == "Arka fren zayıf"
    o = y.rapor(e["mudur"], e["gun"], e["gun"])["ozet"]
    assert o["kaldi"] == 1 and {k["ad"] for k in o["kusurlar"]} == {"Fren", "Lastik ve jant"} and o["denetciler"][0]["kaldi"] == 1
    g = y.uye_gecmisi(e["uye"])
    assert g[0]["gecti"] is False and g[0]["kusurlar"] == ["Fren", "Lastik ve jant"] and "denetci" not in g[0]
    with pytest.raises(y.YetkiliHatasi, match="Önce sonucu"):
        kabul(e)
    assert y.geri_al(e["gorevli"], e["no"])["asama"] == "iceride"
    assert s("kusursuz", k=["fren"])["kusurlar"] == []


def test_kalan_aracin_ilk_tekrari_ucretsiz(e):
    kabul(e)
    y.sonuc_yaz(e["gorevli"], e["no"], "agir", e["kim"]["denetci"], ["fren"], "", e["an"])
    gun = randevu.ilk_acik_gun(e["gun"] + timedelta(days=5))
    r = randevu.olustur(e["uye"], MANISA, "otomobil", "45 ASD 23", gun, "10:00")
    r = next(x for x in y.liste(e["mudur"], gun, gun)["randevular"] if x["kod"] == r["kod"])
    assert r["tekrar_hakki"]
    r = y.geldi(e["gorevli"], r["id"], 4, False, True, "", datetime.combine(gun, e["an"].time()))
    assert r["toplam"] == 0 and r["odeme"] == "ucretsiz" and r["tekrar"]


def test_gecince_uyenin_arac_tarihi_yenilenir(e):
    araclarim.randevudan_ekle(e["uye"], "45 ASD 23", "otomobil")
    kabul(e)
    y.sonuc_yaz(e["gorevli"], e["no"], "hafif", e["kim"]["denetci"], ["cam"], "", e["an"])
    assert araclarim.listele(e["uye"])[0]["tarihler"]["muayene"]["tarih"][:4] == str(e["gun"].year + 2)


def test_uye_silinince_ucret_kaydi_kisisiz_kalir(e):
    kabul(e)
    y.sonuc_yaz(e["gorevli"], e["no"], "agir", e["kim"]["denetci"], ["diger"], "Ahmet Bey aradı", e["an"])
    uyelik.sil(e["uye"], "gizli-sifre1")
    r = y.liste(e["mudur"], e["gun"], e["gun"])["randevular"][0]
    assert r["toplam"] > 0 and r["ad"] == "Hesabı yok" and r["aciklama"] == "" and e["kod"] != r["kod"] and "45" not in r["plaka"]


def test_panel_api(istemci, e):
    istemci.cookies.clear()
    assert "Yetkili girişi" in istemci.get("/yetkili").text
    q = f"bas={e['gun']}&bit={e['gun']}"
    for a in ("randevular?" + q, "rapor?" + q, "calisanlar"):
        assert istemci.get("/api/yetkili/" + a).status_code == 401
    # Üye oturumu panelde işe yaramaz.
    istemci.cookies.set("oturum", uyelik.giris("deneme@ornek.com", "gizli-sifre1"))
    assert istemci.get("/api/yetkili/calisanlar").status_code == 401
    istemci.cookies.clear()
    c = istemci.post("/api/yetkili/giris", json={"kullanici": "gorevli", "sifre": SIFRE})
    assert c.status_code == 200 and "HttpOnly" in c.headers["set-cookie"] and "strict" in c.headers["set-cookie"].lower()
    s = istemci.get("/yetkili")
    assert "Manisa Merkez" in s.text and "Yeni çalışan ekle" not in s.text and s.headers["cache-control"] == "no-store"
    j = istemci.get(f"/api/yetkili/randevular?{q}&istasyon={AKHISAR}").json()
    assert [r["plaka"] for r in j["randevular"]] == ["45 ASD 23"] and "deneme@ornek.com" not in str(j)
    assert istemci.get("/api/yetkili/rapor?" + q).json()["ozet"]["randevu"] == 1
    assert istemci.get(f"/api/yetkili/hesap?id={e['no']}&gecikme_ay=1").json()["gecikme"] > 0
    assert istemci.post("/api/yetkili/geldi", json={"id": e["no"], "gecikme_ay": -1, "egzoz": False, "tekrar": False}).status_code == 422
    assert istemci.post("/api/yetkili/calisan", json={"ad": "Ali Can", "kullanici": "ali", "sifre": SIFRE, "gorev": "yonetici"}).status_code == 400
    istemci.post("/api/yetkili/cikis", json={})
    assert istemci.get("/api/yetkili/calisanlar").status_code == 401


def test_giris_denemesi_sinirli(istemci):
    k = [istemci.post("/api/yetkili/giris", json={"kullanici": "yok", "sifre": "x"}).status_code for _ in range(7)]
    assert k[0] == 400 and k[-1] == 429


def test_sonuc_bir_gun_sonra_kilitlenir(e):
    kabul(e)
    yaz = lambda an: y.sonuc_yaz(e["gorevli"], e["no"], "kusursuz", e["kim"]["denetci"], [], "", an)
    assert yaz(e["an"])["kilitli"] is False
    assert y.geri_al(e["gorevli"], e["no"], e["an"] + timedelta(hours=23, minutes=59))["asama"] == "iceride"
    yaz(e["an"])
    for kisi in ("gorevli", "mudur"):
        with pytest.raises(y.YetkiliHatasi, match="1 gün"):
            y.geri_al(e[kisi], e["no"], e["an"] + timedelta(days=1))
    with pytest.raises(y.YetkiliHatasi, match="1 gün"):
        yaz(e["an"] + timedelta(days=1))
    with db.baglan() as b:
        b.execute("UPDATE randevular SET sonuc_an = %s WHERE id = %s", (datetime.now() - timedelta(days=2), e["no"]))
    r = y.liste(e["gorevli"], e["gun"], e["gun"])["randevular"][0]
    assert r["kilitli"] is True and r["sonuc"] == "kusursuz"
