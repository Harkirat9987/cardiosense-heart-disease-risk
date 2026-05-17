from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import DATA_PATH, FEATURES, TARGET


def load_dataset(path: str | Path = DATA_PATH) -> pd.DataFrame:
    """Load and validate the local heart disease dataset."""
    df = pd.read_csv(path)
    if "num" in df.columns and TARGET not in df.columns:
        df[TARGET] = (pd.to_numeric(df["num"], errors="coerce") > 0).astype(int)

    missing = [column for column in [*FEATURES, TARGET] if column not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")

    df = df[[*FEATURES, TARGET]].replace("?", pd.NA)
    for column in [*FEATURES, TARGET]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df = df.dropna().copy()
    df[TARGET] = (df[TARGET] > 0).astype(int)
    return df


def summarize_dataset(df: pd.DataFrame) -> dict[str, int | float]:
    positive = int(df[TARGET].sum())
    records = int(len(df))
    return {
        "records": records,
        "features": len(FEATURES),
        "positive_cases": positive,
        "negative_cases": records - positive,
        "positive_rate": positive / records if records else 0.0,
    }


def feature_options() -> dict[str, dict[int, str]]:
    return {
        "sex": {0: "Female", 1: "Male"},
        "cp": {
            1: "Typical angina",
            2: "Atypical angina",
            3: "Non-anginal pain",
            4: "Asymptomatic",
        },
        "fbs": {0: "No", 1: "Yes"},
        "restecg": {
            0: "Normal",
            1: "ST-T abnormality",
            2: "Left ventricular hypertrophy",
        },
        "exang": {0: "No", 1: "Yes"},
        "slope": {1: "Upsloping", 2: "Flat", 3: "Downsloping"},
        "ca": {0: "0", 1: "1", 2: "2", 3: "3", 4: "4"},
        "thal": {3: "Normal", 6: "Fixed defect", 7: "Reversible defect"},
    }

