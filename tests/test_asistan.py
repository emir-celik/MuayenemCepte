from datetime import date, timedelta

import pytest

from app import asistan, bilgi, randevu
from app.asistan import Durum
from app.model import model
from app.yan import YAN

BUGUN = date(2026, 12, 31)


class Sohbet:
    def __init__(self, bugun=BUGUN):
        self.durum, self.bugun = Durum(), bugun

    def __call__(self, metin):
        t = None if metin.startswith("#") else model().tahmin(metin)
        c = asistan.cevapla(metin, self.durum, t, self.bugun)
        self.durum = c.durum
        self.son = c
        return "\n".join(c.metin).replace("\u00a0", " ")


@pytest.fixture
def s():
    return Sohbet()


def test_ucret_sonra_arac(s):
    assert "Aracınızı seçin" in s("muayene ücreti ne kadar")
    c = s("motosiklet")
    assert "2.139,87 TL" in c and "gerekmez" in c and "hesaplanan" in c


def test_gecikme_hesabi(s):
    c = s("arabamın muayenesi 3 ay gecikti ne kadar öderim")
    assert "630,46 TL" in c and "5.421,53 TL" in c


def test_gecikme_adim_adim(s):
    assert "Kaç ay" in s("muayenem gecikti ne öderim")
    assert "Aracınız hangisi" in s("6 ay")
    assert "6 ay gecikme" in s("kamyon")


def test_erken_gecikme_sanilmaz(s):
    s("muayeneme 3 ay var erken yaptırabilir miyim")
    assert s.son.niyet == "erken" and s.durum.gecikme_ay is None


def test_elektrikli_egzoz(s):
    s("elektrikli arabanın muayene ücreti ne kadar")
    assert s.durum.elektrikli
    assert "gerekmez" in s("egzoz ölçümü gerekli mi")


def test_elektrikli_baska_araca_gecmez(s):
    s("elektrikli arabanın muayene ücreti ne kadar")
    assert "588,02" in s("kamyon ücreti ne kadar")


def test_istasyon(s):
    assert "Hangi ildesiniz" in s("en yakın istasyon nerede")
    assert "Manisa" in s("manisa") and s.son.niyet == "istasyon"


def test_konu_disi(s):
    s("bugün hava nasıl olacak")
    assert s.son.niyet == "konu_disi" and s.son.dugmeler


def test_randevu_akisi():
    s = Sohbet(bilgi.bugun())
    assert "Aracınız hangisi" in s("randevu almak istiyorum")
    assert "Hangi ilde" in s("otomobil")
    s("bartın")
    adres = [d.adres for d in s.son.dugmeler if d.adres and d.adres.startswith("/randevu")]
    assert adres and "arac=otomobil" in adres[0]


def test_randevu_uzak_ve_kapali_gun():
    b = bilgi.bugun()
    s = Sohbet(b)
    s("randevu almak istiyorum"), s("otomobil"), s("bartın")
    s.durum.tarih = b + timedelta(days=200)
    assert "En fazla" in s("#randevu_al")
    pazar = b + timedelta(days=(6 - b.weekday()) % 7 or 7)
    s.durum.tarih = pazar
    assert "Sonraki açık gün" in s("#randevu_al")


def test_bozuk_hafiza_temizlenir():
    d = Durum(arac="uzay gemisi", il="Atlantis", istasyon_id=-5, son_niyet="x").temizle()
    assert (d.arac, d.il, d.istasyon_id, d.son_niyet) == (None,) * 4


def test_her_konunun_cevabi_ve_kaynagi_var():
    etiket = set(model().etiketler) - {"konu_disi"}
    assert etiket == set(asistan.BASLIK) | {"selam", "tesekkur"} | set(YAN) - {"y_dil"}  # Yabancı dil kuralla bulunur.
    for k in asistan.BASLIK:
        for arac in (None, *bilgi.ARACLAR):
            c = asistan.cevapla("#" + k, Durum(arac=arac), None, bilgi.bugun())
            assert c.metin and all(m.strip() for m in c.metin)
            assert "None" not in " ".join(c.metin)
            assert all(d.mesaj or d.adres for d in c.dugmeler)


