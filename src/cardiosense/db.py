from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd


def init_db(path: str | Path) -> None:
    db_path = Path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                input_json TEXT NOT NULL,
                probability REAL NOT NULL,
                predicted_class INTEGER NOT NULL,
                risk_band TEXT NOT NULL
            )
            """
        )


def save_prediction(
    path: str | Path,
    values: dict[str, float],
    probability: float,
    predicted_class: int,
    band: str,
) -> int:
    init_db(path)
    with sqlite3.connect(path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO predictions (input_json, probability, predicted_class, risk_band)
            VALUES (?, ?, ?, ?)
            """,
            (json.dumps(values, sort_keys=True), probability, predicted_class, band),
        )
        return int(cursor.lastrowid)


def load_prediction_history(path: str | Path, limit: int = 100) -> pd.DataFrame:
    init_db(path)
    with sqlite3.connect(path) as conn:
        rows = pd.read_sql_query(
            """
            SELECT id, created_at, probability, predicted_class, risk_band, input_json
            FROM predictions
            ORDER BY id DESC
            LIMIT ?
            """,
            conn,
            params=(limit,),
        )
    if rows.empty:
        return rows
    inputs = rows["input_json"].apply(json.loads).apply(pd.Series)
    return pd.concat([rows.drop(columns=["input_json"]), inputs], axis=1)

