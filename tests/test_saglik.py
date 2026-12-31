from fastapi.testclient import TestClient

from app.main import app


def test_uygulama_ve_veritabani_calisir():
    with TestClient(app) as istemci:
        yanit = istemci.get("/saglik")
    assert yanit.status_code == 200
    assert yanit.json()["durum"] == "calisiyor"
    assert yanit.json()["postgresql"]