def test_dugme_mesajlari_dogru_konuya_gider():
    """Düğmeye basan kullanıcı başka bir konuya düşmemeli."""
    beklenen = {"Neler sorabilirim?": "y_yetenek", "Ön camım çatlak geçer mi?": "k_cam", "Hangi belgeler lazım?": "belgeler", "Muayenem gecikti ne öderim?": "gecikme", "Muayene ücreti ne kadar?": "ucret", "Ücret ne kadar?": "ucret",
                "Başkasının aracını götürebilir miyim?": "baskasi", "LPG'li araç için ne gerekli?": "lpg", "Muayene tarihimi nasıl öğrenirim?": "tarih_sorgu",
                "Ağır kusur ne demek?": "kusur", "Muayeneden kaldım ne yapacağım?": "tekrar", "Muayeneden önce ne yapmalıyım?": "hazirlik",
                "Muayene ne kadar sürer?": "sure", "Elektrikli otomobil ücreti ne kadar?": "ucret", "Manisa istasyonları": "istasyon", "Manisa için randevu almak istiyorum": "randevu_al"}
    for a in asistan.GENEL_ARAC:
        ad = bilgi.ARACLAR[a].ad.split(" / ")[0].split(" (")[0].lower()
        beklenen |= {f"{ad} ücreti ne kadar?": "ucret", f"{ad} muayenesi ne kadar sürer?": "sure", f"{ad} kaç yılda bir muayene olur?": "periyot",
                     f"{ad} için gecikme ücreti": "gecikme", f"{ad} için randevu": "randevu_al"}
    yanlis = {m: model().tahmin(m).niyet for m, n in beklenen.items() if model().tahmin(m).niyet != n}
    assert not yanlis


def test_rapor_alt_siniri():
    import json
    r = json.loads((bilgi.VERI.parent / "model" / "rapor.json").read_text(encoding="utf-8"))["sinav"]
    assert r["yazilan"]["alan_ici_dogruluk"] >= 0.88 and r["massive"]["konu_disi_yakalama"] >= 0.95 and r["sacma"]["konu_disi_yakalama"] >= 0.9


@pytest.mark.parametrize("metin,niyet", [("arabamın muayenesi ne kadar", "ucret"), ("muayene ne kadar?", "ucret"), ("muayene ne kadar sürer", "sure"),
                                         ("egzoz ölçümü ne kadar", "egzoz"), ("ehliyetimi kaybettim", "konu_disi"), ("ruhsatımı kaybettim", "ruhsat_kayip")])
def test_karisan_sorular(s, metin, niyet):
    s(metin)
    assert s.son.niyet == niyet


def test_randevuda_gun_ve_saat_soylenir(s):
    s("randevu almak istiyorum"), s("kamyon"), s("bartın"), s("cumartesi saat 10")
    assert s.son.niyet == "randevu_al" and s.durum.tarih == date(2027, 1, 2)
    s("cumartesi açık mı")
    assert s.son.niyet == "calisma_saati"


def test_periyot_turkce_harf(s):
    assert "Otomobil (hususi): ilk muayene" in s("arabam kaç yılda bir muayene olur")


def test_secili_istasyon_randevuda_korunur(s):
    s("akhisar istasyonu nerede"), s("Manisa için randevu almak istiyorum"), s("otomobil")
    assert bilgi.ISTASYONLAR[s.durum.istasyon_id]["ad"] == "Manisa Akhisar"
    s("manisa istasyonları")
    assert s.durum.istasyon_id is None


@pytest.mark.parametrize("metin", ["arabamda ceset var", "arabam kaza yaptı", "arabamda kedi var", "arabam uçtu", "kamyonum şarkı söylüyor", "traktör aşık oldu",
                                   "arabam çalındı", "manisa üzümü", "asdasd araba", "motorum ağlıyor", "arabam yandı"])
def test_alakasiz_cumleye_ucret_soylenmez(metin):
    for onceki in ([], ["muayene ücreti ne kadar"], ["randevu almak istiyorum"], ["muayenem gecikti ne öderim"]):
        s = Sohbet()
        for o in onceki:
            s(o)
        c = s(metin)
        assert s.son.niyet == "konu_disi" and "TL" not in c, (metin, onceki, c)


def test_acil_ve_kaza(s):
    assert "112" in s("arabamda ceset var")
    assert "Geçmiş olsun" in s("arabam kaza yaptı")
    assert "Geçmiş olsun" not in s("kazalı araç muayeneden geçer mi")


@pytest.mark.parametrize("metin", ["otomobil", "arabam", "elektrikli otomobil", "kamyon için"])
def test_yalniz_arac_yazinca_ucret(metin):
    s = Sohbet()
    s("muayene ücreti ne kadar")
    assert "TL" in s(metin)
