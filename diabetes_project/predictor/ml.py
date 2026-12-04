"""
Loading the trained model and turning form values into a result.

The model is a logistic regression trained on standardised features, which
makes its answer easy to explain: each feature adds (coefficient x scaled value)
to the log-odds. A scaled value of 0 means "exactly the dataset average", so
that product tells us how far this one value pushes the risk away from an
average person.

To show it in percentage points, each value is applied on its own to an
otherwise average person (whose risk is sigmoid(intercept), about 30%). This
stays meaningful even when the overall risk is close to 0% or 100%.
"""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

MODEL_DIR = Path(__file__).resolve().parent / "model"
THRESHOLD = 0.5  # the model says "likely diabetes" at 50% or more


@dataclass(frozen=True)
class Feature:
    key: str          # name used in the form and the JSON API
    column: str       # column name the model was trained with
    label: str
    unit: str = ""


FEATURES = [
    Feature("pregnancies", "Pregnancies", "Pregnancies"),
    Feature("glucose", "Glucose", "Glucose", "mg/dL"),
    Feature("blood_pressure", "BloodPressure", "Blood pressure", "mm Hg"),
    Feature("skin_thickness", "SkinThickness", "Skin thickness", "mm"),
    Feature("insulin", "Insulin", "Insulin", "µU/mL"),
    Feature("bmi", "BMI", "BMI"),
    Feature("dpf", "DiabetesPedigreeFunction", "Family history score"),
    Feature("age", "Age", "Age", "years"),
]
COLUMNS = [f.column for f in FEATURES]

RISK_LEVELS = {
    "low": {
        "label": "Low",
        "summary": "The model sees a low chance of diabetes for these values.",
    },
    "moderate": {
        "label": "Moderate",
        "summary": (
            "Below the model's 50% cut-off, but higher than for many people "
            "in the data."
        ),
    },
    "high": {
        "label": "High",
        "summary": (
            "Above the model's 50% cut-off, so it predicts diabetes for these "
            "values. Only a blood test can confirm this, so please talk to a doctor."
        ),
    },
}


def sigmoid(x):
    return 1 / (1 + math.exp(-x))


@lru_cache(maxsize=1)
def load():
    """Load the model, scaler and metrics once, the first time they're needed."""
    model = joblib.load(MODEL_DIR / "diabetes_model.pkl")
    scaler = joblib.load(MODEL_DIR / "scaler.pkl")
    info = json.loads((MODEL_DIR / "model_info.json").read_text())
    return model, scaler, info


def model_info():
    return load()[2]


def defaults_for_blank():
    """Values used when an optional field is left empty, keyed by form field."""
    by_column = model_info()["defaults_for_blank"]
    return {f.key: by_column[f.column] for f in FEATURES if f.column in by_column}


def average_person_risk():
    """Risk for someone whose every value equals the dataset average."""
    return sigmoid(model_info()["intercept"])


def risk_level(probability):
    if probability >= THRESHOLD:
        return "high"
    if probability >= 0.25:
        return "moderate"
    return "low"


def predict(values):
    """
    values: dict keyed by Feature.key. Optional fields may be None.
    Returns everything the result page and the API need.
    """
    model, scaler, info = load()
    defaults = defaults_for_blank()
    intercept = info["intercept"]
    average = sigmoid(intercept)

    used = {}
    filled_in = set()
    for f in FEATURES:
        value = values.get(f.key)
        if value is None:
            value = defaults[f.key]
            filled_in.add(f.key)
        used[f.key] = float(value)

    row = pd.DataFrame([[used[f.key] for f in FEATURES]], columns=COLUMNS)
    scaled = pd.DataFrame(scaler.transform(row), columns=COLUMNS)
    probability = float(model.predict_proba(scaled)[0, 1])

    factors = []
    for f, coef, z in zip(FEATURES, model.coef_[0], scaled.iloc[0]):
        push = float(coef * z)
        # Percentage points this value alone adds for an otherwise average person
        effect = (sigmoid(intercept + push) - average) * 100
        factors.append(
            {
                "key": f.key,
                "label": f.label,
                "unit": f.unit,
                "value": used[f.key],
                "filled_in": f.key in filled_in,
                "effect_points": round(effect, 1),
            }
        )
    factors.sort(key=lambda item: abs(item["effect_points"]), reverse=True)

    biggest = max(abs(item["effect_points"]) for item in factors) or 1
    for item in factors:
        points = item["effect_points"]
        item["bar_percent"] = round(abs(points) / biggest * 100)
        if points >= 0.5:
            item["direction"], item["effect_text"] = "up", f"+{points:.1f} pts"
        elif points <= -0.5:
            item["direction"], item["effect_text"] = "down", f"−{abs(points):.1f} pts"
        else:
            item["direction"], item["effect_text"] = "flat", "little effect"
        shown = f"{item['value']:g}" + (f" {item['unit']}" if item["unit"] else "")
        item["value_text"] = f"Not given, used {shown}" if item["filled_in"] else shown

    level = risk_level(probability)
    percent = round(probability * 100)
    if percent >= 100:
        percent_text = ">99"
    elif percent <= 0:
        percent_text = "<1"
    else:
        percent_text = str(percent)
    return {
        "probability": probability,
        "percent": percent,
        "percent_text": percent_text,
        "likely_diabetes": probability >= THRESHOLD,
        "risk_level": level,
        "risk_label": RISK_LEVELS[level]["label"],
        "summary": RISK_LEVELS[level]["summary"],
        "average_percent": round(average * 100),
        "factors": factors,
    }
