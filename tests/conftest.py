"""Testler ayrı veritabanında çalışır; sitedeki kayıtlara dokunmaz."""

import os

import psycopg
import pytest

from app import db

_ana = os.environ.get("DATABASE_URL", "postgresql://muayene:muayene@127.0.0.1:5432/muayene")
_test = _ana.rsplit("/", 1)[0] + "/muayene_test"
with psycopg.connect(_ana, autocommit=True, connect_timeout=5) as _b:
    if not _b.execute("SELECT 1 FROM pg_database WHERE datname = 'muayene_test'").fetchone():
        _b.execute("CREATE DATABASE muayene_test")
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
        assert b.execute("SELECT current_database()").fetchone()[0] == "muayene_test"
        b.execute("TRUNCATE randevular, oturumlar, uyeler")


@pytest.fixture
def uye_id():
    from app import uyelik
    return uyelik.uye(uyelik.kaydol("Deneme Kişi", "deneme@ornek.com", "gizli-sifre1"))["id"]
