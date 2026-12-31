"""Randevu kuralları. Gerçek istasyon takvimiyle bağlantısı yoktur."""

import secrets
from datetime import date, datetime, time, timedelta

import psycopg
from psycopg.rows import dict_row

from app.bilgi import ARACLAR, ISTASYONLAR, simdi
from app.db import baglan
from app.hata import KullaniciHatasi
from app.plaka import duzelt as plaka_duzelt

KAPASITE = 3
UFUK_GUN = 45
EN_COK_ETKIN = 5
SAATLER = [time(8, 30)] + [time(s, d) for s in range(9, 17) for d in (0, 30)] + [time(17, 0)]
_ALFABE = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
_SABIT_TATIL = {(1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)}
# Dinî bayramlar her yıl değişir; yeni yıl için eklenmeli.
_BAYRAM = {date(2027, 3, 9), date(2027, 3, 10), date(2027, 3, 11),
           date(2027, 5, 16), date(2027, 5, 17), date(2027, 5, 18), date(2027, 5, 19)}


class RandevuHatasi(KullaniciHatasi):
    pass


def kapali_neden(gun: date) -> str | None:
    if gun.weekday() == 6:
        return "Pazar günü randevu verilmiyor."
    if (gun.month, gun.day) in _SABIT_TATIL or gun in _BAYRAM:
        return "Bu gün resmî tatil."
    return None


def gun_dogrula(gun: date, an: datetime) -> None:
    if gun < an.date():
        raise RandevuHatasi("Geçmiş bir gün seçilemez.")
    if gun > an.date() + timedelta(days=UFUK_GUN):
        raise RandevuHatasi(f"En fazla {UFUK_GUN} gün sonrası seçilebilir.")
    if neden := kapali_neden(gun):
        raise RandevuHatasi(neden)


def ilk_acik_gun(gun: date) -> date:
    while kapali_neden(gun):
        gun += timedelta(days=1)
    return gun


def bos_saatler(istasyon_id: int, gun: date, an: datetime | None = None) -> list[str]:
    an = an or simdi()
    if istasyon_id not in ISTASYONLAR:
        raise RandevuHatasi("İstasyon bulunamadı.")
    gun_dogrula(gun, an)
    with baglan() as b:
        dolu = dict(b.execute("SELECT saat, count(*) FROM randevular WHERE istasyon_id = %s AND tarih = %s AND durum = 'etkin' GROUP BY saat",
                              (istasyon_id, gun)).fetchall())
    return [s.strftime("%H:%M") for s in SAATLER if dolu.get(s, 0) < KAPASITE and datetime.combine(gun, s) > an]


def takvim(istasyon_id: int, an: datetime | None = None) -> list[dict]:
    """Önümüzdeki günler ve her günün boş yer sayısı."""
    an = an or simdi()
    if istasyon_id not in ISTASYONLAR:
        raise RandevuHatasi("İstasyon bulunamadı.")
    with baglan() as b:
        dolu = {(t, s): n for t, s, n in b.execute(
            "SELECT tarih, saat, count(*) FROM randevular WHERE istasyon_id = %s AND durum = 'etkin' AND tarih >= %s GROUP BY tarih, saat", (istasyon_id, an.date()))}
    gunler = []
    for i in range(UFUK_GUN + 1):
        g = an.date() + timedelta(days=i)
        neden = kapali_neden(g)
        bos = 0 if neden else sum(KAPASITE - dolu.get((g, s), 0) for s in SAATLER if datetime.combine(g, s) > an)
        gunler.append({"tarih": g.isoformat(), "bos": bos, "neden": neden or (None if bos else "Boş yer kalmadı.")})
    return gunler


def _saat(saat: str, gun: date, an: datetime) -> time:
    s = next((x for x in SAATLER if x.strftime("%H:%M") == saat), None)
    if s is None or datetime.combine(gun, s) <= an:
        raise RandevuHatasi("Bu saat seçilemez. Listeden başka bir saat seçin.")
    return s


def _bos_sira(b: psycopg.Connection, istasyon_id: int, gun: date, s: time) -> int:
    # Aynı saat için gelen istekler sıraya girer; böylece kapasite aşılmaz.
    b.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"{istasyon_id}|{gun}|{s}",))
    dolu = {r["sira"] for r in b.execute("SELECT sira FROM randevular WHERE istasyon_id = %s AND tarih = %s AND saat = %s AND durum = 'etkin'", (istasyon_id, gun, s))}
    bos = [n for n in range(1, KAPASITE + 1) if n not in dolu]
    if not bos:
        raise RandevuHatasi("Bu saat az önce doldu. Başka bir saat seçin.")
    return bos[0]


