"""Veritabanı bağlantısı.

Varsayılan adres compose.yaml içindeki yerel PostgreSQL'dir.
Başka bir sunucu için DATABASE_URL ortam değişkenini tanımlayın.
"""

import os
from pathlib import Path

import psycopg

YEREL_ADRES = "postgresql://muayene:muayene@127.0.0.1:5432/muayene"


def baglan() -> psycopg.Connection:
    return psycopg.connect(os.environ.get("DATABASE_URL") or YEREL_ADRES, connect_timeout=5)


def hazirla() -> None:
    """Tabloları kurar, bir aydan eski randevuları siler."""
    sema = (Path(__file__).parent / "sema.sql").read_text(encoding="utf-8")
    with baglan() as b:
        b.execute("SELECT pg_advisory_xact_lock(4581)")
        b.execute(sema)
        b.execute("DELETE FROM randevular WHERE tarih < current_date - 30 AND sonuc IS NULL AND gelis IS DISTINCT FROM 'geldi'")
