"""Testler ayrı veritabanında çalışır; sitedeki kayıtlara dokunmaz."""

import os
import re

import psycopg
import pytest

from app import db

_ana = os.environ.get("DATABASE_URL", "postgresql://muayene:muayene@127.0.0.1:5432/muayene")
# Test dosyalarını aynı anda çalıştırmak için her birine ayrı ad verilebilir: TEST_DB=muayene_test_2
_ad = os.environ.get("TEST_DB", "muayene_test")
assert re.fullmatch(r"muayene_test(_\w+)?", _ad)
_test = _ana.rsplit("/", 1)[0] + "/" + _ad
with psycopg.connect(_ana, autocommit=True, connect_timeout=5) as _b:
    if not _b.execute("SELECT 1 FROM pg_database WHERE datname = %s", (_ad,)).fetchone():
        _b.execute(f"CREATE DATABASE {_ad}")
os.environ["DATABASE_URL"] = _test


@pytest.fixture(scope="session")
def istemci():
    from fastapi.testclient import TestClient

    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def temiz():
    from app import main
    main._istekler.clear()
    db.hazirla()
    with db.baglan() as b:
        assert b.execute("SELECT current_database()").fetchone()[0] == _ad
        b.execute("TRUNCATE randevu_islemleri, randevular, araclar, oturumlar, uyeler, yetkili_oturumlar, yetkililer")


@pytest.fixture
def uye_id():
    from app import uyelik
    return uyelik.uye(uyelik.kaydol("Deneme Kişi", "deneme@ornek.com", "gizli-sifre1"))["id"]
