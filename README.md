# CardioSense: Heart Disease Risk Prediction

CardioSense is an M.Sc. Data Science Semester IV project implementation for an educational heart disease risk prediction system. It includes a Streamlit web application, local dataset, model training pipeline, SQLite prediction history, tests, and a generated project report.

The application is for academic demonstration only and must not be used as medical advice.

## Project Structure

```text
.
├── app.py
├── data/
│   ├── README.md
│   └── heart_disease.csv
├── scripts/
│   ├── train_model.py
│   └── generate_report.py
├── src/cardiosense/
│   ├── config.py
│   ├── data.py
│   ├── db.py
│   ├── modeling.py
│   ├── risk.py
│   └── visualization.py
├── tests/
└── reports/
```

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Train the Model

```powershell
python scripts\train_model.py
```

Training creates:

- `artifacts/models/cardiosense_model.joblib`
- `artifacts/metrics.json`
- `artifacts/confusion_matrix.csv`

## Run the Web App

```powershell
streamlit run app.py
```

## Host the App

GitHub Pages cannot run this Streamlit/Python app directly. Push the project to GitHub and deploy it through Streamlit Community Cloud using `app.py` as the main file.

See [DEPLOYMENT.md](DEPLOYMENT.md) for the exact steps.

## Admin Dataset Updates

The app includes an Admin page for uploading an updated CSV, appending or replacing rows, and retraining the model.

Default demo credentials:

```text
Username: admin
Password: CardioSense@2026
```

Change these in Streamlit Cloud secrets before using the app publicly.

## Run Tests

```powershell
pytest
```

## Generate Report

```powershell
python scripts\generate_report.py
```

The report generator creates a DOCX and PDF under `reports/`. The default file name uses the placeholder required by the guideline: `PRN-Full Name.pdf`.
