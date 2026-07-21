import joblib
import pandas as pd

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(BASE_DIR, "match_model.pkl")

model = joblib.load(model_path)


def normalize_urgency(urgency: str) -> str:
    if not urgency:
        return "medium"

    urgency = urgency.lower().strip()

    if urgency in ["fast", "urgent", "high"]:
        return "high"
    elif urgency in ["medium", "normal"]:
        return "medium"
    elif urgency in ["low", "slow"]:
        return "low"
    else:
        return "medium"


def calculate_ai_score(data):
    fixed_data = data.copy()

    fixed_data["urgency_level"] = normalize_urgency(
        fixed_data.get("urgency_level") or fixed_data.get("urgency")
    )

    df = pd.DataFrame([fixed_data])

    base_score = model.predict_proba(df)[0][1]

    # Use both possible field names
    distance = (
        fixed_data.get("distance_km")
        or fixed_data.get("distanceKm")
        or fixed_data.get("distance")
        or 5
    )

    urgency = fixed_data.get("urgency_level", "medium")

    help_type = str(
        fixed_data.get("helpType") or fixed_data.get("help_type") or ""
    ).lower()

    # Distance effect
    if distance <= 0.5:
        base_score += 0.15
    elif distance <= 2:
        base_score += 0.08
    elif distance <= 10:
        base_score += 0.02
    else:
        base_score -= 0.12

    # Urgency effect
    if urgency == "high":
        base_score += 0.08
    elif urgency == "low":
        base_score -= 0.06

    # Help type effect
    if help_type in ["medicine", "תרופות", "קניות", "food", "shopping"]:
        base_score += 0.04
    elif help_type in ["transport", "הסעה"]:
        base_score -= 0.03

    # Stable variation by request id, not random every refresh
    request_id = str(fixed_data.get("request_id") or fixed_data.get("id") or "")
    variation = (sum(ord(ch) for ch in request_id) % 17) / 100 - 0.08
    base_score += variation

    base_score = max(0.05, min(base_score, 0.99))

    return round(float(base_score), 3)
