"""Yetkili paneli: giriş, randevu takibi, muayene sonucu, ücret ve çalışanlar."""

import re
import secrets
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from getpass import getpass

import psycopg
from psycopg.rows import dict_row

from app.bilgi import ARACLAR, ISTASYONLAR, ay_ekle, hesapla, para, simdi, sonraki_muayene
from app.db import baglan, hazirla
from app.hata import KullaniciHatasi
from app.uyelik import _SAHTE, _dogru, _ozet, _sakla, _sifre_denetle

OTURUM = timedelta(hours=12)
GOREV = {"yonetici": "Yönetici", "gorevli": "İstasyon görevlisi", "denetci": "Denetçi"}
SONUC = {"kusursuz": "Geçti", "hafif": "Geçti, hafif kusurlu", "agir": "Kaldı, ağır kusurlu", "emniyetsiz": "Kaldı, emniyetsiz"}
GECTI = ("kusursuz", "hafif")
ODEME = {"nakit": "Nakit", "kart": "Kart", "ucretsiz": "Ücretsiz"}
# Panelde seçilen kısa başlıklar. Resmî kusur kodu değildir.
KUSUR = {
    "fren": "Fren", "direksiyon": "Direksiyon", "lastik": "Lastik ve jant", "suspansiyon": "Süspansiyon ve aks", "far": "Far ve lambalar",
    "egzoz": "Egzoz ölçümü", "cam": "Cam, ayna, silecek", "sasi": "Şasi ve gövde", "kacak": "Yağ, yakıt veya gaz kaçağı", "kemer": "Emniyet kemeri ve koltuk",
    "elektrik": "Elektrik ve korna", "plaka": "Plaka ve belge", "ekipman": "Zorunlu ekipman", "tadilat": "Onaysız değişiklik", "diger": "Diğer",
}
EN_COK_GUN = 31
# Girilen sonuç bu süre dolunca kilitlenir; yönetici de değiştiremez.
SONUC_KILIDI = timedelta(days=1)


class YetkiliHatasi(KullaniciHatasi):
    pass


# --- Giriş ---

def giris(kullanici: str, sifre: str) -> str:
    with baglan() as b:
        y = b.execute("SELECT id, sifre FROM yetkililer WHERE kullanici = %s AND etkin", (kullanici.strip().lower(),)).fetchone()
        if not _dogru(sifre, y[1] if y else _SAHTE) or not y:
            raise YetkiliHatasi("Kullanıcı adı veya şifre yanlış.")
        anahtar = secrets.token_urlsafe(32)
        b.execute("DELETE FROM yetkili_oturumlar WHERE bitis < now()")
        b.execute("INSERT INTO yetkili_oturumlar (ozet, yetkili_id, bitis) VALUES (%s, %s, now() + %s)", (_ozet(anahtar), y[0], OTURUM))
        return anahtar


def kim(anahtar: str | None) -> dict | None:
    if not anahtar:
        return None
    with baglan() as b:
        b.row_factory = dict_row
        y = b.execute("SELECT y.id, y.ad, y.kullanici, y.gorev, y.istasyon_id FROM yetkili_oturumlar o JOIN yetkililer y ON y.id = o.yetkili_id "
                      "WHERE o.ozet = %s AND o.bitis > now() AND y.etkin", (_ozet(anahtar),)).fetchone()
    return y and {**y, "gorev_ad": GOREV[y["gorev"]], "istasyon": ISTASYONLAR[y["istasyon_id"]]["ad"] if y["istasyon_id"] else "Bütün istasyonlar"}


def cikis(anahtar: str) -> None:
    with baglan() as b:
        b.execute("DELETE FROM yetkili_oturumlar WHERE ozet = %s", (_ozet(anahtar),))


# --- Randevular ---

def _asama(r: dict) -> str:
    if r["durum"] == "iptal":
        return "iptal"
    if r["sonuc"]:
        return "gecti" if r["sonuc"] in GECTI else "kaldi"
    return {"geldi": "iceride", "gelmedi": "gelmedi"}.get(r["gelis"], "bekliyor")


