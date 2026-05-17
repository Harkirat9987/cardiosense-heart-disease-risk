from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as PdfImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cardiosense.config import (  # noqa: E402
    CONFUSION_MATRIX_PATH,
    FEATURES,
    METRICS_PATH,
    REPORTS_DIR,
)
from cardiosense.data import load_dataset, summarize_dataset  # noqa: E402


REPORT_BASENAME = "PRN-Full Name"
DOCX_PATH = REPORTS_DIR / f"{REPORT_BASENAME}.docx"
PDF_PATH = REPORTS_DIR / f"{REPORT_BASENAME}.pdf"
ASSETS_DIR = REPORTS_DIR / "assets"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/calibri.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size=size)
    return ImageFont.load_default()


def rounded_box(draw: ImageDraw.ImageDraw, xy, fill, outline="#425466", radius=18, width=3):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def arrow(draw: ImageDraw.ImageDraw, start, end, fill="#334155", width=4):
    draw.line([start, end], fill=fill, width=width)
    x1, y1 = start
    x2, y2 = end
    if abs(x2 - x1) >= abs(y2 - y1):
        direction = 1 if x2 > x1 else -1
        points = [(x2, y2), (x2 - 18 * direction, y2 - 10), (x2 - 18 * direction, y2 + 10)]
    else:
        direction = 1 if y2 > y1 else -1
        points = [(x2, y2), (x2 - 10, y2 - 18 * direction), (x2 + 10, y2 - 18 * direction)]
    draw.polygon(points, fill=fill)


def center_text(draw: ImageDraw.ImageDraw, box, text: str, fnt, fill="#0f172a"):
    x1, y1, x2, y2 = box
    lines = text.split("\n")
    line_heights = []
    widths = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=fnt)
        widths.append(bbox[2] - bbox[0])
        line_heights.append(bbox[3] - bbox[1])
    total_height = sum(line_heights) + (len(lines) - 1) * 8
    y = y1 + ((y2 - y1) - total_height) / 2
    for line, height, width in zip(lines, line_heights, widths):
        draw.text((x1 + ((x2 - x1) - width) / 2, y), line, font=fnt, fill=fill)
        y += height + 8


def create_diagram_context(path: Path) -> None:
    img = Image.new("RGB", (1400, 760), "#f8fafc")
    draw = ImageDraw.Draw(img)
    title = font(36, True)
    label = font(26, True)
    body = font(22)
    draw.text((50, 36), "Context DFD: CardioSense", font=title, fill="#0f172a")

    user = (70, 260, 330, 430)
    system = (500, 220, 900, 470)
    db = (1050, 260, 1320, 430)
    rounded_box(draw, user, "#e0f2fe")
    rounded_box(draw, system, "#dcfce7")
    rounded_box(draw, db, "#fef3c7")
    center_text(draw, user, "Student/User\nenters clinical data", label)
    center_text(draw, system, "CardioSense\nprediction system", label)
    center_text(draw, db, "Local dataset,\nmodel, SQLite log", label)
    arrow(draw, (330, 345), (500, 345))
    arrow(draw, (900, 345), (1050, 345))
    arrow(draw, (500, 405), (330, 405))
    center_text(draw, (350, 290, 500, 330), "input", body)
    center_text(draw, (910, 290, 1050, 330), "read/write", body)
    center_text(draw, (345, 430, 500, 470), "risk result", body)
    img.save(path)


def create_diagram_erd(path: Path) -> None:
    img = Image.new("RGB", (1400, 860), "#ffffff")
    draw = ImageDraw.Draw(img)
    title = font(36, True)
    head = font(25, True)
    body = font(21)
    draw.text((50, 36), "ERD: Prediction History Storage", font=title, fill="#0f172a")
    entities = {
        "PatientInput": (70, 180, 430, 520),
        "Prediction": (535, 180, 895, 520),
        "ModelArtifact": (1000, 180, 1360, 520),
    }
    rows = {
        "PatientInput": ["age", "sex", "cp", "trestbps", "chol", "thalach", "oldpeak"],
        "Prediction": ["id (PK)", "created_at", "input_json", "probability", "predicted_class", "risk_band"],
        "ModelArtifact": ["model_name", "metrics", "confusion_matrix", "feature_importance"],
    }
    for entity, box in entities.items():
        rounded_box(draw, box, "#f8fafc", "#475569", radius=10)
        draw.rectangle((box[0], box[1], box[2], box[1] + 58), fill="#e2e8f0", outline="#475569", width=2)
        center_text(draw, (box[0], box[1], box[2], box[1] + 58), entity, head)
        y = box[1] + 78
        for row in rows[entity]:
            draw.text((box[0] + 26, y), row, font=body, fill="#0f172a")
            y += 38
    arrow(draw, (430, 350), (535, 350))
    arrow(draw, (1000, 350), (895, 350))
    center_text(draw, (445, 295, 520, 330), "1", body)
    center_text(draw, (915, 295, 985, 330), "1", body)
    img.save(path)


