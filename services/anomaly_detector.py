import logging
from decimal import Decimal
from statistics import median

logger = logging.getLogger("jobs")

DOMESTIC_MERCHANTS = {"swiggy", "ola", "irctc"}


def detect_anomalies(transactions: list[dict]) -> list[dict]:
    """
    Applies two anomaly detection rules:
    1. Amount > 3x median per account_id
    2. Domestic merchant using USD currency
    """

    account_amounts: dict[str, list[Decimal]] = {}
    for txn in transactions:
        acc = txn.get("account_id", "")
        amt = txn.get("amount")
        if acc and amt is not None:
            account_amounts.setdefault(acc, []).append(amt)

    account_medians: dict[str, Decimal] = {}
    for acc, amounts in account_amounts.items():
        if amounts:
            sorted_amounts = sorted(amounts)
            account_medians[acc] = Decimal(str(median([float(a) for a in sorted_amounts])))

    results = []
    for txn in transactions:
        txn = dict(txn)
        txn.setdefault("is_anomaly", False)
        txn.setdefault("anomaly_reason", None)

        acc = txn.get("account_id", "")
        amt = txn.get("amount")
        currency = txn.get("currency", "")
        merchant = txn.get("merchant", "")

        reasons = []

        if acc and amt is not None and acc in account_medians:
            med = account_medians[acc]
            if med > 0 and amt > 3 * med:
                reasons.append("Statistical outlier: amount exceeds 3x account median")


        if currency == "USD" and merchant.strip().lower() in DOMESTIC_MERCHANTS:
            reasons.append(f"Domestic merchant ({merchant}) with USD transaction")

        if reasons:
            txn["is_anomaly"] = True
            txn["anomaly_reason"] = "; ".join(reasons)
            logger.info(f"Anomaly detected for txn={txn.get('txn_id')}: {txn['anomaly_reason']}")

        results.append(txn)

    anomaly_count = sum(1 for t in results if t["is_anomaly"])
    logger.info(f"Anomaly detection complete: {anomaly_count} anomalies found")
    return results