def _kilitli(r: dict, an: datetime) -> bool:
    return bool(r["sonuc"] and r["sonuc_an"]) and an - r["sonuc_an"] >= SONUC_KILIDI


def _kilit_denetle(r: dict, an: datetime) -> None:
    if _kilitli(r, an):
        raise YetkiliHatasi("Sonuç girileli 1 gün geçti, artık değiştirilemez.")


def _saat(an: datetime | None) -> str:
    return f"{an:%d.%m.%Y %H:%M}" if an else ""


def _satir(r: dict, islemler: list[dict]) -> dict:
    ucret = {k: float(r["u_" + k]) for k in ("muayene", "gecikme", "egzoz")}
    return {"id": r["id"], "kod": r["kod"], "plaka": r["plaka"] or "Silinmiş kayıt", "ad": r["uye_ad"] or "Hesabı yok", "arac": r["arac"], "arac_ad": ARACLAR[r["arac"]].ad,
            "istasyon_id": r["istasyon_id"], "istasyon": ISTASYONLAR[r["istasyon_id"]]["ad"], "tarih": r["tarih"].isoformat(), "saat": f"{r['saat']:%H:%M}",
            "asama": _asama(r), "gelis_an": _saat(r["gelis_an"]), "sonuc": r["sonuc"], "sonuc_ad": SONUC.get(r["sonuc"], ""), "sonuc_an": _saat(r["sonuc_an"]), "kilitli": _kilitli(r, simdi()),
            "denetci_id": r["denetci_id"], "denetci": r["denetci_ad"] or "", "kusurlar": r["kusurlar"], "kusur_ad": [KUSUR[k] for k in r["kusurlar"]], "aciklama": r["aciklama"],
            "tekrar": r["tekrar"], "tekrar_hakki": r["tekrar_hakki"], "gecikme_ay": r["gecikme_ay"], "ucret": ucret, "toplam": round(sum(ucret.values()), 2),
            "odeme": r["odeme"], "odeme_ad": ODEME.get(r["odeme"], ""), "alindi": f"{r['olusturma']:%d.%m.%Y}", "islemler": islemler}


# Son bir ay içinde kalan aracın ilk tekrarı ücretsizdir; panel bunu kendisi önerir.
_SORGU = """SELECT r.*, u.ad AS uye_ad, d.ad AS denetci_ad, EXISTS (
    SELECT 1 FROM randevular e WHERE e.plaka = r.plaka AND e.plaka <> '' AND e.id <> r.id AND NOT e.tekrar AND e.sonuc IN ('agir', 'emniyetsiz')
        AND e.tarih <= r.tarih AND e.tarih >= r.tarih - interval '1 month'
        AND NOT EXISTS (SELECT 1 FROM randevular t WHERE t.plaka = r.plaka AND t.id <> r.id AND t.tekrar AND t.tarih BETWEEN e.tarih AND r.tarih)) AS tekrar_hakki
FROM randevular r LEFT JOIN uyeler u ON u.id = r.uye_id LEFT JOIN yetkililer d ON d.id = r.denetci_id """


def _satirlar(b: psycopg.Connection, kosul: str, veri: tuple) -> list[dict]:
    b.row_factory = dict_row
    l = b.execute(_SORGU + kosul, veri).fetchall()
    gecmis = defaultdict(list)
    for i in b.execute("SELECT i.randevu_id, i.an, i.islem, y.ad FROM randevu_islemleri i JOIN yetkililer y ON y.id = i.yetkili_id WHERE i.randevu_id = ANY(%s) ORDER BY i.id", ([r["id"] for r in l],)):
        gecmis[i["randevu_id"]].append({"an": _saat(i["an"]), "kim": i["ad"], "islem": i["islem"]})
    return [_satir(r, gecmis[r["id"]]) for r in l]