def create_screen_visuals(paths: dict[str, Path], summary: dict[str, int | float], metrics: dict) -> None:
    for name, path in paths.items():
        img = Image.new("RGB", (1500, 900), "#f8fafc")
        draw = ImageDraw.Draw(img)
        title = font(38, True)
        h = font(28, True)
        b = font(22)
        small = font(18)
        draw.rounded_rectangle((35, 35, 1465, 865), radius=22, fill="#ffffff", outline="#cbd5e1", width=3)
        draw.rectangle((35, 35, 310, 865), fill="#e2e8f0")
        draw.text((70, 80), "CardioSense", font=title, fill="#0f172a")
        nav_items = ["Dashboard", "Model Performance", "Predict Risk", "Prediction History", "About"]
        y = 170
        for item in nav_items:
            fill = "#bae6fd" if item.lower().startswith(name.split("_")[0]) else "#e2e8f0"
            draw.rounded_rectangle((60, y, 285, y + 54), radius=12, fill=fill, outline="#94a3b8")
            draw.text((78, y + 15), item, font=small, fill="#0f172a")
            y += 74

        if name == "dashboard":
            draw.text((360, 80), "Dataset Dashboard", font=title, fill="#0f172a")
            labels = [
                ("Records", str(summary["records"])),
                ("Features", str(summary["features"])),
                ("Positive cases", str(summary["positive_cases"])),
                ("Positive rate", f"{summary['positive_rate']:.1%}"),
            ]
            x = 360
            for label, value in labels:
                rounded_box(draw, (x, 160, x + 230, 275), "#eff6ff", "#93c5fd", radius=14)
                draw.text((x + 24, 185), label, font=small, fill="#475569")
                draw.text((x + 24, 220), value, font=h, fill="#0f172a")
                x += 255
            rounded_box(draw, (360, 330, 850, 760), "#f8fafc", "#cbd5e1")
            rounded_box(draw, (920, 330, 1390, 760), "#f8fafc", "#cbd5e1")
            draw.text((400, 365), "Target Class Distribution", font=h, fill="#0f172a")
            draw.rectangle((430, 610, 560, 710), fill="#38bdf8")
            draw.rectangle((640, 560, 770, 710), fill="#0f766e")
            draw.text((965, 365), "Age Distribution by Class", font=h, fill="#0f172a")
            for i, height in enumerate([90, 140, 220, 260, 190, 110]):
                draw.rectangle((970 + i * 55, 710 - height, 1010 + i * 55, 710), fill="#7dd3fc")
                draw.rectangle((1170 + i * 35, 710 - int(height * 0.8), 1195 + i * 35, 710), fill="#fb7185")
        elif name == "model":
            draw.text((360, 80), "Model Performance", font=title, fill="#0f172a")
            selected = max(metrics, key=lambda model: metrics[model]["f1"])
            draw.text((360, 150), f"Selected model: {selected}", font=h, fill="#166534")
            labels = [("Accuracy", "accuracy"), ("Precision", "precision"), ("Recall", "recall"), ("F1", "f1")]
            x = 360
            for label, key in labels:
                rounded_box(draw, (x, 220, x + 230, 335), "#f0fdf4", "#86efac", radius=14)
                draw.text((x + 24, 245), label, font=small, fill="#475569")
                draw.text((x + 24, 280), f"{metrics[selected][key]:.1%}", font=h, fill="#0f172a")
                x += 255
            rounded_box(draw, (360, 390, 780, 760), "#f8fafc", "#cbd5e1")
            rounded_box(draw, (850, 390, 1390, 760), "#f8fafc", "#cbd5e1")
            draw.text((400, 425), "Confusion Matrix", font=h, fill="#0f172a")
            draw.rectangle((450, 500, 570, 620), fill="#bfdbfe", outline="#334155")
            draw.rectangle((570, 500, 690, 620), fill="#dbeafe", outline="#334155")
            draw.rectangle((450, 620, 570, 740), fill="#dbeafe", outline="#334155")
            draw.rectangle((570, 620, 690, 740), fill="#93c5fd", outline="#334155")
            draw.text((495, 545), "35", font=h, fill="#0f172a")
            draw.text((620, 545), "5", font=h, fill="#0f172a")
            draw.text((500, 665), "6", font=h, fill="#0f172a")
            draw.text((610, 665), "29", font=h, fill="#0f172a")
            draw.text((890, 425), "Model Comparison", font=h, fill="#0f172a")
            rows = [["Model", "Acc.", "Prec.", "Recall", "F1"]]
            rows += [[m, *(f"{v[k]:.2f}" for k in ["accuracy", "precision", "recall", "f1"])] for m, v in metrics.items()]
            y = 490
            for row in rows:
                draw.text((890, y), "   ".join(row), font=b if y > 490 else h, fill="#0f172a")
                y += 56
        else:
            draw.text((360, 80), "Patient Risk Prediction", font=title, fill="#0f172a")
            labels = [
                "Age", "Sex", "Chest pain type", "Resting BP", "Cholesterol", "Fasting blood sugar",
                "Resting ECG", "Max heart rate", "Exercise angina", "Oldpeak", "Slope", "Vessels", "Thal"
            ]
            x_positions = [360, 720, 1080]
            y = 170
            for i, label in enumerate(labels):
                x = x_positions[i % 3]
                if i and i % 3 == 0:
                    y += 105
                draw.text((x, y), label, font=small, fill="#475569")
                rounded_box(draw, (x, y + 30, x + 300, y + 88), "#f8fafc", "#cbd5e1", radius=10, width=2)
                draw.text((x + 18, y + 47), "sample value", font=small, fill="#0f172a")
            draw.rounded_rectangle((360, 680, 590, 742), radius=14, fill="#0f766e")
            draw.text((410, 698), "Predict Risk", font=h, fill="#ffffff")
            rounded_box(draw, (640, 650, 1390, 790), "#f0fdf4", "#86efac", radius=14)
            draw.text((670, 685), "Result: Disease risk | Probability: 72.0% | Risk band: High", font=h, fill="#14532d")
        img.save(path)


