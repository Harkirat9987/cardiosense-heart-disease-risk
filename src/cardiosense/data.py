from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import DATA_PATH, FEATURES, TARGET

REQUIRED_COLUMNS = [*FEATURES, TARGET]


def clean_dataset_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Validate, normalize, and clean a heart disease dataset frame."""
    if "num" in df.columns and TARGET not in df.columns:
        df[TARGET] = (pd.to_numeric(df["num"], errors="coerce") > 0).astype(int)

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")

    df = df[REQUIRED_COLUMNS].replace("?", pd.NA).copy()
    for column in REQUIRED_COLUMNS:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    before_drop = len(df)
    df = df.dropna().copy()
    if df.empty:
        raise ValueError("Dataset has no valid rows after cleaning missing or non-numeric values.")

    df[TARGET] = (df[TARGET] > 0).astype(int)
    if df[TARGET].nunique() < 2:
        raise ValueError("Dataset must include both target classes: 0 and 1.")

    # Keep integer-looking clinical fields clean in the saved CSV.
    integer_columns = [feature for feature in FEATURES if feature != "oldpeak"]
    for column in [*integer_columns, TARGET]:
        df[column] = df[column].astype(int)
    if before_drop != len(df):
        df = df.reset_index(drop=True)
    return df


def load_dataset(path: str | Path = DATA_PATH) -> pd.DataFrame:
    """Load and validate the local heart disease dataset."""
    return clean_dataset_frame(pd.read_csv(path))


def merge_dataset(existing: pd.DataFrame, incoming: pd.DataFrame, mode: str) -> pd.DataFrame:
    """Return the replacement or appended dataset based on the selected admin mode."""
    clean_existing = clean_dataset_frame(existing)
    clean_incoming = clean_dataset_frame(incoming)
    if mode == "replace":
        return clean_incoming
    if mode == "append":
        merged = pd.concat([clean_existing, clean_incoming], ignore_index=True)
        return merged.drop_duplicates().reset_index(drop=True)
    raise ValueError("Update mode must be either 'replace' or 'append'.")


def save_dataset(df: pd.DataFrame, path: str | Path = DATA_PATH) -> None:
    """Save a validated dataset to CSV."""
    clean = clean_dataset_frame(df)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(path, index=False)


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
