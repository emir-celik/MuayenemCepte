import hashlib
import os
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import date, time as saat_turu, timedelta
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHata

from app import araclarim, asistan, bilgi, plaka, randevu, takvim, uyelik, yetkili
from app.db import baglan, hazirla
from app.hata import KullaniciHatasi
from app.model import model
from app.onkontrol import LISTE as ON_KONTROL
from app.sorular import SORULAR

KOK = Path(__file__).resolve().parent.parent
STATIK = KOK / "static"


class Surum:
    """Dosya adresindeki sürüm. Stil veya betik değişince site yeniden başlatılmadan değişir, tarayıcı eskisini kullanmaz."""

    def __str__(self) -> str:
        an = str(sorted((f.name, f.stat().st_mtime_ns) for f in STATIK.rglob("*.*")))
        return hashlib.sha256(an.encode()).hexdigest()[:10]


SURUM = Surum()
CSP = "default-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"


@asynccontextmanager
async def yasam_dongusu(app: FastAPI):
    # Veritabanı veya model eksikse uygulama ilk istekte değil, başlangıçta hata versin.
    hazirla()
    model()
    yield


app = FastAPI(title="MuayenemCepte", lifespan=yasam_dongusu, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=STATIK), name="static")
sablon = Jinja2Templates(directory=Path(__file__).parent / "sablonlar")
sablon.env.add_extension("jinja2.ext.loopcontrols")
sablon.env.filters["para"] = bilgi.para
_GUN = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
_AY = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")


def gun_ad(tarih: str) -> str:
    g = date.fromisoformat(tarih)
    return f"{g.day} {_AY[g.month - 1]} {g.year} {_GUN[g.weekday()]}"


sablon.env.filters["gun_ad"] = gun_ad
# Yayına alırken DEMO_UYARI=1 verin; sayfanın altında sitenin resmî olmadığı yazar.
sablon.env.globals.update(demo_uyari=os.environ.get("DEMO_UYARI") == "1", surum=SURUM, araclar=bilgi.ARACLAR, resmi=bilgi.RESMI_RANDEVU, cagri=bilgi.CAGRI_MERKEZI, kaynak=bilgi.KAYNAK, kontrol=bilgi.KONTROL)

CEREZ = "oturum"
YETKILI_CEREZ = "yetkili"
_istekler: dict[str, deque] = defaultdict(deque)


def sinirla(istek: Request, ad: str, adet: int, saniye: int = 60) -> None:
    """Tek sunucu için basit hız sınırı."""
    an = time.monotonic()
    if len(_istekler) > 10_000:
        _istekler.clear()
    kuyruk = _istekler[f"{ad}|{istek.client.host if istek.client else '?'}"]
    while kuyruk and an - kuyruk[0] > saniye:
        kuyruk.popleft()
    if len(kuyruk) >= adet:
        raise HTTPException(429, "Çok hızlı istek geldi. Bir dakika sonra yeniden deneyin.")
    kuyruk.append(an)


@app.middleware("http")
async def basliklar(istek: Request, devam):
    if istek.method == "POST":
        # Başka bir sitenin kullanıcı adına istek göndermesini engeller.
        kaynak = istek.headers.get("origin")
        if (kaynak and urlsplit(kaynak).netloc != istek.headers.get("host")) or not istek.headers.get("content-type", "").startswith("application/json"):
            return JSONResponse({"hata": "İstek kabul edilmedi."}, 403)
    yanit = await devam(istek)
    yanit.headers["Content-Security-Policy"] = CSP
    yanit.headers["X-Content-Type-Options"] = "nosniff"
    yanit.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    yanit.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(self)"
    if istek.url.path.startswith("/static/"):
        yanit.headers["Cache-Control"] = "public, max-age=31536000, immutable" if "v" in istek.query_params else "public, max-age=3600"
    elif istek.url.path.startswith(("/api/", "/yetkili", "/hesabim")):
        yanit.headers["Cache-Control"] = "no-store"
    return yanit


@app.exception_handler(KullaniciHatasi)
async def kullanici_hatasi(istek: Request, h: KullaniciHatasi):
    return JSONResponse({"hata": str(h)}, 400)


