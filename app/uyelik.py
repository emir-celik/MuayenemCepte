"""Üyelik: kayıt, giriş ve oturum."""

import base64
import hashlib
import hmac
import re
import secrets
from datetime import timedelta

import psycopg
from psycopg.rows import dict_row

from app.db import baglan
from app.hata import KullaniciHatasi

OTURUM = timedelta(days=30)
_N, _R, _P = 2**15, 8, 1


class UyelikHatasi(KullaniciHatasi):
    pass


def _scrypt(sifre: str, tuz: bytes) -> bytes:
    return hashlib.scrypt(sifre.encode(), salt=tuz, n=_N, r=_R, p=_P, maxmem=2**26)


def _sakla(sifre: str) -> str:
    tuz = secrets.token_bytes(16)
    return ".".join(base64.b64encode(x).decode() for x in (tuz, _scrypt(sifre, tuz)))


def _dogru(sifre: str, saklanan: str) -> bool:
    tuz, ozet = (base64.b64decode(x) for x in saklanan.split("."))
    return hmac.compare_digest(_scrypt(sifre, tuz), ozet)


_SAHTE = _sakla(secrets.token_hex(8))


def _ozet(anahtar: str) -> str:
    return hashlib.sha256(anahtar.encode()).hexdigest()


def _sifre_denetle(sifre: str) -> None:
    if len(sifre) < 8:
        raise UyelikHatasi("Şifre en az 8 karakter olmalı.")
    if sifre.isdigit() or len(set(sifre)) < 4:
        raise UyelikHatasi("Şifre çok kolay tahmin edilir. Harf ve rakamı birlikte kullanın.")


def _oturum_ac(b: psycopg.Connection, uye_id: int) -> str:
    anahtar = secrets.token_urlsafe(32)
    b.execute("DELETE FROM oturumlar WHERE bitis < now()")
    b.execute("DELETE FROM randevular WHERE tarih < current_date - 30 AND sonuc IS NULL AND gelis IS DISTINCT FROM 'geldi'")
    b.execute("INSERT INTO oturumlar (ozet, uye_id, bitis) VALUES (%s, %s, now() + %s)", (_ozet(anahtar), uye_id, OTURUM))
    return anahtar


def kaydol(ad: str, eposta: str, sifre: str) -> str:
    ad, eposta = " ".join(ad.split()), eposta.strip().lower()
    if len(ad) < 2 or not re.fullmatch(r"[^\W\d_][^\d_<>@/]*", ad):
        raise UyelikHatasi("Adınızı ve soyadınızı yazın.")
    if not re.fullmatch(r"[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}", eposta):
        raise UyelikHatasi("E-posta adresi geçerli değil. Örnek: ad@ornek.com")
    _sifre_denetle(sifre)
    try:
        with baglan() as b:
            uye_id = b.execute("INSERT INTO uyeler (ad, eposta, sifre) VALUES (%s, %s, %s) RETURNING id", (ad, eposta, _sakla(sifre))).fetchone()[0]
            return _oturum_ac(b, uye_id)
    except psycopg.errors.UniqueViolation as h:
        raise UyelikHatasi("Bu e-posta ile bir hesap var. Giriş yapın.") from h


def giris(eposta: str, sifre: str) -> str:
    with baglan() as b:
        u = b.execute("SELECT id, sifre FROM uyeler WHERE eposta = %s", (eposta.strip().lower(),)).fetchone()
        # Hesap yoksa da aynı hesap yapılır; süreden hesabın varlığı anlaşılmaz.
        if not _dogru(sifre, u[1] if u else _SAHTE) or not u:
            raise UyelikHatasi("E-posta veya şifre yanlış.")
        return _oturum_ac(b, u[0])


def uye(anahtar: str | None) -> dict | None:
    if not anahtar:
        return None
    with baglan() as b:
        b.row_factory = dict_row
        return b.execute("SELECT u.id, u.ad, u.eposta FROM oturumlar o JOIN uyeler u ON u.id = o.uye_id WHERE o.ozet = %s AND o.bitis > now()", (_ozet(anahtar),)).fetchone()


def cikis(anahtar: str) -> None:
    with baglan() as b:
        b.execute("DELETE FROM oturumlar WHERE ozet = %s", (_ozet(anahtar),))


def _sifre_iste(b: psycopg.Connection, uye_id: int, sifre: str) -> None:
    if not _dogru(sifre, b.execute("SELECT sifre FROM uyeler WHERE id = %s", (uye_id,)).fetchone()[0]):
        raise UyelikHatasi("Şifre yanlış.")


def sifre_degistir(uye_id: int, eski: str, yeni: str) -> str:
    """Şifreyi değiştirir, bütün cihazlardaki oturumları kapatır ve yeni oturum açar."""
    _sifre_denetle(yeni)
    with baglan() as b:
        _sifre_iste(b, uye_id, eski)
        b.execute("UPDATE uyeler SET sifre = %s WHERE id = %s", (_sakla(yeni), uye_id))
        b.execute("DELETE FROM oturumlar WHERE uye_id = %s", (uye_id,))
        return _oturum_ac(b, uye_id)


def sil(uye_id: int, sifre: str) -> None:
    with baglan() as b:
        _sifre_iste(b, uye_id, sifre)
        # Alınan ücret ve sonuç istasyonun kaydıdır; kişiyi gösteren her şey silinerek kalır.
        b.execute("UPDATE randevular SET uye_id = NULL, plaka = '', aciklama = '', kod = 'S' || id, durum = 'gecti' WHERE uye_id = %s AND gelis = 'geldi'", (uye_id,))
        b.execute("DELETE FROM uyeler WHERE id = %s", (uye_id,))
