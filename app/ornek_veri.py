"""Paneli denemek için örnek çalışanlar ve randevular.

Ekler: python -m app.ornek_veri      Siler: python -m app.ornek_veri --sil
Yalnız bu bilgisayardaki veritabanında çalışır. Şifreler rastgele üretilir ve yerel-hesaplar.txt dosyasına yazılır.
"""

import random
import secrets
import sys
from datetime import datetime, timedelta
from pathlib import Path

from app import randevu, yetkili
from app.bilgi import ISTASYONLAR, bugun, simdi
from app.db import baglan, hazirla

DOSYA = Path(__file__).resolve().parent.parent / "yerel-hesaplar.txt"
MANISA, IZMIR = (next(i["id"] for i in ISTASYONLAR.values() if i["ad"] == ad) for ad in ("Manisa Merkez", "İzmir Bornova"))
# Örnek kayıtların hepsi bu ekle ayrılır; gerçek kayıtlara dokunulmaz.
EK = "ornek."
CALISAN = [("yonetici", "Örnek Yönetici", "yonetici", None), ("manisa.gorevli", "Selin Aksoy", "gorevli", MANISA), ("manisa.denetci1", "Murat Kaya", "denetci", MANISA),
           ("manisa.denetci2", "Ayşe Demir", "denetci", MANISA), ("izmir.gorevli", "Can Yıldız", "gorevli", IZMIR), ("izmir.denetci", "Burak Şahin", "denetci", IZMIR)]
KISI = ["Ahmet Yılmaz", "Zeynep Arslan", "Mehmet Koç", "Elif Çelik", "Hasan Öztürk", "Derya Aydın", "Kemal Polat", "Gizem Kurt"]
KUSUR = [("agir", ["fren"], "Arka fren kuvveti yetersiz"), ("agir", ["lastik", "far"], "Ön lastikler aşınmış, sol kısa far yanmıyor"), ("hafif", ["cam"], "Silecek izi bırakıyor"),
         ("emniyetsiz", ["direksiyon", "fren"], "Direksiyon kutusunda boşluk var"), ("agir", ["egzoz"], "Egzoz ölçümü sınırın üstünde")]


def sil() -> None:
    with baglan() as b:
        b.execute("DELETE FROM randevular WHERE uye_id IN (SELECT id FROM uyeler WHERE eposta LIKE %s)", (EK + "%@example.invalid",))
        b.execute("DELETE FROM uyeler WHERE eposta LIKE %s", (EK + "%@example.invalid",))
        # Gerçek bir randevuda işlem yapmış örnek çalışan silinmez, girişi kapatılır.
        b.execute("DELETE FROM yetkililer y WHERE kullanici LIKE %s AND NOT EXISTS (SELECT 1 FROM randevu_islemleri i WHERE i.yetkili_id = y.id) AND NOT EXISTS (SELECT 1 FROM randevular r WHERE r.denetci_id = y.id)", (EK + "%",))
        b.execute("UPDATE yetkililer SET etkin = false, kullanici = 'eski-' || id WHERE kullanici LIKE %s", (EK + "%",))
        b.execute("DELETE FROM yetkili_oturumlar o USING yetkililer y WHERE y.id = o.yetkili_id AND NOT y.etkin")
    DOSYA.unlink(missing_ok=True)


def ekle() -> None:
    r, an, satir = random.Random(7), simdi(), ["Yetkili paneli örnek hesapları (yalnız bu bilgisayar). Adres: /yetkili", ""]
    kimlik = {}
    for k, ad, gorev, ist in CALISAN:
        sifre = secrets.token_urlsafe(9)
        kimlik[k] = yetkili.calisan_ekle(None, ad, EK + k, sifre, gorev, ist)
        satir.append(f"{ad:<16} {yetkili.GOREV[gorev]:<20} kullanıcı: {EK + k:<24} şifre: {sifre}")
    y = {"id": kimlik["yonetici"], "gorev": "yonetici", "istasyon_id": None}
    with baglan() as b:
        uye = [b.execute("INSERT INTO uyeler (ad, eposta, sifre) VALUES (%s, %s, '-') RETURNING id", (ad, f"{EK}{n}@example.invalid")).fetchone()[0] for n, ad in enumerate(KISI)]
    n = 0
    for ist, denetci in ((MANISA, ("manisa.denetci1", "manisa.denetci2")), (IZMIR, ("izmir.denetci",))):
        for gun in (bugun() + timedelta(days=g) for g in range(-9, 6)):
            if randevu.kapali_neden(gun):
                continue
            for saat in sorted(r.sample(randevu.SAATLER, 7)):
                n += 1
                arac = r.choice(["otomobil"] * 5 + ["kamyonet", "motosiklet", "minibus"])
                plaka = f"{45 if ist == MANISA else 35} {''.join(r.choices('ABCDEFGHKLMNPRSTUVYZ', k=3))} {r.randint(100, 999)}"
                with baglan() as b:
                    no = b.execute("INSERT INTO randevular (kod, uye_id, plaka, arac, istasyon_id, tarih, saat, sira) VALUES (%s, %s, %s, %s, %s, %s, %s, 1) ON CONFLICT DO NOTHING RETURNING id",
                                   (secrets.token_hex(4).upper(), uye[n % len(uye)], plaka, arac, ist, gun, saat)).fetchone()
                zaman = datetime.combine(gun, saat)
                if not no or zaman > an:
                    continue
                no, zar = no[0], r.random()
                if zar < .1:
                    yetkili.gelmedi(y, no, zaman + timedelta(minutes=30))
                    continue
                yetkili.geldi(y, no, r.choice([0, 0, 0, 0, 1, 3]), arac != "motosiklet" and r.random() < .5, False, r.choice(["nakit", "kart", "kart"]), zaman)
                sonuc, kusur, metin = r.choice(KUSUR) if zar > .68 else ("kusursuz", [], "")
                yetkili.sonuc_yaz(y, no, sonuc, kimlik[r.choice(denetci)], kusur, metin, zaman + timedelta(minutes=35))
    DOSYA.write_text("\n".join(satir) + "\n", encoding="utf-8")


if __name__ == "__main__":
    hazirla()
    with baglan() as b:
        if b.info.host not in ("localhost", "127.0.0.1", "::1"):
            sys.exit("Örnek veri yalnız bu bilgisayardaki veritabanına eklenir.")
    sil()
    if "--sil" in sys.argv:
        print("Örnek veri silindi.")
    else:
        ekle()
        print(f"Örnek veri eklendi. Hesaplar: {DOSYA}")