@app.exception_handler(RequestValidationError)
async def dogrulama_hatasi(istek: Request, h: RequestValidationError):
    if istek.url.path.startswith("/api/"):
        return JSONResponse({"hata": "Bilgiler eksik veya hatalı. Alanları kontrol edin."}, 422)
    return sayfa(istek, "hata.html", "Sayfa açılamadı", durum=422, kod=422)


@app.exception_handler(StarletteHata)
async def http_hatasi(istek: Request, h: StarletteHata):
    if istek.url.path.startswith("/api/"):
        return JSONResponse({"hata": h.detail if h.status_code in (401, 403, 429) else "İstek yapılamadı."}, h.status_code)
    return sayfa(istek, "hata.html", "Sayfa bulunamadı", durum=h.status_code, kod=h.status_code)


def sayfa(istek: Request, dosya: str, baslik: str, durum: int = 200, **veri):
    return sablon.TemplateResponse(istek, dosya, {"baslik": baslik, "yol": istek.url.path, "uye": uyelik.uye(istek.cookies.get(CEREZ)), "bugun": bilgi.bugun(), **veri}, status_code=durum)


def giris_gerekli(istek: Request) -> dict:
    if not (u := uyelik.uye(istek.cookies.get(CEREZ))):
        raise HTTPException(401, "Devam etmek için giriş yapın.")
    return u


Uye = Annotated[dict, Depends(giris_gerekli)]


def yetkili_gerekli(istek: Request) -> dict:
    if not (y := yetkili.kim(istek.cookies.get(YETKILI_CEREZ))):
        raise HTTPException(401, "Oturumunuz kapandı. Yeniden giriş yapın.")
    return y


Yetkili = Annotated[dict, Depends(yetkili_gerekli)]


def _oturumlu(istek: Request, anahtar: str) -> JSONResponse:
    y = JSONResponse({"tamam": True})
    y.set_cookie(CEREZ, anahtar, max_age=int(uyelik.OTURUM.total_seconds()), httponly=True, samesite="lax", secure=istek.url.scheme == "https")
    return y


def _muayene_gunu() -> date:
    """Bugün gidilemiyorsa bir sonraki açık gün. Yıl değişiminde doğru tarifeyi seçer."""
    gun = bilgi.bugun()
    if (gun.month, gun.day) == (12, 31):
        gun += timedelta(days=1)
    return randevu.ilk_acik_gun(gun)


def _ozet(kod: str, elektrikli: bool, egzoz_gecerli: bool, gecikme: int, gun: date | None = None) -> dict:
    a = bilgi.ARACLAR[kod]
    h = bilgi.hesapla(kod, gun or _muayene_gunu(), gecikme, elektrikli, egzoz_gecerli)
    return {"arac": a.ad, **{k: bilgi.para(h[k]) for k in ("muayene", "gecikme", "egzoz", "toplam")}, "egzoz_var": h["egzoz"] > 0,
            "egzoz_muaf": not a.egzoz or elektrikli, "gecikme_ay": gecikme, "yil": h["yil"], "kesin": h["kesin"],
            "sure": f"{a.tipik_dk} dk" if a.tipik_dk else f"en az {a.asgari_dk} dk", "ayir": a.ayir, "aralik": bilgi.aralik_metni(a)}


def _tablo() -> list[dict]:
    """Araç türlerine göre ücret, süre ve sıklık."""
    yillar = [y for y in sorted(bilgi.UCRETLER) if y >= bilgi.bugun().year]
    return [{"arac": a, "ucret": {y: bilgi.UCRETLER[y][a.grup] for y in yillar}} for a in bilgi.ARACLAR.values()]


@app.get("/", response_class=HTMLResponse)
def ana_sayfa(istek: Request):
    return sayfa(istek, "ana.html", "Araç muayenesi: randevu, ücret ve belgeler", o=_ozet("otomobil", False, False, 0))


@app.get("/ucretler", response_class=HTMLResponse)
def ucretler(istek: Request):
    return sayfa(istek, "ucretler.html", "Ücret ve süreler", tablo=_tablo(), yillar={y: u for y, u in bilgi.UCRETLER.items() if y >= bilgi.bugun().year})


