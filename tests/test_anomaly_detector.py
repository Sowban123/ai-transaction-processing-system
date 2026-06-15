import pytest
from decimal import Decimal
from services.anomaly_detector import detect_anomalies


def make_txn(**kwargs):
    defaults = {
        "txn_id": "T1",
        "merchant": "Amazon",
        "amount": Decimal("100"),
        "currency": "INR",
        "account_id": "ACC001",
        "category": "Shopping",
        "status": "SUCCESS",
    }
    defaults.update(kwargs)
    return defaults


def test_statistical_outlier_detected():
    transactions = [
        make_txn(txn_id="T1", amount=Decimal("100")),
        make_txn(txn_id="T2", amount=Decimal("110")),
        make_txn(txn_id="T3", amount=Decimal("105")),
        make_txn(txn_id="T4", amount=Decimal("50000")),  # outlier
    ]
    result = detect_anomalies(transactions)
    anomalies = [t for t in result if t["is_anomaly"]]
    assert len(anomalies) == 1
    assert anomalies[0]["txn_id"] == "T4"
    assert "Statistical outlier" in anomalies[0]["anomaly_reason"]


def test_domestic_merchant_usd_flagged():
    transactions = [
        make_txn(txn_id="T1", merchant="Swiggy", currency="USD", amount=Decimal("100")),
    ]
    result = detect_anomalies(transactions)
    assert result[0]["is_anomaly"] is True
    assert "Domestic merchant" in result[0]["anomaly_reason"]


def test_domestic_merchant_inr_not_flagged():
    transactions = [
        make_txn(txn_id="T1", merchant="Swiggy", currency="INR", amount=Decimal("100")),
        make_txn(txn_id="T2", merchant="Swiggy", currency="INR", amount=Decimal("110")),
        make_txn(txn_id="T3", merchant="Swiggy", currency="INR", amount=Decimal("105")),
    ]
    result = detect_anomalies(transactions)
    assert all(not t["is_anomaly"] for t in result)


def test_no_anomalies_normal_data():
    transactions = [
        make_txn(txn_id=f"T{i}", amount=Decimal("100")) for i in range(5)
    ]
    result = detect_anomalies(transactions)
    assert all(not t["is_anomaly"] for t in result)