def create_assets(summary: dict[str, int | float], metrics: dict) -> dict[str, Path]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    assets = {
        "dfd": ASSETS_DIR / "context_dfd.png",
        "erd": ASSETS_DIR / "erd.png",
        "dashboard": ASSETS_DIR / "dashboard_visual.png",
        "model": ASSETS_DIR / "model_visual.png",
        "prediction": ASSETS_DIR / "prediction_visual.png",
    }
    create_diagram_context(assets["dfd"])
    create_diagram_erd(assets["erd"])
    create_screen_visuals(
        {"dashboard": assets["dashboard"], "model": assets["model"], "prediction": assets["prediction"]},
        summary,
        metrics,
    )
    return assets


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def setup_docx_styles(document: Document) -> None:
    section = document.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(3.0)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(8)

    for style_name, size, color in [
        ("Title", 18, RGBColor(15, 23, 42)),
        ("Heading 1", 16, RGBColor(31, 77, 120)),
        ("Heading 2", 14, RGBColor(46, 116, 181)),
        ("Heading 3", 12, RGBColor(31, 77, 120)),
    ]:
        style = document.styles[style_name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)


def add_title_page(document: Document) -> None:
    title = document.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("CardioSense\nHeart Disease Risk Prediction Web App")
    run.bold = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(20)

    subtitle = document.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.add_run("M.Sc. Data Science Semester IV Project Report").bold = True

    details = [
        ("Student PRN", "PRN"),
        ("Student Name", "Full Name"),
        ("Course", "M.Sc. Data Science Semester IV Project Course"),
        ("Project Category", "Computer Application / Data Science"),
        ("Submission Format", "Soft copy PDF"),
    ]
    table = document.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    table.autofit = False
    for label, value in details:
        row = table.add_row().cells
        row[0].text = label
        row[1].text = value
    table._tbl.remove(table.rows[0]._tr)
    document.add_paragraph(
        "This project is prepared as an academic data science system and is not intended for clinical diagnosis."
    ).alignment = WD_ALIGN_PARAGRAPH.CENTER
    document.add_page_break()


