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