def _istasyon(y: dict, istasyon: int | None) -> int | None:
    """Görevli hangi istasyonu isterse istesin yalnız kendininkini görür."""
    if y["gorev"] != "yonetici":
        return y["istasyon_id"]
    if istasyon is not None and istasyon not in ISTASYONLAR:
        raise YetkiliHatasi("İstasyon bulunamadı.")
    return istasyon


def _grup(l: list[dict], alan: str) -> list[dict]:
    g = defaultdict(list)
    for r in l:
        if r[alan]:
            g[r[alan]].append(r)
    return sorted(({"ad": k, **_say(v)} for k, v in g.items()), key=lambda x: (-x["toplam"], x["ad"]))


def _say(l: list[dict]) -> dict:
    a = Counter(r["asama"] for r in l)
    return {"randevu": len(l) - a["iptal"], **{k: a[k] for k in ("bekliyor", "iceride", "gecti", "kaldi", "gelmedi", "iptal")},
            "toplam": round(sum(r["toplam"] for r in l), 2)}


def ozetle(l: list[dict]) -> dict:
    return {**_say(l), **{k: round(sum(r["ucret"][k] for r in l), 2) for k in ("muayene", "gecikme", "egzoz")},
            **{o: round(sum(r["toplam"] for r in l if r["odeme"] == o), 2) for o in ("nakit", "kart")},
            "kusurlar": [{"ad": KUSUR[k], "adet": n} for k, n in Counter(k for r in l if r["asama"] == "kaldi" for k in r["kusurlar"]).most_common()],
            "denetciler": _grup(l, "denetci"), "istasyonlar": _grup(l, "istasyon"), "araclar": _grup(l, "arac_ad")}


def liste(y: dict, bas: date, bit: date, istasyon: int | None = None) -> dict:
    if bit < bas:
        raise YetkiliHatasi("Bitiş günü başlangıçtan önce olamaz.")
    if (bit - bas).days >= EN_COK_GUN:
        raise YetkiliHatasi(f"En çok {EN_COK_GUN} günlük aralık seçilebilir.")
    i = _istasyon(y, istasyon)
    with baglan() as b:
        l = _satirlar(b, "WHERE r.tarih BETWEEN %s AND %s AND (%s::int IS NULL OR r.istasyon_id = %s) ORDER BY r.tarih, r.saat, r.istasyon_id, r.sira", (bas, bit, i, i))
    return {"randevular": l, "ozet": ozetle(l), "an": f"{simdi():%Y-%m-%dT%H:%M}"}


def rapor(y: dict, bas: date, bit: date, istasyon: int | None = None) -> dict:
    return {"ozet": liste(y, bas, bit, istasyon)["ozet"]}


def _kilitle(b: psycopg.Connection, y: dict, no: int) -> dict:
    b.row_factory = dict_row
    r = b.execute("SELECT * FROM randevular WHERE id = %s FOR UPDATE", (no,)).fetchone()
    if not r or (y["gorev"] != "yonetici" and r["istasyon_id"] != y["istasyon_id"]):
        raise YetkiliHatasi("Randevu bulunamadı.")
    if r["durum"] == "iptal":
        raise YetkiliHatasi("Bu randevu iptal edilmiş.")
    return r


def _yaz(b: psycopg.Connection, y: dict, no: int, an: datetime, islem: str) -> dict:
    b.execute("INSERT INTO randevu_islemleri (randevu_id, yetkili_id, an, islem) VALUES (%s, %s, %s, %s)", (no, y["id"], an, islem))
    return _satirlar(b, "WHERE r.id = %s", (no,))[0]


def hesap(y: dict, no: int, gecikme_ay: int, egzoz: bool, tekrar: bool, an: datetime | None = None) -> dict:
    with baglan() as b:
        return _ucret(_kilitle(b, y, no), gecikme_ay, egzoz, tekrar, (an or simdi()).date())