@app.get("/belgeler", response_class=HTMLResponse)
def belgeler(istek: Request):
    return sayfa(istek, "belgeler.html", "Gerekli belgeler", liste=bilgi.belge_listesi("otomobil"), ruhsat=bilgi.RUHSAT, yakit=bilgi.YAKIT)


@app.get("/muayene-gunu", response_class=HTMLResponse)
def muayene_gunu(istek: Request):
    return sayfa(istek, "gun.html", "Muayene günü")


@app.get("/istasyonlar", response_class=HTMLResponse)
def istasyonlar(istek: Request, il: Annotated[str, Query(max_length=30)] = ""):
    return sayfa(istek, "istasyonlar.html", "Muayene istasyonları", iller=bilgi.ILLER, ilceler=bilgi.ILCELER, istasyonlar=list(bilgi.ISTASYONLAR.values()), motosiklet=bilgi.MOTOSIKLET, secili=il if il in bilgi.ILLER else "")


@app.get("/randevu", response_class=HTMLResponse)
def randevu_sayfasi(istek: Request):
    u = uyelik.uye(istek.cookies.get(CEREZ))
    return sayfa(istek, "randevu.html", "Randevu al", kayitli=araclarim.listele(u["id"]) if u else [], iller=bilgi.ILLER, istasyonlar=list(bilgi.ISTASYONLAR.values()))


@app.get("/hesabim", response_class=HTMLResponse)
def hesabim(istek: Request):
    if not (u := uyelik.uye(istek.cookies.get(CEREZ))):
        return RedirectResponse("/giris?sonra=/hesabim", 303)
    return sayfa(istek, "hesabim.html", "Hesabım", randevular=randevu.listele(u["id"]), araclarim=araclarim.listele(u["id"]), tarih_ad=araclarim.TARIHLER, gecmis=yetkili.uye_gecmisi(u["id"]))


@app.get("/giris", response_class=HTMLResponse)
@app.get("/kayit", response_class=HTMLResponse)
def giris_sayfasi(istek: Request, sonra: Annotated[str, Query(max_length=30)] = ""):
    sonra = sonra if sonra in ("/randevu", "/hesabim") else "/hesabim"
    if uyelik.uye(istek.cookies.get(CEREZ)):
        return RedirectResponse(sonra, 303)
    kayit = istek.url.path == "/kayit"
    return sayfa(istek, "giris.html", "Kayıt ol" if kayit else "Giriş yap", kayit=kayit, sonra=sonra)


@app.get("/sorular", response_class=HTMLResponse)
def sorular(istek: Request):
    return sayfa(istek, "sorular.html", "Sık sorulan sorular", sorular=SORULAR)


@app.get("/on-kontrol", response_class=HTMLResponse)
def on_kontrol(istek: Request):
    return sayfa(istek, "onkontrol.html", "Evde ön kontrol", liste=ON_KONTROL)


@app.get("/manifest.webmanifest")
def manifest():
    """Siteyi telefonun ana ekranına uygulama gibi ekletir."""
    simge = [{"src": f"/static/simge-{b}.png?v={SURUM}", "sizes": f"{b}x{b}", "type": "image/png", "purpose": a} for b, a in ((192, "any"), (512, "any"), (512, "maskable"))]
    return JSONResponse({"name": "MuayenemCepte", "short_name": "MuayenemCepte", "lang": "tr", "id": "/", "start_url": "/", "scope": "/", "display": "standalone",
                         "background_color": "#ffffff", "theme_color": "#0b4a94", "icons": simge,
                         "shortcuts": [{"name": "Randevu al", "url": "/randevu"}, {"name": "Hesabım", "url": "/hesabim"}]}, media_type="application/manifest+json")


@app.get("/gizlilik", response_class=HTMLResponse)
def gizlilik(istek: Request):
    return sayfa(istek, "gizlilik.html", "Gizlilik ve kaynaklar")


@app.get("/saglik")
def saglik() -> dict[str, str]:
    with baglan() as b:
        surum = b.execute("SHOW server_version").fetchone()[0]
    return {"durum": "calisiyor", "postgresql": surum}


@app.get("/api/hesap")
def api_hesap(arac: Annotated[str, Query(max_length=20)], elektrikli: bool = False, egzoz_gecerli: bool = False, gecikme: Annotated[int, Query(ge=0, le=600)] = 0, gun: date | None = None):
    if arac not in bilgi.ARACLAR:
        return JSONResponse({"hata": "Araç türü bulunamadı."}, 400)
    return _ozet(arac, elektrikli, egzoz_gecerli, gecikme, gun)


