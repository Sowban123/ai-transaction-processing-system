import logging
import re
from decimal import Decimal, InvalidOperation
from datetime import datetime

import pandas as pd

logger = logging.getLogger("jobs")

DATE_FORMATS = [
    "%d-%m-%Y",
    "%Y/%m/%d",
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%d/%m/%Y",
]


def clean_text(value):
    """
    Convert NaN/None to empty string.
    """
    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.lower() in ("nan", "none", "null"):
        return ""

    return value


def parse_date(value):
    if pd.isna(value) or str(value).strip() == "":
        return None

    value = str(value).strip()

    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue

    return None


def parse_amount(value):
    if pd.isna(value) or str(value).strip() == "":
        return None

    value = str(value).strip()

    value = re.sub(r"[^\d.]", "", value)

    if not value:
        return None

    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def clean_csv(file_path: str) -> tuple[list[dict], int, int]:
    """
    Reads and cleans CSV.

    Returns:
        cleaned_rows,
        raw_count,
        clean_count
    """

    try:
        df = pd.read_csv(file_path, dtype=str)


        df = df.fillna("")

    except Exception as exc:
        logger.error(f"Failed to read CSV: {exc}")
        raise

    raw_count = len(df)

    logger.info(f"CSV loaded: {raw_count} raw rows")

    df = df.drop_duplicates()

    rows = []

    for _, row in df.iterrows():

        txn_id = clean_text(row.get("txn_id"))
        merchant = clean_text(row.get("merchant"))
        currency = clean_text(row.get("currency")).upper()
        status_val = clean_text(row.get("status")).upper()
        category = clean_text(row.get("category"))
        account_id = clean_text(row.get("account_id"))
        notes = clean_text(row.get("notes"))

        date_val = parse_date(row.get("date"))
        amount = parse_amount(row.get("amount"))


        if not category:
            category = "Uncategorised"

        rows.append(
            {
                "txn_id": txn_id,
                "date": date_val,
                "merchant": merchant,
                "amount": amount,
                "currency": currency,
                "status": status_val,
                "category": category,
                "account_id": account_id,
                "notes": notes,
            }
        )

    clean_count = len(rows)

    logger.info(
        f"CSV cleaned: {clean_count} clean rows "
        f"(removed {raw_count - clean_count} duplicates)"
    )

    return rows, raw_count, clean_count