def _gecmisi_kapat(b: psycopg.Connection, plaka: str, an: datetime) -> None:
    b.execute("UPDATE randevular SET durum = 'gecti' WHERE plaka = %s AND durum = 'etkin' AND tarih + saat <= %s", (plaka, an))


def _goster(r: dict) -> dict:
    return {"kod": r["kod"], "plaka": r["plaka"], "arac": r["arac"], "arac_ad": ARACLAR[r["arac"]].ad, "istasyon": ISTASYONLAR[r["istasyon_id"]],
            "tarih": r["tarih"].isoformat(), "saat": r["saat"].strftime("%H:%M"), "durum": r["durum"], "gelis": r["gelis"], "sonuc": r["sonuc"]}


def olustur(uye_id: int, istasyon_id: int, arac: str, plaka: str, gun: date, saat: str, an: datetime | None = None) -> dict:
    an = an or simdi()
    plaka = plaka_duzelt(plaka)
    if istasyon_id not in ISTASYONLAR or arac not in ARACLAR:
        raise RandevuHatasi("İstasyon veya araç türü bulunamadı.")
    gun_dogrula(gun, an)
    s = _saat(saat, gun, an)
    kod = "".join(secrets.choice(_ALFABE) for _ in range(8))
    try:
        with baglan() as b:
            b.row_factory = dict_row
            _gecmisi_kapat(b, plaka, an)
            b.execute("SELECT 1 FROM uyeler WHERE id = %s FOR UPDATE", (uye_id,))
            if b.execute("SELECT count(*) AS n FROM randevular WHERE uye_id = %s AND durum = 'etkin' AND tarih + saat > %s", (uye_id, an)).fetchone()["n"] >= EN_COK_ETKIN:
                raise RandevuHatasi(f"Aynı anda en çok {EN_COK_ETKIN} randevunuz olabilir.")
            sira = _bos_sira(b, istasyon_id, gun, s)
            return _goster(b.execute("INSERT INTO randevular (kod, uye_id, plaka, arac, istasyon_id, tarih, saat, sira) VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                                     (kod, uye_id, plaka, arac, istasyon_id, gun, s, sira)).fetchone())
    except psycopg.errors.UniqueViolation as h:
        if h.diag.constraint_name == "randevu_plaka":
            raise RandevuHatasi("Bu plakanın zaten bir randevusu var. Sizinse Hesabım sayfasından değiştirebilirsiniz.") from h
        raise


def listele(uye_id: int, an: datetime | None = None) -> list[dict]:
    an = an or simdi()
    with baglan() as b:
        b.row_factory = dict_row
        b.execute("UPDATE randevular SET durum = 'gecti' WHERE uye_id = %s AND durum = 'etkin' AND tarih + saat <= %s", (uye_id, an))
        return [_goster(r) for r in b.execute("SELECT * FROM randevular WHERE uye_id = %s ORDER BY durum <> 'etkin', CASE WHEN durum = 'etkin' THEN tarih END, tarih DESC, saat", (uye_id,))]


def _bul(b: psycopg.Connection, uye_id: int, kod: str, an: datetime) -> dict:
    """Randevuyu yalnız sahibine verir."""
    b.row_factory = dict_row
    r = b.execute("SELECT * FROM randevular WHERE uye_id = %s AND kod = %s FOR UPDATE", (uye_id, kod)).fetchone()
    if not r:
        raise RandevuHatasi("Randevu bulunamadı.")
    if r["gelis"]:
        raise RandevuHatasi("İstasyon bu randevu için işlem yapmış. Değişiklik için istasyona başvurun.")
    if r["durum"] != "etkin" or datetime.combine(r["tarih"], r["saat"]) <= an:
        raise RandevuHatasi("Bu randevu artık değiştirilemez. Yeni randevu alın.")
    return r


def iptal(uye_id: int, kod: str, an: datetime | None = None) -> dict:
    with baglan() as b:
        r = _bul(b, uye_id, kod, an or simdi())
        return _goster(b.execute("UPDATE randevular SET durum = 'iptal' WHERE id = %s RETURNING *", (r["id"],)).fetchone())


def degistir(uye_id: int, kod: str, gun: date, saat: str, an: datetime | None = None) -> dict:
    an = an or simdi()
    gun_dogrula(gun, an)
    s = _saat(saat, gun, an)
    with baglan() as b:
        r = _bul(b, uye_id, kod, an)
        if (r["tarih"], r["saat"]) == (gun, s):
            return _goster(r)
        sira = _bos_sira(b, r["istasyon_id"], gun, s)
        return _goster(b.execute("UPDATE randevular SET tarih = %s, saat = %s, sira = %s WHERE id = %s RETURNING *", (gun, s, sira, r["id"])).fetchone())