@app.get("/api/tarih")
def api_tarih(arac: Annotated[str, Query(max_length=20)], gun: date | None = None):
    """Son muayene tarihi verilirse sonraki muayeneyi, verilmezse model yıllarına göre ilk muayeneyi söyler."""
    if arac not in bilgi.ARACLAR:
        return JSONResponse({"hata": "Araç türü bulunamadı."}, 400)
    a, bugun = bilgi.ARACLAR[arac], bilgi.bugun()
    if gun is None:
        return {"ilk_yil": a.ilk_yil, "yillar": [{"model": y, "muayene": y + a.ilk_yil} for y in range(bugun.year - a.ilk_yil, bugun.year + 1)]}
    if not date(1950, 1, 1) <= gun <= bugun:
        return JSONResponse({"hata": "Son muayene tarihi bugünden sonra olamaz."}, 400)
    sonraki = bilgi.sonraki_muayene(arac, son=gun)
    ay = bilgi.geciken_ay(sonraki, max(bugun, _muayene_gunu())) if sonraki < bugun else 0
    return {"tarih": f"{sonraki:%d.%m.%Y}", "iso": sonraki.isoformat(), "gecikme": min(ay, 600), "kalan_gun": (sonraki - bugun).days}


@app.get("/takvim.ics")
def takvim_dosyasi(ad: Literal["muayene", "sigorta", "egzoz", "randevu"], gun: date, saat: saat_turu | None = None, istasyon: int | None = None):
    """Telefonun takvimine eklenecek hatırlatma. Plaka veya üye bilgisi taşımaz."""
    if not bilgi.bugun() <= gun <= bilgi.bugun() + timedelta(days=366 * 4):
        raise HTTPException(400)
    if ad == "randevu" and (saat is None or istasyon not in bilgi.ISTASYONLAR):
        raise HTTPException(400)
    govde = takvim.dosya(ad, gun, saat if ad == "randevu" else None, istasyon if ad == "randevu" else None)
    return Response(govde, media_type="text/calendar; charset=utf-8", headers={"Content-Disposition": f'attachment; filename="{ad}-{gun}.ics"'})


@app.get("/api/belgeler")
def api_belgeler(arac: Annotated[str, Query(max_length=20)], yakit: Annotated[str, Query(max_length=10)] = "benzin", ruhsat: Annotated[str, Query(max_length=10)] = "var",
                 baskasi: bool = False, tadilat: bool = False):
    if arac not in bilgi.ARACLAR or yakit not in bilgi.YAKIT or ruhsat not in bilgi.RUHSAT:
        return JSONResponse({"hata": "Seçim bulunamadı."}, 400)
    return {"yakit_sorulur": bilgi.ARACLAR[arac].egzoz, "liste": bilgi.belge_listesi(arac, yakit, ruhsat, baskasi, tadilat)}


@app.get("/api/ilceler")
def api_ilceler():
    return bilgi.ILCELER


@app.get("/api/takvim")
def api_takvim(istasyon: int):
    return {"gunler": randevu.takvim(istasyon)}


@app.get("/api/saatler")
def api_saatler(istasyon: int, tarih: date):
    return {"saatler": randevu.bos_saatler(istasyon, tarih)}


class Giris(BaseModel):
    eposta: str = Field(max_length=120)
    sifre: str = Field(max_length=128)


class Kayit(Giris):
    ad: str = Field(max_length=60)
    onay: bool


class SifreDegisimi(BaseModel):
    eski: str = Field(max_length=128)
    yeni: str = Field(max_length=128)


class Sifre(BaseModel):
    sifre: str = Field(max_length=128)


class Plaka(BaseModel):
    plaka: str = Field(max_length=15)


class YeniRandevu(Plaka):
    istasyon: int
    arac: str = Field(max_length=20)
    tarih: date
    saat: str = Field(max_length=5)


class Kod(BaseModel):
    kod: str = Field(max_length=12)


class Degisiklik(Kod):
    tarih: date
    saat: str = Field(max_length=5)