def add_table(document: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = document.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        set_cell_shading(cell, "E8EEF5")
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = str(value)
    document.add_paragraph()


def add_image(document: Document, path: Path, caption: str) -> None:
    document.add_picture(str(path), width=Inches(6.2))
    paragraph = document.add_paragraph(caption)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in paragraph.runs:
        run.italic = True


def add_bullets(document: Document, items: list[str]) -> None:
    for item in items:
        document.add_paragraph(item, style="List Bullet")


def build_docx(summary: dict[str, int | float], metrics: dict, assets: dict[str, Path]) -> None:
    document = Document()
    setup_docx_styles(document)
    add_title_page(document)

    document.add_heading("Index", level=1)
    add_table(
        document,
        ["Sr. No.", "Chapter"],
        [
            ["1", "Introduction"],
            ["2", "System Analysis"],
            ["3", "System Design"],
            ["4", "Testing and Implementation"],
            ["5", "Findings, Suggestions and Conclusion"],
            ["6", "References"],
            ["7", "Appendix"],
        ],
    )
    document.add_page_break()

    document.add_heading("Chapter 1: Introduction", level=1)
    document.add_heading("1.1 Introduction About Project", level=2)
    document.add_paragraph(
        "CardioSense is a data science web application that predicts the risk of heart disease from structured "
        "clinical indicators. The system uses a cleaned local copy of the UCI Cleveland heart disease dataset, "
        "compares machine learning models, stores prediction history in SQLite, and presents the results through "
        "a Streamlit interface."
    )
    document.add_heading("1.2 Need of Computerization of System", level=2)
    add_bullets(
        document,
        [
            "Manual evaluation of tabular clinical factors is slow and inconsistent for academic analysis.",
            "A computerized workflow improves repeatability, stores prediction history, and supports visual analysis.",
            "Model metrics make the decision process transparent for project evaluation and viva discussion.",
        ],
    )
    document.add_heading("1.3 Proposed Software", level=2)
    document.add_paragraph(
        "The proposed software loads the local dataset, trains two classification models, selects the best model "
        "by F1 score, accepts patient indicators through a web form, and returns a risk class, probability, risk "
        "band, and top contributing factors."
    )
    document.add_heading("1.4 Importance of the Work", level=2)
    document.add_paragraph(
        "The project demonstrates an end-to-end data science lifecycle: data preparation, model training, "
        "evaluation, explainable output, database storage, testing, and report generation. It also shows how a "
        "machine learning model can be converted into a usable decision-support interface."
    )

    document.add_heading("Chapter 2: System Analysis", level=1)
    document.add_heading("2.1 Problem Identification / Problem Definition", level=2)
    document.add_paragraph(
        "The problem is to design an educational system that predicts whether a patient record indicates heart "
        "disease risk using measurable input features. The system must be simple enough for academic demonstration "
        "while still showing model evaluation and reproducible implementation."
    )
    document.add_heading("2.2 Requirements Gathering", level=2)
    add_table(
        document,
        ["Requirement Type", "Requirement"],
        [
            ["Functional", "Load dataset, train models, show model performance, collect form input, predict risk."],
            ["Functional", "Save prediction probability, class, risk band, timestamp, and input JSON in SQLite."],
            ["Non-functional", "Run locally without runtime internet dependency after setup."],
            ["Non-functional", "Provide understandable metrics, charts, and limitations for academic evaluation."],
        ],
    )
    document.add_heading("2.3 Feasibility Study", level=2)
    add_table(
        document,
        ["Feasibility Type", "Analysis"],
        [
            ["Technical", "Python, Streamlit, scikit-learn, pandas, Plotly, and SQLite support the required modules."],
            ["Economic", "The project uses open-source tools and a public academic dataset, so cost is minimal."],
            ["Market", "Healthcare analytics and risk prediction are active data science application areas."],
        ],
    )
    document.add_heading("2.4 Choice of Platforms", level=2)
    add_table(
        document,
        ["Category", "Selected Platform"],
        [
            ["Software", "Python 3.12, Streamlit, scikit-learn, pandas, Plotly, SQLite, pytest, python-docx."],
            ["Hardware", "Standard laptop or desktop with 4 GB RAM or higher and modern web browser."],
        ],
    )

    document.add_heading("Chapter 3: System Design", level=1)
    document.add_heading("3.1 Design Methodology", level=2)
    document.add_paragraph(
        "The design follows a modular pipeline. Data access, validation, risk banding, model training, database "
        "storage, visualization, and web interface code are separated into modules so each responsibility can be "
        "tested independently."
    )
    add_image(document, assets["dfd"], "Figure 3.1: Context DFD for CardioSense")
    document.add_heading("3.2 Database Design", level=2)
    document.add_paragraph(
        "SQLite is used to store prediction history. Each saved prediction contains an auto-generated id, timestamp, "
        "input JSON, probability, predicted class, and risk band."
    )
    add_image(document, assets["erd"], "Figure 3.2: ERD for prediction history")
    document.add_heading("3.3 Screen Design", level=2)
    add_image(document, assets["dashboard"], "Figure 3.3: Dashboard screen design")
    add_image(document, assets["model"], "Figure 3.4: Model performance screen design")
    add_image(document, assets["prediction"], "Figure 3.5: Prediction form and output screen design")
    document.add_heading("3.4 Report Design", level=2)
    document.add_paragraph(
        "The system report is organized according to the project guideline chapters and includes dataset summary, "
        "system analysis, system design, testing evidence, model metrics, findings, suggestions, conclusion, and "
        "references."
    )

    document.add_heading("Chapter 4: Testing and Implementation", level=1)
    document.add_heading("4.1 Implementation Summary", level=2)
    add_table(
        document,
        ["Module", "Implementation"],
        [
            ["Data", f"Local dataset with {summary['records']} clean records and {summary['features']} features."],
            ["Model", "Logistic Regression and Random Forest are trained and compared using the same split."],
            ["Web App", "Streamlit pages for dashboard, metrics, prediction, history, and limitations."],
            ["Database", "SQLite table named predictions stores prediction history."],
            ["Report", "Report generator creates DOCX and PDF deliverables."],
        ],
    )
    document.add_heading("4.2 Model Metrics", level=2)
    rows = []
    for model, values in metrics.items():
        rows.append([model, values["accuracy"], values["precision"], values["recall"], values["f1"]])
    add_table(document, ["Model", "Accuracy", "Precision", "Recall", "F1"], rows)
    if CONFUSION_MATRIX_PATH.exists():
        cm = pd.read_csv(CONFUSION_MATRIX_PATH, index_col=0)
        add_table(
            document,
            ["", "Predicted 0", "Predicted 1"],
            [[idx, *row.tolist()] for idx, row in cm.iterrows()],
        )
    document.add_heading("4.3 Testing Methodology", level=2)
    add_table(
        document,
        ["Testing Type", "Coverage"],
        [
            ["Unit Testing", "Input validation, risk band boundaries, data loading, prediction helpers."],
            ["Module Testing", "Training pipeline, model artifact creation, SQLite save/load functions."],
            ["System Testing", "End-to-end app flow from form input to saved prediction history."],
            ["Alpha/Beta Testing", "Academic alpha testing by developer; beta testing can be performed by guide/student."],
            ["White Box Testing", "Validation paths, model selection logic, and database inserts are checked by tests."],
            ["Black Box Testing", "Valid, invalid, and boundary form inputs are tested through expected outputs."],
        ],
    )

    document.add_heading("Chapter 5: Findings, Suggestions and Conclusion", level=1)
    document.add_heading("5.1 Findings", level=2)
    best = max(metrics, key=lambda model: metrics[model]["f1"])
    document.add_paragraph(
        f"The selected model is {best}. It achieved accuracy {metrics[best]['accuracy']:.4f}, precision "
        f"{metrics[best]['precision']:.4f}, recall {metrics[best]['recall']:.4f}, and F1 score "
        f"{metrics[best]['f1']:.4f}. The results show that a simple tabular clinical dataset can support a useful "
        "academic classification workflow when preprocessing and evaluation are handled carefully."
    )
    document.add_heading("5.2 Suggestions", level=2)
    add_bullets(
        document,
        [
            "Use a larger and more recent dataset for stronger generalization.",
            "Add model explanation methods such as SHAP for richer factor-level interpretation.",
            "Add authenticated user roles if the project is extended into a multi-user system.",
            "Validate predictions with domain experts before considering real-world use.",
        ],
    )
    document.add_heading("5.3 Conclusion", level=2)
    document.add_paragraph(
        "CardioSense successfully implements the required project lifecycle as a working data science application. "
        "It provides local dataset analysis, model comparison, prediction, history storage, testing, and a structured "
        "report. The project is suitable for academic viva demonstration because each module can be explained and "
        "verified independently."
    )

    document.add_heading("Chapter 6: References", level=1)
    refs = [
        "UCI Machine Learning Repository. Heart Disease Dataset. https://archive.ics.uci.edu/dataset/45/heart+disease",
        "Scikit-learn documentation. https://scikit-learn.org/stable/",
        "Streamlit documentation. https://docs.streamlit.io/",
        "Pandas documentation. https://pandas.pydata.org/docs/",
        "Plotly documentation. https://plotly.com/python/",
    ]
    for ref in refs:
        document.add_paragraph(ref, style="List Number")

    document.add_heading("Chapter 7: Appendix", level=1)
    document.add_heading("7.1 Dataset Features", level=2)
    add_table(document, ["Feature"], [[feature] for feature in FEATURES])
    document.add_heading("7.2 Project File Evidence", level=2)
    add_bullets(
        document,
        [
            "Application entry point: app.py",
            "Training script: scripts/train_model.py",
            "Report generator: scripts/generate_report.py",
            "Tests: tests/",
            "Model artifact: artifacts/models/cardiosense_model.joblib",
        ],
    )
    document.save(DOCX_PATH)


def pdf_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName="Times-Bold",
            fontSize=18,
            leading=24,
            alignment=TA_CENTER,
            spaceAfter=18,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Chapter",
            parent=styles["Heading1"],
            fontName="Times-Bold",
            fontSize=16,
            leading=20,
            spaceBefore=12,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Subhead",
            parent=styles["Heading2"],
            fontName="Times-Bold",
            fontSize=13,
            leading=18,
            spaceBefore=8,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyReport",
            parent=styles["BodyText"],
            fontName="Times-Roman",
            fontSize=12,
            leading=18,
            alignment=TA_LEFT,
            spaceAfter=8,
        )
    )
    return styles


