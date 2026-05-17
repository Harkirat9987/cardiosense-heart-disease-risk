from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


def metric_cards(metrics: dict[str, float]) -> None:
    columns = st.columns(4)
    for column, key in zip(columns, ["accuracy", "precision", "recall", "f1"]):
        column.metric(key.title(), f"{metrics[key]:.1%}")


def confusion_matrix_figure(matrix: list[list[int]]) -> go.Figure:
    df = pd.DataFrame(matrix, index=["Actual: No disease", "Actual: Disease"], columns=["Pred: No disease", "Pred: Disease"])
    return px.imshow(
        df,
        text_auto=True,
        color_continuous_scale="Blues",
        aspect="auto",
        title="Confusion Matrix",
    )

