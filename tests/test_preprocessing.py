
from src.preprocessing import (
    normalize_text,
    normalize_company_number
)


def test_normalize_text_lowercase():
    assert normalize_text("ACME INDUSTRIES") == "acme industries"


def test_normalize_text_removes_punctuation():
    assert normalize_text("ABC Pvt. Ltd.") == "abc pvt ltd"


def test_normalize_text_removes_extra_spaces():
    assert normalize_text("  Green   Tech   Limited  ") == (
        "green tech limited"
    )


def test_normalize_text_handles_none():
    assert normalize_text(None) == ""


def test_normalize_company_number():
    assert normalize_company_number(
        "U12345 MH 2020 PTC 123456"
    ) == "U12345MH2020PTC123456"


def test_normalize_company_number_case():
    assert normalize_company_number(
        "u12345mh2020ptc123456"
    ) == "U12345MH2020PTC123456"
