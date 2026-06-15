import json
import logging
import time

from django.conf import settings

logger = logging.getLogger("jobs")

ALLOWED_CATEGORIES = [
    "Food",
    "Shopping",
    "Travel",
    "Transport",
    "Utilities",
    "Cash Withdrawal",
    "Entertainment",
    "Other",
]

PREFERRED_MODELS = [
    "gemini-2.5-flash",
]

MAX_RETRIES = 3
_selected_model: str | None = None


def _get_client():
    from google import genai
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def _resolve_model(client) -> str:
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
                logger.info(f"Gemini model selected: {candidate}")
                return candidate

    except Exception as exc:
        logger.warning(
            f"Could not list Gemini models: {exc}. "
            f"Falling back to {PREFERRED_MODELS[0]}"
        )

    _selected_model = PREFERRED_MODELS[0]
    return _selected_model


def classify_categories(transactions: list[dict]) -> list[dict]:
    """
    Classify all uncategorised transactions in one Gemini request.
    """

    uncategorised_indices = [
        i
        for i, t in enumerate(transactions)
        if str(t.get("category", "")).strip().lower()
        in ("", "uncategorised")
    ]

    if not uncategorised_indices:
        logger.info("No uncategorised transactions found.")
        return transactions

    batch = [
        {
            "index": i,
            "merchant": transactions[i].get("merchant", ""),
            "amount": str(transactions[i].get("amount", "")),
            "notes": transactions[i].get("notes", ""),
        }
        for i in uncategorised_indices
    ]

    prompt = (
        "You are a financial transaction categorizer.\n\n"
        f"Allowed categories:\n{', '.join(ALLOWED_CATEGORIES)}\n\n"
        "Return ONLY valid JSON.\n"
        'Example: [{"index":0,"category":"Food"}]\n\n'
        f"Transactions:\n{json.dumps(batch, indent=2)}"
    )

    client = _get_client()
    model = _resolve_model(client)

    raw_response = None

    from google.genai import types

    for attempt in range(1, MAX_RETRIES + 1):

        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                    max_output_tokens=2048,
                ),
            )

            raw_response = response.text.strip()

            if raw_response.startswith("```"):
                raw_response = raw_response.replace("```json", "")
                raw_response = raw_response.replace("```", "")
                raw_response = raw_response.strip()

            classifications = json.loads(raw_response)

            index_to_category = {
                item["index"]: item["category"]
                for item in classifications
                if "index" in item and "category" in item
            }

            for i in uncategorised_indices:

                category = index_to_category.get(i, "Other")

                if category not in ALLOWED_CATEGORIES:
                    category = "Other"

             
                transactions[i]["category"] = category

                transactions[i]["llm_category"] = category

                transactions[i]["llm_raw_response"] = None

                transactions[i]["llm_failed"] = False

            logger.info(
                f"Gemini classification succeeded "
                f"(model={model}, rows={len(uncategorised_indices)})"
            )

            return transactions

        except Exception as exc:

            logger.warning(
                f"Gemini attempt {attempt}/{MAX_RETRIES} failed: {exc}"
            )

            if attempt < MAX_RETRIES:
                wait_time = 2 ** attempt
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)

    logger.error(
        f"Gemini classification failed after {MAX_RETRIES} attempts."
    )

    for i in uncategorised_indices:

        transactions[i]["category"] = "Other"

        transactions[i]["llm_category"] = None

        transactions[i]["llm_raw_response"] = raw_response

        transactions[i]["llm_failed"] = True

    return transactions