"""Eğitimde ve sitede aynı biçimde kullanılan metin düzeltme."""

import re

_KUCUK = str.maketrans({"I": "ı", "İ": "i"})
_ASCII = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def kucuk(metin: str) -> str:
    return metin.translate(_KUCUK).lower()


def duzelt(metin: str) -> str:
    metin = kucuk(metin).replace("’", "'").replace("'", " ")
    metin = re.sub(r"[^\w%+]+", " ", metin)
    metin = re.sub(r"(.)\1{2,}", r"\1", metin) if not metin.strip().isdigit() else metin
    return " ".join(metin.split())


def ascii_yap(metin: str) -> str:
    """Türkçe harfleri sadeleştirir: "Şanlıurfa" -> "sanliurfa"."""
    return kucuk(metin).translate(_ASCII)
