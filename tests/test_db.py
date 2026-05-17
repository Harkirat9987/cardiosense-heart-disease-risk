from __future__ import annotations

from cardiosense.db import load_prediction_history, save_prediction
from test_risk import VALID_PAYLOAD


def test_save_and_load_prediction(tmp_path) -> None:
    db_path = tmp_path / "predictions.sqlite3"
    row_id = save_prediction(db_path, VALID_PAYLOAD, 0.72, 1, "high")
    history = load_prediction_history(db_path)
    assert row_id == 1
    assert len(history) == 1
    assert history.loc[0, "risk_band"] == "high"

