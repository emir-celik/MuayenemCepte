CREATE TABLE IF NOT EXISTS uyeler (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ad         text NOT NULL,
    eposta     text NOT NULL UNIQUE,
    sifre      text NOT NULL,
    olusturma  timestamptz NOT NULL DEFAULT now()
);
-- Tarayıcıdaki anahtarın kendisi değil özeti saklanır.
CREATE TABLE IF NOT EXISTS oturumlar (
    ozet    text PRIMARY KEY,
    uye_id  bigint NOT NULL REFERENCES uyeler ON DELETE CASCADE,
    bitis   timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS randevular (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kod          text NOT NULL UNIQUE,
    plaka        text NOT NULL,
    arac         text NOT NULL,
    istasyon_id  integer NOT NULL,
    tarih        date NOT NULL,
    saat         time NOT NULL,
    sira         smallint NOT NULL,
    durum        text NOT NULL DEFAULT 'etkin' CHECK (durum IN ('etkin', 'iptal', 'gecti')),
    olusturma    timestamptz NOT NULL DEFAULT now()
);
ALTER TABLE randevular ADD COLUMN IF NOT EXISTS uye_id bigint REFERENCES uyeler ON DELETE CASCADE;
-- Üyelikten önceki randevuların sahibi yok; plakayı kilitlemesinler.
UPDATE randevular SET durum = 'iptal' WHERE uye_id IS NULL AND durum = 'etkin';
-- Aynı istasyon, saat ve kanal iki kişiye verilemez.
CREATE UNIQUE INDEX IF NOT EXISTS randevu_yer ON randevular (istasyon_id, tarih, saat, sira) WHERE durum = 'etkin';
-- Bir plakanın tek etkin randevusu olur.
CREATE UNIQUE INDEX IF NOT EXISTS randevu_plaka ON randevular (plaka) WHERE durum = 'etkin';
CREATE INDEX IF NOT EXISTS randevu_uye ON randevular (uye_id);

-- Yetkililer üyelerden ayrı durur; üye hesabı hiçbir yolla yetki kazanamaz.
CREATE TABLE IF NOT EXISTS yetkililer (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kullanici    text NOT NULL UNIQUE,
    ad           text NOT NULL,
    sifre        text NOT NULL,
    gorev        text NOT NULL CHECK (gorev IN ('yonetici', 'gorevli', 'denetci')),
    istasyon_id  integer,
    etkin        boolean NOT NULL DEFAULT true,
    olusturma    timestamptz NOT NULL DEFAULT now(),
    CHECK (gorev = 'yonetici' OR istasyon_id IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS yetkili_oturumlar (
    ozet        text PRIMARY KEY,
    yetkili_id  bigint NOT NULL REFERENCES yetkililer ON DELETE CASCADE,
    bitis       timestamptz NOT NULL
);
ALTER TABLE randevular
    ADD COLUMN IF NOT EXISTS gelis       text CHECK (gelis IN ('geldi', 'gelmedi')),
    ADD COLUMN IF NOT EXISTS gelis_an    timestamp,
    ADD COLUMN IF NOT EXISTS sonuc       text CHECK (sonuc IN ('kusursuz', 'hafif', 'agir', 'emniyetsiz')),
    ADD COLUMN IF NOT EXISTS sonuc_an    timestamp,
    ADD COLUMN IF NOT EXISTS denetci_id  bigint REFERENCES yetkililer,
    ADD COLUMN IF NOT EXISTS kusurlar    text[] NOT NULL DEFAULT '{}',
    ADD COLUMN IF NOT EXISTS aciklama    text NOT NULL DEFAULT '',
    ADD COLUMN IF NOT EXISTS tekrar      boolean NOT NULL DEFAULT false,
    ADD COLUMN IF NOT EXISTS gecikme_ay  integer NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS u_muayene   numeric(10,2) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS u_gecikme   numeric(10,2) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS u_egzoz     numeric(10,2) NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS odeme       text CHECK (odeme IN ('nakit', 'kart', 'ucretsiz'));
CREATE INDEX IF NOT EXISTS randevu_gun ON randevular (tarih, istasyon_id);
-- Paneldeki her işlemi kimin, ne zaman yaptığı.
CREATE TABLE IF NOT EXISTS randevu_islemleri (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    randevu_id  bigint NOT NULL REFERENCES randevular ON DELETE CASCADE,
    yetkili_id  bigint NOT NULL REFERENCES yetkililer,
    an          timestamp NOT NULL,
    islem       text NOT NULL
);
CREATE INDEX IF NOT EXISTS islem_randevu ON randevu_islemleri (randevu_id);
CREATE TABLE IF NOT EXISTS araclar (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    uye_id    bigint NOT NULL REFERENCES uyeler ON DELETE CASCADE,
    plaka     text NOT NULL,
    arac      text NOT NULL,
    muayene   date,
    sigorta   date,
    egzoz     date,
    UNIQUE (uye_id, plaka)
);
