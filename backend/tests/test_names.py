import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from clean_names import clean_name, split_pack  # noqa: E402


@pytest.mark.parametrize("raw, clean", [
    ("AASHIRVAAD ATTA 10 KG 446.7", "AASHIRVAAD ATTA 10 KG"),
    ("TIDE 1KG 140", "TIDE 1 KG"),
    ("KERA 1L 340", "KERA 1 L"),
    ("SOLERO MIRCHI POW 500 115", "SOLERO MIRCHI POW 500"),
    ("CORN FLOUR LOOSE 52", "CORN FLOUR LOOSE"),
    ("FOGG 120 ML RS 180", "FOGG 120 ML"),
    ("COCONUT POWDER I KG 249", "COCONUT POWDER 1 KG"),
    ("FREEDOM 5LI", "FREEDOM 5 L"),
    ("MAAGI 280 GM", "MAGGI 280 G"),
    ("MAGGI 400", "MAGGI 400"),
    ("RIN SOAP RS 10", "RIN SOAP RS 10"),
    ("WHITE 3 IN 1", "WHITE 3 IN 1"),
    ("MR.WHITE 3 KG + 1", "MR.WHITE 3 KG + 1"),
    ("SPRITE 1.25", "SPRITE 1.25"),
    ("KONARK SALT(M)", "KONARK SALT (M)"),
])
def test_clean_name(raw, clean):
    assert clean_name(raw) == clean


@pytest.mark.parametrize("raw, mrp, clean", [
    ("SONY GINGER & GARLIC 1 300", "120", "SONY GINGER & GARLIC 1"),
    ("ANJEER M 1280", "1700", "ANJEER M"),
    ("MILK MAID 149", "149", "MILK MAID"),
    ("VIM BAR 10", "10", "VIM BAR RS 10"),
    ("MAGGI 400", "90", "MAGGI 400"),
    ("KASKAS 50", "110", "KASKAS 50"),
    ("TARBUJ 100", "100", "TARBUJ 100"),
    ("KAJU YELLOW 210", "900", "KAJU YELLOW 210"),
    ("PEARS RS 38", "50", "PEARS RS 38"),
    ("SPRITE 1.25", "68", "SPRITE 1.25"),
    ("WHITE 3 IN 1", "40", "WHITE 3 IN 1"),
])
def test_lone_numbers(raw, mrp, clean):
    assert clean_name(raw, mrp) == clean


@pytest.mark.parametrize("name, rest, size", [
    ("TEJ 500 ML", "TEJ", "500 ML"),
    ("GEEMINI TEA 100 G RLF", "GEEMINI TEA RLF", "100 G"),
    ("3ROSES 100 G", "3ROSES", "100 G"),
    ("TOOR DAL SC 1 KG", "TOOR DAL SC", "1 KG"),
    ("SOAP 50+10 G", "SOAP 50+10 G", ""),
    ("SANTOOR 4*75 G", "SANTOOR 4*75 G", ""),
    ("MAGGI 400", "MAGGI 400", ""),
    ("GEEMINI TEA 500 KG", "GEEMINI TEA 500 KG", ""),
    ("SOAP 150 G*3", "SOAP 150 G*3", ""),
])
def test_split_pack(name, rest, size):
    assert split_pack(name) == (rest, size)
