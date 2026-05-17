from __future__ import annotations

import pytest

from cardiosense.risk import risk_band, validate_patient_input


VALID_PAYLOAD = {
    "age": 52,
    "sex": 1,
    "cp": 4,
    "trestbps": 130,
    "chol": 245,
    "fbs": 0,
    "restecg": 1,
    "thalach": 150,
    "exang": 0,
    "oldpeak": 1.0,
    "slope": 2,
    "ca": 0,
    "thal": 3,
}


def test_validate_patient_input_accepts_valid_payload() -> None:
    result = validate_patient_input(VALID_PAYLOAD)
    assert result["age"] == 52.0
    assert result["oldpeak"] == 1.0


def test_validate_patient_input_rejects_out_of_range_age() -> None:
    payload = {**VALID_PAYLOAD, "age": 10}
    with pytest.raises(ValueError, match="Age"):
        validate_patient_input(payload)


def test_validate_patient_input_rejects_invalid_thal_value() -> None:
    payload = {**VALID_PAYLOAD, "thal": 4}
    with pytest.raises(ValueError, match="Thalassemia"):
        validate_patient_input(payload)


def test_risk_band_boundaries() -> None:
    assert risk_band(0.1) == "low"
    assert risk_band(0.4) == "medium"
    assert risk_band(0.8) == "high"

