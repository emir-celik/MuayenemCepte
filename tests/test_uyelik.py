import pytest

from app import db, uyelik as u


def test_kayit_giris_cikis():
    a = u.kaydol("  Ayşe   Nur Öz ", " Ayse@Ornek.com ", "gizli-sifre1")
    assert u.uye(a)["ad"] == "Ayşe Nur Öz" and u.uye(a)["eposta"] == "ayse@ornek.com"
    b = u.giris("AYSE@ornek.com", "gizli-sifre1")
    u.cikis(a)
    assert u.uye(a) is None and u.uye(b) and u.uye(None) is None and u.uye("yanlis") is None


@pytest.mark.parametrize("ad,eposta,sifre", [("", "a@b.com", "gizli-sifre1"), ("Ali", "a@b", "gizli-sifre1"), ("Ali", "a b@c.com", "gizli-sifre1"),
                                             ("Ali", "a@b.com", "kisa1"), ("Ali", "a@b.com", "12345678"), ("Ali", "a@b.com", "aaaaaaaa"), ("<b>", "a@b.com", "gizli-sifre1")])
def test_hatali_kayit(ad, eposta, sifre):
    with pytest.raises(u.UyelikHatasi):
        u.kaydol(ad, eposta, sifre)


def test_ayni_eposta_ve_yanlis_sifre(uye_id):
    with pytest.raises(u.UyelikHatasi, match="hesap var"):
        u.kaydol("Başka Kişi", "DENEME@ornek.com", "gizli-sifre1")
    for e, s in (("deneme@ornek.com", "yanlis-sifre"), ("yok@ornek.com", "gizli-sifre1")):
        with pytest.raises(u.UyelikHatasi, match="yanlış"):
            u.giris(e, s)


def test_sifre_ve_anahtar_acik_saklanmaz(uye_id):
    a = u.giris("deneme@ornek.com", "gizli-sifre1")
    with db.baglan() as b:
        hepsi = str(b.execute("SELECT * FROM uyeler").fetchall()) + str(b.execute("SELECT * FROM oturumlar").fetchall())
    assert "gizli-sifre1" not in hepsi and a not in hepsi


def test_sifre_degisince_eski_oturum_kapanir(uye_id):
    a = u.giris("deneme@ornek.com", "gizli-sifre1")
    with pytest.raises(u.UyelikHatasi, match="yanlış"):
        u.sifre_degistir(uye_id, "yanlis-sifre", "yeni-sifre22")
    y = u.sifre_degistir(uye_id, "gizli-sifre1", "yeni-sifre22")
    assert u.uye(a) is None and u.uye(y) and u.giris("deneme@ornek.com", "yeni-sifre22")


def test_suresi_dolan_oturum(uye_id):
    a = u.giris("deneme@ornek.com", "gizli-sifre1")
    with db.baglan() as b:
        b.execute("UPDATE oturumlar SET bitis = now() - interval '1 second'")
    assert u.uye(a) is None


def test_hesap_silinince_her_sey_silinir(uye_id):
    u.sil(uye_id, "gizli-sifre1")
    with db.baglan() as b:
        assert [b.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("uyeler", "oturumlar", "randevular")] == [0, 0, 0]
