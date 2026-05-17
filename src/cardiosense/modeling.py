from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .config import (
    CONFUSION_MATRIX_PATH,
    FEATURES,
    METRICS_PATH,
    MODEL_PATH,
    MODELS_DIR,
    TARGET,
)
from .data import load_dataset
from .risk import top_contributing_factors


def build_models() -> dict[str, Pipeline | RandomForestClassifier]:
    return {
        "Logistic Regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=250,
            max_depth=6,
            min_samples_leaf=3,
            random_state=42,
            class_weight="balanced",
        ),
    }


def evaluate_model(model, x_test: pd.DataFrame, y_test: pd.Series) -> dict[str, float]:
    predictions = model.predict(x_test)
    return {
        "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
        "precision": round(float(precision_score(y_test, predictions, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, predictions, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, predictions, zero_division=0)), 4),
    }


def feature_importance(model) -> dict[str, float]:
    estimator = model
    if isinstance(model, Pipeline):
        estimator = model.named_steps["classifier"]
    if hasattr(estimator, "feature_importances_"):
        values = estimator.feature_importances_
    elif hasattr(estimator, "coef_"):
        values = np.abs(estimator.coef_[0])
    else:
        values = np.ones(len(FEATURES))
    total = float(np.sum(values)) or 1.0
    return {feature: round(float(value) / total, 6) for feature, value in zip(FEATURES, values)}


def train_and_save(data_path: str | Path | None = None) -> dict[str, object]:
    df = load_dataset(data_path) if data_path else load_dataset()
    x = df[FEATURES]
    y = df[TARGET]

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y,
    )

    metrics: dict[str, dict[str, float]] = {}
    trained_models = {}
    for name, model in build_models().items():
        model.fit(x_train, y_train)
        trained_models[name] = model
        metrics[name] = evaluate_model(model, x_test, y_test)

    best_model_name = max(metrics, key=lambda name: metrics[name]["f1"])
    best_model = trained_models[best_model_name]
    predictions = best_model.predict(x_test)
    cm = confusion_matrix(y_test, predictions).tolist()
    importance = feature_importance(best_model)

    artifact = {
        "best_model_name": best_model_name,
        "model": best_model,
        "feature_names": FEATURES,
        "metrics": metrics,
        "confusion_matrix": cm,
        "feature_importance": importance,
    }

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, MODEL_PATH)
    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    pd.DataFrame(cm, index=["actual_0", "actual_1"], columns=["pred_0", "pred_1"]).to_csv(
        CONFUSION_MATRIX_PATH
    )
    return artifact


def load_artifact(model_path: str | Path = MODEL_PATH) -> dict[str, object]:
    return joblib.load(model_path)


def predict_patient(values: dict[str, float], artifact: dict[str, object]) -> dict[str, object]:
    model = artifact["model"]
    row = pd.DataFrame([[values[feature] for feature in FEATURES]], columns=FEATURES)
    probability = float(model.predict_proba(row)[0][1])
    prediction = int(probability >= 0.5)
    return {
        "prediction": prediction,
        "probability": probability,
        "top_factors": top_contributing_factors(values, artifact["feature_importance"]),
    }

