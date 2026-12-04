"""
Train the diabetes model and save everything the web app needs.

This script repeats the steps from notebooks/model_training.ipynb exactly:
  1. Treat 0 as "missing" for Glucose, BloodPressure, SkinThickness, Insulin and BMI
  2. Fill those gaps with the column mean (Glucose, BloodPressure) or median (the rest)
  3. Standardise every feature with StandardScaler
  4. Split 80/20 with random_state=1
  5. Fit a LogisticRegression with default settings

It then evaluates the model on the 20% test split and writes:
  diabetes_project/predictor/model/diabetes_model.pkl
  diabetes_project/predictor/model/scaler.pkl
  diabetes_project/predictor/model/model_info.json   (metrics shown on the About page)

Run from the repository root:
    python ml/train_model.py
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "diabetes.csv"
MODEL_DIR = ROOT / "diabetes_project" / "predictor" / "model"

FEATURES = [
    "Pregnancies",
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI",
    "DiabetesPedigreeFunction",
    "Age",
]
ZERO_MEANS_MISSING = ["Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI"]
FILL_WITH_MEAN = ["Glucose", "BloodPressure"]
TEST_SIZE = 0.2
RANDOM_STATE = 1


def load_and_clean(path):
    raw = pd.read_csv(path)
    df = raw.copy()
    df[ZERO_MEANS_MISSING] = df[ZERO_MEANS_MISSING].replace(0, np.nan)
    fill_values = {
        col: float(df[col].mean() if col in FILL_WITH_MEAN else df[col].median())
        for col in ZERO_MEANS_MISSING
    }
    df = df.fillna(fill_values)
    return raw, df, fill_values


def main():
    raw, df, fill_values = load_and_clean(DATA_PATH)

    scaler = StandardScaler()
    X = pd.DataFrame(scaler.fit_transform(df[FEATURES]), columns=FEATURES)
    y = df["Outcome"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE
    )
    model = LogisticRegression()
    model.fit(X_train, y_train)

    predicted = model.predict(X_test)
    probability = model.predict_proba(X_test)[:, 1]
    tn, fp, fn, tp = confusion_matrix(y_test, predicted).ravel()

    info = {
        "dataset": {
            "name": "Pima Indians Diabetes Database",
            "rows": int(len(raw)),
            "with_diabetes": int(raw["Outcome"].sum()),
            "without_diabetes": int((raw["Outcome"] == 0).sum()),
            "age_min": int(raw["Age"].min()),
            "age_max": int(raw["Age"].max()),
        },
        "model": "Logistic regression",
        "sklearn_version": sklearn.__version__,
        "split": {
            "test_size": TEST_SIZE,
            "random_state": RANDOM_STATE,
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
        },
        "metrics": {
            "accuracy": round(float(accuracy_score(y_test, predicted)), 4),
            "precision": round(float(precision_score(y_test, predicted)), 4),
            "recall": round(float(recall_score(y_test, predicted)), 4),
            "f1": round(float(f1_score(y_test, predicted)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, probability)), 4),
            # Accuracy you would get by always answering "no diabetes"
            "baseline_accuracy": round(float((y_test == 0).mean()), 4),
        },
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "intercept": float(model.intercept_[0]),
        "coefficients": {f: float(c) for f, c in zip(FEATURES, model.coef_[0])},
        "fill_values": fill_values,
        "missing_counts": {col: int((raw[col] == 0).sum()) for col in ZERO_MEANS_MISSING},
        # Used by the web form when an optional field is left blank
        "defaults_for_blank": {
            "SkinThickness": fill_values["SkinThickness"],
            "Insulin": fill_values["Insulin"],
            "DiabetesPedigreeFunction": float(raw["DiabetesPedigreeFunction"].median()),
        },
    }

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_DIR / "diabetes_model.pkl")
    joblib.dump(scaler, MODEL_DIR / "scaler.pkl")
    (MODEL_DIR / "model_info.json").write_text(json.dumps(info, indent=2) + "\n")

    m = info["metrics"]
    print(f"Saved model to {MODEL_DIR}")
    print(
        f"Test accuracy {m['accuracy']:.1%} | precision {m['precision']:.1%} | "
        f"recall {m['recall']:.1%} | ROC-AUC {m['roc_auc']:.3f} | "
        f"always-'no' baseline {m['baseline_accuracy']:.1%}"
    )


if __name__ == "__main__":
    main()