class Arac(Plaka):
    arac: str = Field(max_length=20)
    muayene: date | None = None
    sigorta: date | None = None
    egzoz: date | None = None


class No(BaseModel):
    id: int


class YetkiliGiris(BaseModel):
    kullanici: str = Field(max_length=30)
    sifre: str = Field(max_length=128)


class Kabul(No):
    gecikme_ay: int = Field(ge=0, le=600)
    egzoz: bool
    tekrar: bool
    odeme: str = Field(default="", max_length=10)


class Sonuc(No):
    sonuc: str = Field(max_length=12)
    denetci: int
    kusurlar: list[Annotated[str, Field(max_length=15)]] = Field(max_length=20)
    aciklama: str = Field(max_length=300)


class YeniCalisan(YetkiliGiris):
    ad: str = Field(max_length=60)
    gorev: str = Field(max_length=10)
    istasyon: int | None = None


class CalisanDurum(No):
    etkin: bool


class CalisanSifre(No):
    sifre: str = Field(max_length=128)


class Mesaj(BaseModel):
    mesaj: str = Field(min_length=1, max_length=300)
    durum: asistan.Durum = asistan.Durum()


@app.post("/api/kayit")
def api_kayit(istek: Request, k: Kayit):
    sinirla(istek, "kayit", 6)
    if not k.onay:
        raise uyelik.UyelikHatasi("Devam etmek için gizlilik metnini okuduğunuzu işaretleyin.")
    return _oturumlu(istek, uyelik.kaydol(k.ad, k.eposta, k.sifre))


@app.post("/api/giris")
def api_giris(istek: Request, g: Giris):
    sinirla(istek, "giris", 8)
    sinirla(istek, "giris|" + g.eposta.strip().lower(), 5)
    return _oturumlu(istek, uyelik.giris(g.eposta, g.sifre))


@app.post("/api/cikis")
def api_cikis(istek: Request):
    if a := istek.cookies.get(CEREZ):
        uyelik.cikis(a)
    y = JSONResponse({"tamam": True})
    y.delete_cookie(CEREZ)
    return y


@app.post("/api/sifre")
def api_sifre(istek: Request, s: SifreDegisimi, u: Uye):
    sinirla(istek, "sifre", 6)
    return _oturumlu(istek, uyelik.sifre_degistir(u["id"], s.eski, s.yeni))


@app.post("/api/hesap-sil")
def api_hesap_sil(istek: Request, s: Sifre, u: Uye):
    sinirla(istek, "sifre", 6)
    uyelik.sil(u["id"], s.sifre)
    y = JSONResponse({"tamam": True})
    y.delete_cookie(CEREZ)
    return y


@app.post("/api/plaka")
def api_plaka(p: Plaka):
    d = plaka.duzelt(p.plaka)
    return {"plaka": d, "il": plaka.il(d)}


@app.post("/api/randevu")
def api_randevu(istek: Request, r: YeniRandevu, u: Uye):
    sinirla(istek, "randevu", 10)
    y = randevu.olustur(u["id"], r.istasyon, r.arac, r.plaka, r.tarih, r.saat)
    araclarim.randevudan_ekle(u["id"], y["plaka"], y["arac"])
    return y


@app.post("/api/randevu/degistir")
def api_degistir(istek: Request, g: Degisiklik, u: Uye):
    sinirla(istek, "randevu", 10)
    return randevu.degistir(u["id"], g.kod, g.tarih, g.saat)


@app.post("/api/randevu/iptal")
def api_iptal(istek: Request, g: Kod, u: Uye):
    sinirla(istek, "randevu", 10)
    return randevu.iptal(u["id"], g.kod)


@app.post("/api/arac")
def api_arac(istek: Request, a: Arac, u: Uye):
    sinirla(istek, "arac", 20)
    araclarim.kaydet(u["id"], a.plaka, a.arac, a.muayene, a.sigorta, a.egzoz)
    return {"tamam": True}


@app.post("/api/arac/sil")
def api_arac_sil(a: No, u: Uye):
    araclarim.sil(u["id"], a.id)
    return {"tamam": True}


