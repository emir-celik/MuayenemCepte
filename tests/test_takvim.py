"""Takvime ekleme dosyası."""

from datetime import date, datetime, time, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app import bilgi, takvim
from app.main import app

SIMDI = datetime(2027, 1, 4, 9, 0, tzinfo=timezone.utc)


def test_muayene_gunu_iki_kez_hatirlatir():
    d = takvim.dosya("muayene", date(2028, 2, 29), simdi=SIMDI)
    assert "DTSTART;VALUE=DATE:20280229\r\nDTEND;VALUE=DATE:20280301\r\n" in d
    assert d.count("BEGIN:VALARM") == 2 and "TRIGGER:-P30D" in d and "TRIGGER:-P7D" in d
    assert d.startswith("BEGIN:VCALENDAR\r\n") and d.endswith("END:VCALENDAR\r\n")


def test_randevu_saati_utc_yazilir_ve_satirlar_kisa():
    kod = next(iter(bilgi.ISTASYONLAR))
    d = takvim.dosya("randevu", date(2027, 1, 5), time(9, 30), kod, SIMDI)
    assert "DTSTART:20270105T063000Z" in d and "DTEND:20270105T073000Z" in d
    assert all(len(s.encode()) <= 75 for s in d.split("\r\n"))
    acik = d.replace("\r\n ", "").replace("\\,", ",").replace("\\;", ";")
    assert bilgi.ISTASYONLAR[kod]["adres"] in acik


@pytest.mark.parametrize("sorgu,kod", [
    ("ad=muayene&gun={yarin}", 200), ("ad=muayene&gun={dun}", 400), ("ad=muayene&gun=2099-01-01", 400),
    ("ad=randevu&gun={yarin}", 400), ("ad=randevu&gun={yarin}&saat=09:30&istasyon=999999", 400),
    ("ad=baska&gun={yarin}", 400), ("ad=muayene&gun=bozuk", 400)])
def test_takvim_adresi(sorgu, kod):
    gun = {"yarin": bilgi.bugun() + timedelta(days=1), "dun": bilgi.bugun() - timedelta(days=1)}
    c = TestClient(app).get("/takvim.ics?" + sorgu.format(**gun))
    assert c.status_code in ((kod,) if kod == 200 else (400, 422))
    if kod == 200:
        assert c.headers["content-type"].startswith("text/calendar") and "attachment" in c.headers["content-disposition"]
