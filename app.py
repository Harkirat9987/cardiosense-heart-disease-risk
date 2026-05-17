from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import pandas as pd
import plotly.express as px
import streamlit as st

from cardiosense.auth import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME, verify_admin_login
from cardiosense.config import ARTIFACTS_DIR, DATA_PATH, DB_PATH, MODEL_PATH
from cardiosense.data import (
    clean_dataset_frame,
    feature_options,
    load_dataset,
    merge_dataset,
    save_dataset,
    summarize_dataset,
)
from cardiosense.db import init_db, load_prediction_history, save_prediction
from cardiosense.modeling import load_artifact, predict_patient, train_and_save
from cardiosense.risk import risk_band, validate_patient_input
from cardiosense.visualization import confusion_matrix_figure, metric_cards


st.set_page_config(
    page_title="CardioSense",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def cached_dataset() -> pd.DataFrame:
    return load_dataset()


@st.cache_resource(show_spinner=False)
def cached_artifact():
    if not MODEL_PATH.exists():
        train_and_save()
    return load_artifact()


def render_header() -> None:
    st.title("CardioSense")
    st.caption(
        "Educational heart disease risk prediction system for M.Sc. Data Science project work."
    )
    st.warning(
        "Academic demonstration only. This application does not provide medical diagnosis or treatment advice."
    )


def dashboard_page(df: pd.DataFrame) -> None:
    st.header("Dataset Dashboard")
    summary = summarize_dataset(df)
    cols = st.columns(4)
    cols[0].metric("Records", f"{summary['records']}")
    cols[1].metric("Features", f"{summary['features']}")
    cols[2].metric("Positive cases", f"{summary['positive_cases']}")
    cols[3].metric("Positive rate", f"{summary['positive_rate']:.1%}")

    chart_cols = st.columns(2)
    with chart_cols[0]:
        counts = (
            df.assign(result=df["target"].map({0: "No disease", 1: "Disease"}))
            .groupby("result", as_index=False)
            .size()
        )
        st.plotly_chart(
            px.bar(counts, x="result", y="size", color="result", title="Target Class Distribution"),
            use_container_width=True,
        )
    with chart_cols[1]:
        st.plotly_chart(
            px.histogram(
                df,
                x="age",
                color=df["target"].map({0: "No disease", 1: "Disease"}),
                nbins=16,
                title="Age Distribution by Class",
                labels={"color": "Class"},
            ),
            use_container_width=True,
        )

    st.subheader("Sample Records")
    st.dataframe(df.head(20), use_container_width=True, hide_index=True)


def model_page() -> None:
    st.header("Model Performance")
    artifact = cached_artifact()
    metrics = artifact["metrics"]
    best_name = artifact["best_model_name"]

    st.success(f"Selected model: {best_name}")
    metric_cards(metrics[best_name])

    st.subheader("Model Comparison")
    comparison = pd.DataFrame(metrics).T.reset_index(names="model")
    st.dataframe(comparison, use_container_width=True, hide_index=True)

    st.subheader("Confusion Matrix")
    st.plotly_chart(confusion_matrix_figure(artifact["confusion_matrix"]), use_container_width=True)

    st.subheader("Top Model Factors")
    importance = pd.DataFrame(
        artifact["feature_importance"].items(), columns=["feature", "importance"]
    ).sort_values("importance", ascending=False)
    st.plotly_chart(
        px.bar(importance.head(10), x="importance", y="feature", orientation="h"),
        use_container_width=True,
    )


def prediction_page() -> None:
    st.header("Patient Risk Prediction")
    artifact = cached_artifact()
    options = feature_options()

    with st.form("prediction_form"):
        c1, c2, c3 = st.columns(3)
        payload = {
            "age": c1.number_input("Age", min_value=18, max_value=100, value=52),
            "sex": c2.selectbox("Sex", options=list(options["sex"].keys()), format_func=options["sex"].get),
            "cp": c3.selectbox(
                "Chest pain type", options=list(options["cp"].keys()), format_func=options["cp"].get
            ),
            "trestbps": c1.number_input(
                "Resting blood pressure", min_value=80, max_value=220, value=130
            ),
            "chol": c2.number_input("Serum cholesterol", min_value=100, max_value=600, value=245),
            "fbs": c3.selectbox(
                "Fasting blood sugar > 120 mg/dl",
                options=list(options["fbs"].keys()),
                format_func=options["fbs"].get,
            ),
            "restecg": c1.selectbox(
                "Resting ECG", options=list(options["restecg"].keys()), format_func=options["restecg"].get
            ),
            "thalach": c2.number_input("Maximum heart rate", min_value=60, max_value=230, value=150),
            "exang": c3.selectbox(
                "Exercise induced angina",
                options=list(options["exang"].keys()),
                format_func=options["exang"].get,
            ),
            "oldpeak": c1.number_input("ST depression", min_value=0.0, max_value=7.0, value=1.0, step=0.1),
            "slope": c2.selectbox(
                "Slope of peak exercise ST segment",
                options=list(options["slope"].keys()),
                format_func=options["slope"].get,
            ),
            "ca": c3.selectbox(
                "Major vessels colored", options=list(options["ca"].keys()), format_func=options["ca"].get
            ),
            "thal": c1.selectbox("Thalassemia", options=list(options["thal"].keys()), format_func=options["thal"].get),
        }
        submitted = st.form_submit_button("Predict Risk")

    if submitted:
        try:
            values = validate_patient_input(payload)
            result = predict_patient(values, artifact)
            band = risk_band(result["probability"])
            save_prediction(DB_PATH, values, result["probability"], result["prediction"], band)

            st.subheader("Prediction Result")
            c1, c2, c3 = st.columns(3)
            c1.metric("Predicted class", "Disease risk" if result["prediction"] else "No disease risk")
            c2.metric("Probability", f"{result['probability']:.1%}")
            c3.metric("Risk band", band.title())

            factors = pd.DataFrame(result["top_factors"])
            st.write("Top contributing factors for this prediction:")
            st.dataframe(factors, use_container_width=True, hide_index=True)
        except ValueError as exc:
            st.error(str(exc))


def history_page() -> None:
    st.header("Prediction History")
    init_db(DB_PATH)
    history = load_prediction_history(DB_PATH, limit=100)
    if history.empty:
        st.info("No predictions have been saved yet.")
        return
    st.dataframe(history, use_container_width=True, hide_index=True)


def safe_streamlit_secrets() -> dict[str, str]:
    try:
        return {
            "ADMIN_USERNAME": st.secrets.get("ADMIN_USERNAME", DEFAULT_ADMIN_USERNAME),
            "ADMIN_PASSWORD": st.secrets.get("ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD),
        }
    except Exception:
        return {}


def admin_page(df: pd.DataFrame) -> None:
    st.header("Admin: Dataset Update")
    st.info(
        "Upload a CSV with the required heart disease columns. The app validates the file, updates the local "
        "dataset, and retrains the model immediately."
    )
    st.caption(
        "On Streamlit Cloud, uploaded data is stored in the app runtime and may reset after redeployment or restart. "
        "For a permanent update, commit the updated CSV to GitHub."
    )

    if not st.session_state.get("admin_authenticated", False):
        with st.form("admin_login"):
            username = st.text_input("Admin username")
            password = st.text_input("Admin password", type="password")
            submitted = st.form_submit_button("Login")
        if submitted:
            if verify_admin_login(username, password, safe_streamlit_secrets()):
                st.session_state["admin_authenticated"] = True
                st.success("Admin login successful.")
                st.rerun()
            else:
                st.error("Invalid admin credentials.")
        return

    cols = st.columns(3)
    summary = summarize_dataset(df)
    cols[0].metric("Current records", summary["records"])
    cols[1].metric("Positive cases", summary["positive_cases"])
    cols[2].metric("Positive rate", f"{summary['positive_rate']:.1%}")

    if st.button("Logout"):
        st.session_state["admin_authenticated"] = False
        st.rerun()

    mode_label = st.radio(
        "Update mode",
        ["Append uploaded rows", "Replace entire dataset"],
        horizontal=True,
    )
    mode = "append" if mode_label.startswith("Append") else "replace"
    uploaded_file = st.file_uploader("Upload updated CSV", type=["csv"])

    if uploaded_file is None:
        st.write("Required columns:")
        st.code(",".join([*df.columns]), language="text")
        return

    try:
        uploaded_df = pd.read_csv(uploaded_file)
        cleaned_upload = clean_dataset_frame(uploaded_df)
    except ValueError as exc:
        st.error(str(exc))
        return
    except Exception as exc:
        st.error(f"Could not read CSV: {exc}")
        return

    merged = merge_dataset(df, cleaned_upload, mode)
    st.success(f"Upload validated: {len(cleaned_upload)} usable rows.")
    st.dataframe(cleaned_upload.head(20), use_container_width=True, hide_index=True)

    new_summary = summarize_dataset(merged)
    st.write(
        f"After this update the dataset will contain {new_summary['records']} rows "
        f"with {new_summary['positive_cases']} positive cases."
    )

    confirm = st.checkbox("I confirm this dataset is labelled and ready for training.")
    if st.button("Update dataset and retrain model", type="primary", disabled=not confirm):
        save_dataset(merged, DATA_PATH)
        with st.spinner("Retraining model with updated dataset..."):
            train_and_save(DATA_PATH)
        cached_dataset.clear()
        cached_artifact.clear()
        st.success("Dataset updated and model retrained successfully.")
        st.rerun()


def about_page() -> None:
    st.header("About and Limitations")
    st.write(
        "CardioSense demonstrates a complete data science workflow: data loading, preprocessing, "
        "model comparison, prediction, storage, testing, and project reporting."
    )
    st.write(
        "The model is trained on a heart disease dataset using clinical indicators such as age, "
        "chest pain type, cholesterol, ECG results, and exercise-related measurements."
    )
    st.write(
        "Limitations include dataset size, historical collection context, lack of real-time medical "
        "records, and the need for clinical validation before any practical use."
    )


def main() -> None:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    init_db(DB_PATH)
    render_header()
    df = cached_dataset()

    page = st.sidebar.radio(
        "Navigation",
        [
            "Dashboard",
            "Model Performance",
            "Predict Risk",
            "Prediction History",
            "Admin",
            "About",
        ],
    )
    if page == "Dashboard":
        dashboard_page(df)
    elif page == "Model Performance":
        model_page()
    elif page == "Predict Risk":
        prediction_page()
    elif page == "Prediction History":
        history_page()
    elif page == "Admin":
        admin_page(df)
    else:
        about_page()


if __name__ == "__main__":
    main()
