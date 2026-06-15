import json
import logging
import time
from collections import Counter
from decimal import Decimal

from django.conf import settings

logger = logging.getLogger("jobs")

MAX_RETRIES = 3

PREFERRED_MODELS = [
    "gemini-2.5-flash",
]

_selected_model: str | None = None


def _get_client():
    from google import genai  
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def _resolve_model(client) -> str:
    """Pick the best available model (shared logic, mirrors gemini_classifier)."""
    global _selected_model
    if _selected_model:
        return _selected_model

    try:
        available = {
            m.name.split("/")[-1]
            for m in client.models.list()
            if "generateContent" in (m.supported_actions or [])
        }
        for candidate in PREFERRED_MODELS:
            if candidate in available:
                _selected_model = candidate
                logger.info(f"Gemini model selected (summary): {candidate}")
                return _selected_model
    except Exception as exc:
        logger.warning(f"Could not list Gemini models: {exc}. Falling back to {PREFERRED_MODELS[0]}")

    _selected_model = PREFERRED_MODELS[0]
    return _selected_model


def generate_summary(transactions: list[dict]) -> dict:
    """
    Aggregates spend stats then makes ONE Gemini call for narrative + risk_level.
    Always returns a valid dict — Gemini failure produces a safe default.
    """
    total_inr = Decimal("0")
    total_usd = Decimal("0")
    merchant_counter: Counter = Counter()
    anomaly_count = 0

    for txn in transactions:
        amt = txn.get("amount") or Decimal("0")
        currency = txn.get("currency", "").upper()
        merchant = txn.get("merchant", "")

        if currency == "INR":
            total_inr += Decimal(str(amt))
        elif currency == "USD":
            total_usd += Decimal(str(amt))

        if merchant:
            merchant_counter[merchant] += 1

        if txn.get("is_anomaly"):
            anomaly_count += 1

    top_merchants = [m for m, _ in merchant_counter.most_common(3)]

    prompt = (
        "You are a financial risk analyst. Analyze the transaction data below and "
        "return ONLY valid JSON — no markdown, no explanation.\n\n"
        f"Total spend (INR): {float(total_inr):.2f}\n"
        f"Total spend (USD): {float(total_usd):.2f}\n"
        f"Top merchants: {', '.join(top_merchants) if top_merchants else 'N/A'}\n"
        f"Flagged anomalies: {anomaly_count}\n\n"
        "Respond with exactly this structure:\n"
        '{"narrative": "<2-3 sentence summary of spending and risk>", "risk_level": "<low|medium|high>"}'
    )

    narrative = "Narrative generation unavailable — Gemini call failed."
    risk_level = "low"
    raw: str | None = None

    client = _get_client()
    model = _resolve_model(client)

    from google.genai import types  

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    max_output_tokens=512,
                    temperature=0.2,
                ),
            )
            raw = response.text.strip()

            if raw.startswith("```"):
                raw = raw.strip("`").strip()
                if raw.startswith("json"):
                    raw = raw[4:].strip()

            parsed = json.loads(raw)
            narrative = parsed.get("narrative", narrative)
            risk_level = parsed.get("risk_level", "low")

            if risk_level not in ("low", "medium", "high"):
                risk_level = "low"

            logger.info(
                f"Gemini narrative generated (model={model}, "
                f"risk_level={risk_level}, attempt={attempt})"
            )
            break

        except Exception as exc:
            logger.warning(f"Gemini narrative attempt {attempt}/{MAX_RETRIES} failed: {exc}")
            if attempt < MAX_RETRIES:
                wait = 2 ** attempt
                logger.info(f"Retrying in {wait}s …")
                time.sleep(wait)
            else:
                logger.error("Gemini narrative permanently failed. Using safe defaults.")

    return {
        "total_spend_inr": total_inr,
        "total_spend_usd": total_usd,
        "top_merchants": top_merchants,
        "anomaly_count": anomaly_count,
        "narrative": narrative,
        "risk_level": risk_level,
    }
