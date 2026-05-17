from __future__ import annotations

from .config import FEATURES, FEATURE_LABELS

RANGES = {
    "age": (18, 100),
    "sex": (0, 1),
    "cp": (1, 4),
    "trestbps": (80, 220),
    "chol": (100, 600),
    "fbs": (0, 1),
    "restecg": (0, 2),
    "thalach": (60, 230),
    "exang": (0, 1),
    "oldpeak": (0, 7),
    "slope": (1, 3),
    "ca": (0, 4),
    "thal": (3, 7),
}

VALID_DISCRETE = {
    "sex": {0, 1},
    "cp": {1, 2, 3, 4},
    "fbs": {0, 1},
    "restecg": {0, 1, 2},
    "exang": {0, 1},
    "slope": {1, 2, 3},
    "ca": {0, 1, 2, 3, 4},
    "thal": {3, 6, 7},
}


def validate_patient_input(payload: dict[str, object]) -> dict[str, float]:
    values: dict[str, float] = {}
    missing = [feature for feature in FEATURES if feature not in payload]
    if missing:
        raise ValueError(f"Missing required inputs: {missing}")

    for feature in FEATURES:
        try:
            value = float(payload[feature])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{FEATURE_LABELS[feature]} must be numeric.") from exc

        lower, upper = RANGES[feature]
        if value < lower or value > upper:
            raise ValueError(f"{FEATURE_LABELS[feature]} must be between {lower} and {upper}.")

        if feature in VALID_DISCRETE and int(value) not in VALID_DISCRETE[feature]:
            valid = sorted(VALID_DISCRETE[feature])
            raise ValueError(f"{FEATURE_LABELS[feature]} must be one of {valid}.")

        values[feature] = value
    return values


def risk_band(probability: float) -> str:
    if probability < 0 or probability > 1:
        raise ValueError("Probability must be between 0 and 1.")
    if probability < 0.33:
        return "low"
    if probability < 0.66:
        return "medium"
    return "high"


def top_contributing_factors(
    values: dict[str, float], feature_importance: dict[str, float], limit: int = 5
) -> list[dict[str, float | str]]:
    rows = []
    max_importance = max(feature_importance.values()) if feature_importance else 1.0
    for feature, importance in feature_importance.items():
        rows.append(
            {
                "feature": FEATURE_LABELS.get(feature, feature),
                "input_value": values.get(feature, 0.0),
                "relative_importance": round(float(importance) / max_importance, 3),
            }
        )
    return sorted(rows, key=lambda row: row["relative_importance"], reverse=True)[:limit]