def pdf_table(headers: list[str], rows: list[list[str | int | float]], widths=None):
    data = [headers] + [[str(value) for value in row] for row in rows]
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8EEF5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Times-Roman"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#94A3B8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def build_pdf(summary: dict[str, int | float], metrics: dict, assets: dict[str, Path]) -> None:
    styles = pdf_styles()
    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        rightMargin=2.5 * cm,
        leftMargin=2.5 * cm,
        topMargin=3.0 * cm,
        bottomMargin=2.2 * cm,
    )
    story = []
    body = styles["BodyReport"]
    story.append(Paragraph("CardioSense: Heart Disease Risk Prediction Web App", styles["ReportTitle"]))
    story.append(Paragraph("M.Sc. Data Science Semester IV Project Report", body))
    story.append(Spacer(1, 18))
    story.append(
        pdf_table(
            ["Field", "Value"],
            [
                ["Student PRN", "PRN"],
                ["Student Name", "Full Name"],
                ["Course", "M.Sc. Data Science Semester IV Project Course"],
                ["Submission Format", "Soft copy PDF"],
            ],
            widths=[5 * cm, 10 * cm],
        )
    )
    story.append(PageBreak())

    sections = [
        (
            "Chapter 1: Introduction",
            [
                "CardioSense predicts heart disease risk from structured clinical indicators using a local dataset and a trained machine learning model.",
                "The system computerizes dataset analysis, model comparison, risk prediction, and prediction history storage.",
                "The work is important because it demonstrates a complete academic data science lifecycle from raw data to a working web application.",
            ],
        ),
        (
            "Chapter 2: System Analysis",
            [
                "The problem is to build an educational prediction system that accepts patient indicators and returns an interpretable risk result.",
                "Functional requirements include dataset loading, training, performance display, prediction form, and SQLite history.",
                "The project is technically feasible with Python, Streamlit, scikit-learn, pandas, Plotly, SQLite, and pytest.",
            ],
        ),
        (
            "Chapter 3: System Design",
            [
                "The design separates data access, validation, modeling, database storage, visualization, and UI modules.",
                "SQLite stores id, timestamp, input JSON, probability, predicted class, and risk band for each prediction.",
            ],
        ),
    ]
    for title, paragraphs in sections:
        story.append(Paragraph(title, styles["Chapter"]))
        for text in paragraphs:
            story.append(Paragraph(text, body))
        if title.endswith("System Design"):
            for asset, caption in [
                (assets["dfd"], "Figure 3.1: Context DFD"),
                (assets["erd"], "Figure 3.2: ERD"),
                (assets["dashboard"], "Figure 3.3: Dashboard screen design"),
                (assets["model"], "Figure 3.4: Model performance screen design"),
                (assets["prediction"], "Figure 3.5: Prediction form screen design"),
            ]:
                story.append(PdfImage(str(asset), width=15.5 * cm, height=8.8 * cm))
                story.append(Paragraph(caption, body))

    story.append(Paragraph("Chapter 4: Testing and Implementation", styles["Chapter"]))
    story.append(
        pdf_table(
            ["Module", "Implementation"],
            [
                ["Data", f"{summary['records']} records, {summary['features']} features."],
                ["Model", "Logistic Regression and Random Forest comparison."],
                ["Web App", "Dashboard, performance, prediction, history, and about pages."],
                ["Database", "SQLite prediction history."],
            ],
            widths=[4 * cm, 11 * cm],
        )
    )
    rows = [[model, values["accuracy"], values["precision"], values["recall"], values["f1"]] for model, values in metrics.items()]
    story.append(Spacer(1, 10))
    story.append(pdf_table(["Model", "Accuracy", "Precision", "Recall", "F1"], rows, widths=[5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm]))
    story.append(Spacer(1, 10))
    story.append(
        pdf_table(
            ["Testing Type", "Coverage"],
            [
                ["Unit", "Validation, risk bands, data loading, helper functions."],
                ["Module", "Training pipeline, artifact creation, database save/load."],
                ["System", "End-to-end prediction and history workflow."],
                ["Black Box", "Valid, invalid, and boundary input cases."],
            ],
            widths=[4 * cm, 11 * cm],
        )
    )

    best = max(metrics, key=lambda model: metrics[model]["f1"])
    story.append(Paragraph("Chapter 5: Findings, Suggestions and Conclusion", styles["Chapter"]))
    story.append(
        Paragraph(
            f"The selected model is {best} with F1 score {metrics[best]['f1']:.4f}. The project confirms that a complete local risk prediction workflow can be built with open-source tools.",
            body,
        )
    )
    story.append(
        Paragraph(
            "Future scope includes larger datasets, SHAP explanations, authentication, and expert validation before any practical use.",
            body,
        )
    )
    story.append(Paragraph("Chapter 6: References", styles["Chapter"]))
    for ref in [
        "UCI Machine Learning Repository. Heart Disease Dataset. https://archive.ics.uci.edu/dataset/45/heart+disease",
        "Scikit-learn documentation. https://scikit-learn.org/stable/",
        "Streamlit documentation. https://docs.streamlit.io/",
        "Pandas documentation. https://pandas.pydata.org/docs/",
        "Plotly documentation. https://plotly.com/python/",
    ]:
        story.append(Paragraph(ref, body))
    story.append(Paragraph("Chapter 7: Appendix", styles["Chapter"]))
    story.append(Paragraph("Dataset features: " + ", ".join(FEATURES), body))
    doc.build(story)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    df = load_dataset()
    summary = summarize_dataset(df)
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assets = create_assets(summary, metrics)
    build_docx(summary, metrics, assets)
    build_pdf(summary, metrics, assets)
    print(f"Created {DOCX_PATH}")
    print(f"Created {PDF_PATH}")


if __name__ == "__main__":
    main()
