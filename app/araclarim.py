"""Üyenin araçları ve yaklaşan tarihleri."""

from datetime import date

from psycopg.rows import dict_row

from app.bilgi import ARACLAR, ay_ekle, bugun
from app.db import baglan
from app.hata import KullaniciHatasi
from app.plaka import duzelt

EN_COK = 10
TARIHLER = {"muayene": "Muayene", "sigorta": "Trafik sigortası", "egzoz": "Egzoz ölçümü"}


class AracHatasi(KullaniciHatasi):
    pass


def _kalan(gun: date, an: date) -> dict:
    n = (gun - an).days
    metin = f"{-n} gün geçti" if n < 0 else "Bugün son gün" if n == 0 else f"{n} gün kaldı"
    return {"tarih": gun.isoformat(), "gun": n, "metin": metin, "renk": "kirmizi" if n < 0 else "sari" if n <= 30 else "yesil"}


def listele(uye_id: int, an: date | None = None) -> list[dict]:
    an = an or bugun()
    with baglan() as b:
        b.row_factory = dict_row
        l = b.execute("SELECT * FROM araclar WHERE uye_id = %s ORDER BY muayene NULLS LAST, id", (uye_id,)).fetchall()
    return [{"id": a["id"], "plaka": a["plaka"], "arac": a["arac"], "arac_ad": ARACLAR[a["arac"]].ad, "egzoz_var": ARACLAR[a["arac"]].egzoz,
             "tarihler": {k: _kalan(a[k], an) if a[k] else None for k in TARIHLER}} for a in l]


def kaydet(uye_id: int, plaka: str, arac: str, muayene: date | None, sigorta: date | None, egzoz: date | None) -> None:
    """Yeni araç ekler; plaka zaten kayıtlıysa tarihlerini günceller."""
    plaka = duzelt(plaka)
    if arac not in ARACLAR:
        raise AracHatasi("Araç türünü seçin.")
    an = bugun()
    for g in (muayene, sigorta, egzoz):
        if g and not ay_ekle(an, -240) <= g <= ay_ekle(an, 60):
            raise AracHatasi("Tarihi kontrol edin. En çok 5 yıl sonrası yazılabilir.")
    if not ARACLAR[arac].egzoz:
        egzoz = None
    with baglan() as b:
        b.execute("SELECT 1 FROM uyeler WHERE id = %s FOR UPDATE", (uye_id,))
        if b.execute("SELECT count(*) FROM araclar WHERE uye_id = %s AND plaka <> %s", (uye_id, plaka)).fetchone()[0] >= EN_COK:
            raise AracHatasi(f"En çok {EN_COK} araç eklenebilir.")
        b.execute("INSERT INTO araclar (uye_id, plaka, arac, muayene, sigorta, egzoz) VALUES (%s, %s, %s, %s, %s, %s) "
                  "ON CONFLICT (uye_id, plaka) DO UPDATE SET arac = EXCLUDED.arac, muayene = EXCLUDED.muayene, sigorta = EXCLUDED.sigorta, egzoz = EXCLUDED.egzoz",
                  (uye_id, plaka, arac, muayene, sigorta, egzoz))


def randevudan_ekle(uye_id: int, plaka: str, arac: str) -> None:
    """Randevu alınan araç bir daha yazılmasın diye listeye eklenir."""
    with baglan() as b:
        b.execute("INSERT INTO araclar (uye_id, plaka, arac) SELECT %s, %s, %s WHERE (SELECT count(*) FROM araclar WHERE uye_id = %s) < %s ON CONFLICT DO NOTHING",
                  (uye_id, plaka, arac, uye_id, EN_COK))


def sil(uye_id: int, no: int) -> None:
    with baglan() as b:
        if not b.execute("DELETE FROM araclar WHERE uye_id = %s AND id = %s", (uye_id, no)).rowcount:
            raise AracHatasi("Araç bulunamadı.")
