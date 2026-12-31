"""Muayene, sigorta ve randevu tarihleri için takvim dosyası (.ics). Kişisel bilgi içermez."""

from datetime import date, datetime, time, timedelta, timezone

from app.bilgi import ISTASYONLAR

TURKIYE = timezone(timedelta(hours=3))
KONU = {"muayene": "Araç muayenesinin son günü", "sigorta": "Trafik sigortasının son günü", "egzoz": "Egzoz ölçümünün son günü"}


def _kacis(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _katla(satir: str) -> list[str]:
    """RFC 5545: bir satır en çok 75 bayt olur, devamı boşlukla başlar."""
    parca, simdi = [], ""
    for harf in satir:
        if len((simdi + harf).encode()) > 73:
            parca.append(simdi)
            simdi = " "
        simdi += harf
    return parca + [simdi]


def _alarm(once: str, metin: str) -> list[str]:
    return ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_kacis(metin)}", f"TRIGGER:-{once}", "END:VALARM"]


def dosya(ad: str, gun: date, saat: time | None = None, istasyon_id: int | None = None, simdi: datetime | None = None) -> str:
    damga = (simdi or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    if ad == "randevu":
        ist = ISTASYONLAR[istasyon_id]
        bas = datetime.combine(gun, saat, TURKIYE).astimezone(timezone.utc)
        baslik = f"Araç muayenesi: {ist['ad']}"
        govde = [f"DTSTART:{bas:%Y%m%dT%H%M%SZ}", f"DTEND:{bas + timedelta(hours=1):%Y%m%dT%H%M%SZ}", f"LOCATION:{_kacis(ist['adres'])}",
                 "DESCRIPTION:" + _kacis("Ruhsat, kimlik ve geçerli trafik sigortası hazır olsun. 15-20 dakika erken gidin.")]
        alarm = _alarm("P1D", baslik) + _alarm("PT2H", baslik)
    else:
        baslik = KONU[ad]
        govde = [f"DTSTART;VALUE=DATE:{gun:%Y%m%d}", f"DTEND;VALUE=DATE:{gun + timedelta(days=1):%Y%m%d}", "TRANSP:TRANSPARENT"]
        alarm = _alarm("P30D", baslik) + _alarm("P7D", baslik)
    uid = f"{ad}-{gun:%Y%m%d}-{saat.strftime('%H%M') if saat else '0'}-{istasyon_id or 0}@muayenemcepte"
    satirlar = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//MuayenemCepte//TR", "CALSCALE:GREGORIAN", "BEGIN:VEVENT", f"UID:{uid}", f"DTSTAMP:{damga}",
                f"SUMMARY:{_kacis(baslik)}", *govde, *alarm, "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(p for s in satirlar for p in _katla(s)) + "\r\n"