def _ucret(r: dict, gecikme_ay: int, egzoz: bool, tekrar: bool, gun: date) -> dict:
    h = hesapla(r["arac"], max(gun, r["tarih"]), 0 if tekrar else gecikme_ay, egzoz_gecerli=not egzoz)
    if tekrar:
        h["muayene"] = h["gecikme"] = 0.0
    return {k: h[k] for k in ("muayene", "gecikme", "egzoz")} | {"toplam": round(h["muayene"] + h["gecikme"] + h["egzoz"], 2), "egzoz_var": ARACLAR[r["arac"]].egzoz}


def geldi(y: dict, no: int, gecikme_ay: int, egzoz: bool, tekrar: bool, odeme: str, an: datetime | None = None) -> dict:
    """Aracı kabul eder ve alınan ücreti yazar. Tutarı panel değil sunucu hesaplar."""
    an = an or simdi()
    with baglan() as b:
        r = _kilitle(b, y, no)
        if r["tarih"] > an.date():
            raise YetkiliHatasi("Randevu günü gelmeden kayıt açılamaz.")
        if r["sonuc"]:
            raise YetkiliHatasi("Sonuç girilmiş. Önce sonucu silin.")
        u = _ucret(r, gecikme_ay, egzoz, tekrar, an.date())
        if u["toplam"] and odeme not in ("nakit", "kart"):
            raise YetkiliHatasi("Ödemenin nasıl alındığını seçin.")
        odeme = odeme if u["toplam"] else "ucretsiz"
        b.execute("UPDATE randevular SET gelis = 'geldi', gelis_an = COALESCE(CASE WHEN gelis = 'geldi' THEN gelis_an END, %s), gecikme_ay = %s, tekrar = %s, u_muayene = %s, u_gecikme = %s, u_egzoz = %s, odeme = %s WHERE id = %s",
                  (an, 0 if tekrar else gecikme_ay, tekrar, u["muayene"], u["gecikme"], u["egzoz"], odeme, no))
        return _yaz(b, y, no, an, f"{'Kayıt düzeltildi' if r['gelis'] == 'geldi' else 'Araç geldi'}, " + (f"{para(u['toplam'])} {ODEME[odeme].lower()}" if u["toplam"] else "ücretsiz"))


def gelmedi(y: dict, no: int, an: datetime | None = None) -> dict:
    an = an or simdi()
    with baglan() as b:
        r = _kilitle(b, y, no)
        if r["gelis"] == "geldi":
            raise YetkiliHatasi("Bu araç geldi olarak kayıtlı. Önce kaydı geri alın.")
        if datetime.combine(r["tarih"], r["saat"]) > an:
            raise YetkiliHatasi("Randevu saati gelmeden gelmedi yazılamaz.")
        b.execute("UPDATE randevular SET gelis = 'gelmedi', gelis_an = %s WHERE id = %s", (an, no))
        return _yaz(b, y, no, an, "Gelmedi yazıldı")


def geri_al(y: dict, no: int, an: datetime | None = None) -> dict:
    """Son adımı geri alır: önce sonuç, sonra geliş ve ücret kaydı."""
    an = an or simdi()
    with baglan() as b:
        r = _kilitle(b, y, no)
        _kilit_denetle(r, an)
        if r["sonuc"]:
            b.execute("UPDATE randevular SET sonuc = NULL, sonuc_an = NULL, denetci_id = NULL, kusurlar = '{}', aciklama = '' WHERE id = %s", (no,))
            islem = f"Sonuç silindi ({SONUC[r['sonuc']]})"
        elif r["gelis"]:
            b.execute("UPDATE randevular SET gelis = NULL, gelis_an = NULL, gecikme_ay = 0, tekrar = false, u_muayene = 0, u_gecikme = 0, u_egzoz = 0, odeme = NULL WHERE id = %s", (no,))
            islem = "Geliş kaydı geri alındı" + (f" ({para(float(r['u_muayene'] + r['u_gecikme'] + r['u_egzoz']))})" if r["gelis"] == "geldi" else "")
        else:
            raise YetkiliHatasi("Geri alınacak bir işlem yok.")
        return _yaz(b, y, no, an, islem)


