"""Türkiye plaka biçimi denetimi."""

import re

from app.hata import KullaniciHatasi

IL_KODU = dict(enumerate("""Adana Adıyaman Afyonkarahisar Ağrı Amasya Ankara Antalya Artvin Aydın Balıkesir Bilecik Bingöl Bitlis Bolu Burdur Bursa
Çanakkale Çankırı Çorum Denizli Diyarbakır Edirne Elazığ Erzincan Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari Hatay Isparta Mersin İstanbul İzmir Kars
Kastamonu Kayseri Kırklareli Kırşehir Kocaeli Konya Kütahya Malatya Manisa Kahramanmaraş Mardin Muğla Muş Nevşehir Niğde Ordu Rize Sakarya Samsun Siirt Sinop Sivas
Tekirdağ Tokat Trabzon Tunceli Şanlıurfa Uşak Van Yozgat Zonguldak Aksaray Bayburt Karaman Kırıkkale Batman Şırnak Bartın Ardahan Iğdır Yalova Karabük Kilis Osmaniye Düzce""".split(), 1))
# Harf sayısına göre izin verilen rakam sayısı
_RAKAM = {1: (4, 5), 2: (3, 4), 3: (2, 3)}
ORNEK = "Örnek: 45 ASD 23"


class PlakaHatasi(KullaniciHatasi):
    pass


def duzelt(ham: str) -> str:
    """Geçerli plakayı "45 ASD 23" biçiminde döndürür, değilse nedenini söyler."""
    p = re.sub(r"[\s.-]+", "", ham).replace("i", "I").replace("ı", "I").upper()
    if not p:
        raise PlakaHatasi(f"Plaka yazın. {ORNEK}")
    if m := re.match(r"[0-9](?![0-9])", p):
        raise PlakaHatasi(f"Plaka iki rakamlı il koduyla başlar. {m[0]} yerine 0{m[0]} yazın." if m[0] != "0" else f"İl kodu 01 ile 81 arasında olmalı. {ORNEK}")
    e = re.fullmatch(r"([0-9]+)([^\W\d_]*)([0-9]*)", p)
    if not e or len(e[1]) != 2 or not 1 <= int(e[1]) <= 81:
        raise PlakaHatasi(f"İl kodu 01 ile 81 arasında iki rakam olmalı. {ORNEK}")
    il, harf, rakam = e.groups()
    if yanlis := sorted(set(re.findall(r"[^A-Z]|[QWX]", harf))):
        raise PlakaHatasi(f"Plakada {', '.join(yanlis)} harfi kullanılmaz. {ORNEK}")
    if not 1 <= len(harf) <= 3:
        raise PlakaHatasi(f"İl kodundan sonra 1-3 harf olmalı. {ORNEK}")
    az, cok = _RAKAM[len(harf)]
    if not az <= len(rakam) <= cok or int(rakam) == 0:
        raise PlakaHatasi(f"{len(harf)} harfli plakanın sonunda {az} veya {cok} rakam olmalı. {ORNEK}")
    return f"{il} {harf} {rakam}"


def il(plaka: str) -> str:
    return IL_KODU[int(plaka[:2])]
