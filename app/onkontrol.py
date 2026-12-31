"""Evde yapılabilecek kontroller: anahtar, başlık, nasıl bakılacağı."""

LISTE = [
    ("Işıklar", [
        ("far", "Kısa ve uzun farlar", "Duvara tutun. İkisi de yanmalı, ışık çok yukarı bakmamalı."),
        ("sinyal", "Sinyaller ve dörtlüler", "Dörtlüleri yakıp aracın çevresinde dolaşın."),
        ("stop", "Fren, park ve geri vites lambaları", "Biri frene basarken arkadan bakın."),
        ("plakaisik", "Plaka lambası ve plakalar", "Plakalar okunmalı, sabit durmalı ve gece aydınlanmalı."),
    ]),
    ("Lastik ve fren", [
        ("dis", "Lastik diş derinliği", "Dişler en az 1,6 mm olmalı. Yanakta kesik veya şişlik olmamalı."),
        ("aks", "Aynı akstaki lastikler", "Öndeki iki lastik birbiriyle, arkadaki iki lastik birbiriyle aynı olmalı."),
        ("fren", "Fren ve el freni", "Fren pedalı sert olmalı. El freni aracı yokuşta tutmalı."),
        ("direksiyon", "Direksiyon", "Boşluk, ses veya bir yana çekme olmamalı."),
    ]),
    ("Kabin ve cam", [
        ("cam", "Ön cam, silecek ve su", "Sürücünün önünde çatlak olmamalı. Silecek camı silmeli, su gelmeli."),
        ("ayna", "Aynalar ve korna", "Aynalar kırık olmamalı, korna çalmalı."),
        ("kemer", "Emniyet kemerleri", "Bütün kemerler takılmalı ve hızlı çekince kilitlenmeli."),
        ("ikaz", "Gösterge uyarı ışıkları", "Motor çalışınca fren, ABS ve hava yastığı ışıkları sönmeli."),
    ]),
    ("Alt taraf ve ekipman", [
        ("kacak", "Yağ, su ve yakıt kaçağı", "Araç bir gece durduktan sonra altına bakın. Leke olmamalı."),
        ("egzoz", "Egzoz", "Aşırı ses, koyu duman veya kopuk parça olmamalı."),
        ("ekipman", "Ekipman", "Stepne, yangın tüpü, ilk yardım seti ve üçgen reflektör araçta olmalı."),
        ("ruhsat", "Ruhsat ile araç aynı mı?", "Renk, yakıt türü ve şasi numarası ruhsattakiyle aynı olmalı."),
    ]),
]
