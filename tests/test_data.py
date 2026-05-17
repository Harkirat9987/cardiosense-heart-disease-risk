from __future__ import annotations

import pandas as pd

from cardiosense.config import FEATURES
from cardiosense.data import clean_dataset_frame, load_dataset, merge_dataset, save_dataset, summarize_dataset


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


def test_clean_dataset_frame_requires_target_classes() -> None:
    df = load_dataset().head(4).copy()
    df["target"] = 1
    try:
        clean_dataset_frame(df)
    except ValueError as exc:
        assert "both target classes" in str(exc)
    else:
        raise AssertionError("Expected a ValueError for a one-class dataset.")


def test_merge_dataset_append_drops_duplicate_rows() -> None:
    df = load_dataset().head(10).copy()
    merged = merge_dataset(df, df.head(2), "append")
    assert len(merged) == 10


def test_save_dataset_writes_clean_csv(tmp_path) -> None:
    df = load_dataset().head(12).copy()
    extra = df.copy()
    extra["target"] = [0, 1] * 6
    output = tmp_path / "heart_disease.csv"
    save_dataset(extra, output)
    saved = pd.read_csv(output)
    assert set(FEATURES).issubset(saved.columns)
    assert "target" in saved.columns
