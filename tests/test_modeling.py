from __future__ import annotations

import pandas as pd

from cardiosense.modeling import train_and_save
from test_risk import VALID_PAYLOAD


def test_train_and_predict(tmp_path) -> None:
    artifact = train_and_save()
    assert artifact["best_model_name"] in artifact["metrics"]
    assert "confusion_matrix" in artifact
    model = artifact["model"]
    row = pd.DataFrame(
        [[VALID_PAYLOAD[feature] for feature in artifact["feature_names"]]],
        columns=artifact["feature_names"],
    )
    probability = model.predict_proba(row)[0][1]
    assert 0 <= probability <= 1