def sonuc_yaz(y: dict, no: int, sonuc: str, denetci: int, kusurlar: list[str], aciklama: str, an: datetime | None = None) -> dict:
    an, aciklama = an or simdi(), " ".join(aciklama.split())
    kusurlar = [k for k in KUSUR if k in kusurlar]
    if sonuc not in SONUC:
        raise YetkiliHatasi("Muayene sonucunu seçin.")
    if sonuc == "kusursuz":
        kusurlar = []
    elif not kusurlar:
        raise YetkiliHatasi("En az bir kusur seçin.")
    if "diger" in kusurlar and len(aciklama) < 3:
        raise YetkiliHatasi("Diğer seçildiğinde kusuru açıklamaya yazın.")
    with baglan() as b:
        r = _kilitle(b, y, no)
        _kilit_denetle(r, an)
        if r["gelis"] != "geldi":
            raise YetkiliHatasi("Önce aracın geldiğini kaydedin.")
        d = b.execute("SELECT ad FROM yetkililer WHERE id = %s AND (id = %s OR (etkin AND gorev <> 'yonetici' AND istasyon_id = %s))", (denetci, r["denetci_id"], r["istasyon_id"])).fetchone()
        if not d:
            raise YetkiliHatasi("Denetleyen çalışanı seçin.")
        b.execute("UPDATE randevular SET sonuc = %s, sonuc_an = %s, denetci_id = %s, kusurlar = %s, aciklama = %s, durum = 'gecti' WHERE id = %s", (sonuc, an, denetci, kusurlar, aciklama, no))
        if sonuc in GECTI and r["uye_id"]:
            b.execute("UPDATE araclar SET muayene = %s WHERE uye_id = %s AND plaka = %s", (sonraki_muayene(r["arac"], son=an.date()), r["uye_id"], r["plaka"]))
        return _yaz(b, y, no, an, f"{SONUC[sonuc]}. Denetleyen: {d['ad']}" + (f". Kusur: {', '.join(KUSUR[k] for k in kusurlar)}" if kusurlar else ""))


# --- Çalışanlar ---

def calisanlar(y: dict) -> list[dict]:
    with baglan() as b:
        b.row_factory = dict_row
        l = b.execute("SELECT id, ad, kullanici, gorev, istasyon_id, etkin FROM yetkililer WHERE %s OR istasyon_id = %s ORDER BY NOT etkin, gorev <> 'yonetici', istasyon_id, ad",
                      (y["gorev"] == "yonetici", y["istasyon_id"])).fetchall()
    return [{**c, "gorev_ad": GOREV[c["gorev"]], "istasyon": ISTASYONLAR[c["istasyon_id"]]["ad"] if c["istasyon_id"] else "Bütün istasyonlar"} for c in l]


def _yonetici(y: dict) -> None:
    if y["gorev"] != "yonetici":
        raise YetkiliHatasi("Bu işlemi yalnız yönetici yapabilir.")


def calisan_ekle(y: dict | None, ad: str, kullanici: str, sifre: str, gorev: str, istasyon: int | None) -> int:
    if y:
        _yonetici(y)
    ad, kullanici = " ".join(ad.split()), kullanici.strip().lower()
    if len(ad) < 2 or not re.fullmatch(r"[^\W\d_][^\d_<>@/]*", ad):
        raise YetkiliHatasi("Çalışanın adını ve soyadını yazın.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,29}", kullanici):
        raise YetkiliHatasi("Kullanıcı adı 3-30 karakter olmalı. Türkçe harf ve boşluk kullanmayın.")
    if gorev not in GOREV:
        raise YetkiliHatasi("Görevi seçin.")
    if gorev == "yonetici":
        istasyon = None
    elif istasyon not in ISTASYONLAR:
        raise YetkiliHatasi("Çalışanın istasyonunu seçin.")
    _sifre_denetle(sifre)
    try:
        with baglan() as b:
            return b.execute("INSERT INTO yetkililer (ad, kullanici, sifre, gorev, istasyon_id) VALUES (%s, %s, %s, %s, %s) RETURNING id", (ad, kullanici, _sakla(sifre), gorev, istasyon)).fetchone()[0]
    except psycopg.errors.UniqueViolation as h:
        raise YetkiliHatasi("Bu kullanıcı adı alınmış.") from h


