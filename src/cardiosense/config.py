from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
DATA_PATH = DATA_DIR / "heart_disease.csv"
ARTIFACTS_DIR = ROOT_DIR / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"
MODEL_PATH = MODELS_DIR / "cardiosense_model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"
CONFUSION_MATRIX_PATH = ARTIFACTS_DIR / "confusion_matrix.csv"
DB_PATH = ARTIFACTS_DIR / "predictions.sqlite3"
REPORTS_DIR = ROOT_DIR / "reports"

FEATURES = [
    "age",
    "sex",
    "cp",
    "trestbps",
    "chol",
    "fbs",
    "restecg",
    "thalach",
    "exang",
    "oldpeak",
    "slope",
    "ca",
    "thal",
]

TARGET = "target"

FEATURE_LABELS = {
    "age": "Age",
    "sex": "Sex",
    "cp": "Chest pain type",
    "trestbps": "Resting blood pressure",
    "chol": "Serum cholesterol",
    "fbs": "Fasting blood sugar",
    "restecg": "Resting ECG",
    "thalach": "Maximum heart rate",
    "exang": "Exercise induced angina",
    "oldpeak": "ST depression",
    "slope": "Slope of peak exercise ST segment",
    "ca": "Major vessels colored",
    "thal": "Thalassemia",
}

