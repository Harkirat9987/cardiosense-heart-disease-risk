from __future__ import annotations

from cardiosense.config import FEATURES
from cardiosense.data import load_dataset, summarize_dataset


def test_load_dataset_has_required_features() -> None:
    df = load_dataset()
    assert set(FEATURES).issubset(df.columns)
    assert "target" in df.columns
    assert not df.empty


def test_summarize_dataset_counts_records() -> None:
    df = load_dataset()
    summary = summarize_dataset(df)
    assert summary["records"] == len(df)
    assert summary["positive_cases"] + summary["negative_cases"] == len(df)

