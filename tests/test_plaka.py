import pytest

from app.plaka import PlakaHatasi, duzelt, il


@pytest.mark.parametrize("ham,sonuc", [("45abc123", "45 ABC 123"), ("45-abc-123", "45 ABC 123"), ("35 iz 1234", "35 IZ 1234"), ("06 a 1234", "06 A 1234"),
                                       ("34 A 12345", "34 A 12345"), ("02 ASD 23", "02 ASD 23"), ("81 ab 123", "81 AB 123")])
def test_gecerli(ham, sonuc):
    assert duzelt(ham) == sonuc


@pytest.mark.parametrize("ham", ["", "2 ASD 23", "82 ABC 123", "00 A 1234", "0 ABC 12", "45 ABCD 12", "45 ABC 1", "45 ABC 1234", "45 A 123", "45 AB 12", "35 İŞ 123", "35 QA 123",
                                 "35 WX 123", "ABC", "45", "45 123", "345 ABC 12", "45 ABC 00", "45 ABC 12 A", "٤٥ ABC 12"])
def test_gecersiz(ham):
    with pytest.raises(PlakaHatasi):
        duzelt(ham)


def test_il_adi():
    assert [il(p) for p in ("01 A 1234", "34 A 1234", "45 A 1234", "81 A 1234")] == ["Adana", "İstanbul", "Manisa", "Düzce"]