def calisan_durum(y: dict, no: int, etkin: bool) -> None:
    """Çalışan silinmez, girişi kapatılır; eski muayenelerde adı kalır."""
    _yonetici(y)
    if no == y["id"]:
        raise YetkiliHatasi("Kendi girişinizi kapatamazsınız.")
    with baglan() as b:
        if not b.execute("UPDATE yetkililer SET etkin = %s WHERE id = %s", (etkin, no)).rowcount:
            raise YetkiliHatasi("Çalışan bulunamadı.")
        if not etkin:
            b.execute("DELETE FROM yetkili_oturumlar WHERE yetkili_id = %s", (no,))


def _sifre_koy(b: psycopg.Connection, no: int, sifre: str) -> None:
    b.execute("UPDATE yetkililer SET sifre = %s WHERE id = %s", (_sakla(sifre), no))
    b.execute("DELETE FROM yetkili_oturumlar WHERE yetkili_id = %s", (no,))


def calisan_sifre(y: dict, no: int, yeni: str) -> None:
    _yonetici(y)
    _sifre_denetle(yeni)
    with baglan() as b:
        if not (c := b.execute("SELECT gorev FROM yetkililer WHERE id = %s", (no,)).fetchone()):
            raise YetkiliHatasi("Çalışan bulunamadı.")
        if c[0] == "yonetici":
            raise YetkiliHatasi("Yöneticinin şifresi panelden değiştirilemez.")
        _sifre_koy(b, no, yeni)


def uye_gecmisi(uye_id: int) -> list[dict]:
    """Üyenin göreceği sonuçlar. Denetleyenin adı ve iç kayıtlar verilmez."""
    with baglan() as b:
        b.row_factory = dict_row
        l = b.execute("SELECT * FROM randevular WHERE uye_id = %s AND sonuc IS NOT NULL ORDER BY tarih DESC, saat DESC", (uye_id,)).fetchall()
    return [{"tarih": r["tarih"].isoformat(), "plaka": r["plaka"], "arac": r["arac"], "arac_ad": ARACLAR[r["arac"]].ad, "istasyon": ISTASYONLAR[r["istasyon_id"]]["ad"],
             "gecti": r["sonuc"] in GECTI, "sonuc": r["sonuc"], "sonuc_ad": SONUC[r["sonuc"]], "kusurlar": [KUSUR[k] for k in r["kusurlar"]], "aciklama": r["aciklama"],
             "toplam": float(r["u_muayene"] + r["u_gecikme"] + r["u_egzoz"]), "istasyon_id": r["istasyon_id"], "son_tekrar": ay_ekle(r["sonuc_an"].date(), 1).isoformat()} for r in l]


if __name__ == "__main__":
    # Yönetici ekler; kullanıcı adı bir yöneticininse yalnız şifresini yeniler: python -m app.yetkili kullanici "Ad Soyad"
    if len(sys.argv) != 3:
        sys.exit('Kullanım: python -m app.yetkili kullanici "Ad Soyad"')
    hazirla()
    try:
        yeni = getpass("Şifre: ")
        with baglan() as b:
            if var := b.execute("SELECT id FROM yetkililer WHERE kullanici = %s AND gorev = 'yonetici'", (sys.argv[1].strip().lower(),)).fetchone():
                _sifre_denetle(yeni)
                _sifre_koy(b, var[0], yeni)
        if not var:
            calisan_ekle(None, sys.argv[2], sys.argv[1], yeni, "yonetici", None)
    except KullaniciHatasi as h:
        sys.exit(str(h))
    print("Şifre yenilendi." if var else "Yönetici eklendi. Panel: /yetkili")
