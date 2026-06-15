import pytest
from decimal import Decimal
from services.csv_cleaner import clean_csv, parse_date, parse_amount


def test_parse_date_formats():
    assert str(parse_date("01-01-2024")) == "2024-01-01"
    assert str(parse_date("2024/01/02")) == "2024-01-02"
    assert str(parse_date("2024-01-03")) == "2024-01-03"
    assert parse_date("") is None
    assert parse_date(None) is None


def test_parse_amount():
    assert parse_amount("$100") == Decimal("100")
    assert parse_amount("5000") == Decimal("5000")
    assert parse_amount("$2000") == Decimal("2000")
    assert parse_amount("") is None


def test_clean_csv_deduplication(sample_csv_file):
    rows, raw_count, clean_count = clean_csv(sample_csv_file)
    assert raw_count == 6
    assert clean_count == 5  # TXN003 is duplicate of TXN001


def test_clean_csv_currency_uppercase(sample_csv_file):
    rows, _, _ = clean_csv(sample_csv_file)
    for row in rows:
        assert row["currency"] == row["currency"].upper()


def test_clean_csv_status_uppercase(sample_csv_file):
    rows, _, _ = clean_csv(sample_csv_file)
    for row in rows:
        assert row["status"] == row["status"].upper()


def test_clean_csv_blank_category_filled(sample_csv_file):
    rows, _, _ = clean_csv(sample_csv_file)
    for row in rows:
        assert row["category"] != ""
        assert row["category"] is not None


def test_clean_csv_amount_decimal(sample_csv_file):
    rows, _, _ = clean_csv(sample_csv_file)
    for row in rows:
        if row["amount"] is not None:
            assert isinstance(row["amount"], Decimal)