@app.get("/yetkili", response_class=HTMLResponse)
def yetkili_sayfasi(istek: Request):
    y = yetkili.kim(istek.cookies.get(YETKILI_CEREZ))
    return sablon.TemplateResponse(istek, "yetkili.html", {"y": y, "bugun": bilgi.bugun(), "iller": bilgi.ILLER, "istasyonlar": list(bilgi.ISTASYONLAR.values()),
                                                          "sonuclar": yetkili.SONUC, "kusurlar": yetkili.KUSUR, "gorevler": yetkili.GOREV})


@app.post("/api/yetkili/giris")
def api_yetkili_giris(istek: Request, g: YetkiliGiris):
    sinirla(istek, "yetkili", 8)
    sinirla(istek, "yetkili|" + g.kullanici.strip().lower(), 5)
    y = JSONResponse({"tamam": True})
    y.set_cookie(YETKILI_CEREZ, yetkili.giris(g.kullanici, g.sifre), max_age=int(yetkili.OTURUM.total_seconds()), httponly=True, samesite="strict", secure=istek.url.scheme == "https")
    return y


@app.post("/api/yetkili/cikis")
def api_yetkili_cikis(istek: Request):
    if a := istek.cookies.get(YETKILI_CEREZ):
        yetkili.cikis(a)
    y = JSONResponse({"tamam": True})
    y.delete_cookie(YETKILI_CEREZ)
    return y


@app.get("/api/yetkili/randevular")
def api_yetkili_randevular(y: Yetkili, bas: date, bit: date, istasyon: int | None = None):
    return yetkili.liste(y, bas, bit, istasyon)


@app.get("/api/yetkili/rapor")
def api_yetkili_rapor(y: Yetkili, bas: date, bit: date, istasyon: int | None = None):
    return yetkili.rapor(y, bas, bit, istasyon)


@app.get("/api/yetkili/hesap")
def api_yetkili_hesap(y: Yetkili, id: int, gecikme_ay: Annotated[int, Query(ge=0, le=600)] = 0, egzoz: bool = False, tekrar: bool = False):
    return yetkili.hesap(y, id, gecikme_ay, egzoz, tekrar)


@app.post("/api/yetkili/geldi")
def api_yetkili_geldi(y: Yetkili, k: Kabul):
    return yetkili.geldi(y, k.id, k.gecikme_ay, k.egzoz, k.tekrar, k.odeme)


@app.post("/api/yetkili/gelmedi")
def api_yetkili_gelmedi(y: Yetkili, k: No):
    return yetkili.gelmedi(y, k.id)


@app.post("/api/yetkili/geri-al")
def api_yetkili_geri(y: Yetkili, k: No):
    return yetkili.geri_al(y, k.id)


@app.post("/api/yetkili/sonuc")
def api_yetkili_sonuc(y: Yetkili, s: Sonuc):
    return yetkili.sonuc_yaz(y, s.id, s.sonuc, s.denetci, s.kusurlar, s.aciklama)


@app.get("/api/yetkili/calisanlar")
def api_calisanlar(y: Yetkili):
    return {"calisanlar": yetkili.calisanlar(y)}


@app.post("/api/yetkili/calisan")
def api_calisan(y: Yetkili, c: YeniCalisan):
    return {"id": yetkili.calisan_ekle(y, c.ad, c.kullanici, c.sifre, c.gorev, c.istasyon)}


@app.post("/api/yetkili/calisan/durum")
def api_calisan_durum(y: Yetkili, c: CalisanDurum):
    yetkili.calisan_durum(y, c.id, c.etkin)
    return {"tamam": True}


@app.post("/api/yetkili/calisan/sifre")
def api_calisan_sifre(y: Yetkili, c: CalisanSifre):
    yetkili.calisan_sifre(y, c.id, c.sifre)
    return {"tamam": True}


@app.post("/api/sohbet")
def api_sohbet(istek: Request, m: Mesaj) -> asistan.Cevap:
    sinirla(istek, "sohbet", 40)
    metin = m.mesaj.strip()
    if not metin:
        raise HTTPException(400)
    # "#ucret" gibi mesajlar konu düğmelerinden gelir, modele sorulmaz.
    t = None if metin.startswith("#") and metin[1:] in asistan.BASLIK else model().tahmin(metin)
    return asistan.cevapla(metin, m.durum, t, bilgi.bugun(), model().tahmin)
