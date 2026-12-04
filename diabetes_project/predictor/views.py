import json
from urllib.parse import urlencode

from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import ml
from .forms import RiskForm

# Two real records from the public dataset, so visitors can try the app
# without knowing their own test results.
EXAMPLES = [
    {
        "name": "Lower-risk example",
        "values": {"age": 31, "pregnancies": 1, "bmi": 26.6, "glucose": 85,
                   "blood_pressure": 66, "skin_thickness": 29, "dpf": 0.351},
    },
    {
        "name": "Higher-risk example",
        "values": {"age": 50, "pregnancies": 6, "bmi": 33.6, "glucose": 148,
                   "blood_pressure": 72, "skin_thickness": 35, "dpf": 0.627},
    },
]


def _percent(value):
    return round(value * 100, 1)


def _check_url(values):
    """Link to the form with these values already filled in."""
    filled = {k: f"{v:g}" for k, v in values.items() if v is not None}
    return f"{reverse('check')}?{urlencode(filled)}"


def home(request):
    info = ml.model_info()
    example = EXAMPLES[1]
    sample = ml.predict(example["values"])
    return render(request, "predictor/home.html", {
        "rows": info["dataset"]["rows"],
        "accuracy": _percent(info["metrics"]["accuracy"]),
        "sample": sample,
        "sample_factors": sample["factors"][:3],
        "sample_url": _check_url(example["values"]),
    })


def check(request):
    if request.method == "POST":
        form = RiskForm(request.POST)
        if form.is_valid():
            result = ml.predict(form.cleaned_data)
            return render(request, "predictor/result.html", {
                "result": result,
                "edit_url": _check_url(form.cleaned_data),
            })
    else:
        # Values in the address (from an example link or "Change these values")
        initial = {k: v for k, v in request.GET.items() if k in RiskForm.base_fields}
        form = RiskForm(initial=initial)
    return render(request, "predictor/check.html", {
        "form": form,
        "examples": [{"name": e["name"], "url": _check_url(e["values"])} for e in EXAMPLES],
    })


def api_payload(result):
    """The JSON the API returns for one prediction."""
    return {
        "probability": round(result["probability"], 4),
        "risk_level": result["risk_level"],
        "likely_diabetes": result["likely_diabetes"],
        "threshold": ml.THRESHOLD,
        "factors": [
            {
                "feature": f["key"],
                "value": f["value"],
                "filled_in": f["filled_in"],
                "effect_points": f["effect_points"],
            }
            for f in result["factors"]
        ],
        "note": "A machine learning estimate for learning purposes, not a medical diagnosis.",
    }


def about(request):
    info = ml.model_info()
    labels = {f.column: f.label for f in ml.FEATURES}
    coefficients = sorted(info["coefficients"].items(), key=lambda kv: abs(kv[1]), reverse=True)
    biggest = max(abs(value) for _, value in coefficients)
    weights = [
        {
            "label": labels[column],
            "value_text": "",
            "direction": "up" if value > 0 else "down",
            "effect_text": f"{value:+.2f}".replace("-", "\u2212"),
            "bar_percent": round(abs(value) / biggest * 100),
        }
        for column, value in coefficients
    ]
    cm = info["confusion_matrix"]
    metrics = info["metrics"]
    defaults = info["defaults_for_blank"]
    missing = info["missing_counts"]

    example = EXAMPLES[1]["values"]
    sample = api_payload(ml.predict(example))
    sample["factors"] = sample["factors"][:2] + ["..."]
    response_text = json.dumps(sample, indent=2, ensure_ascii=False).replace('"..."', "...")

    return render(request, "predictor/about.html", {
        "info": info,
        "accuracy": _percent(metrics["accuracy"]),
        "precision": _percent(metrics["precision"]),
        "recall": _percent(metrics["recall"]),
        "baseline": _percent(metrics["baseline_accuracy"]),
        "beats_baseline_by": round((metrics["accuracy"] - metrics["baseline_accuracy"]) * 100, 1),
        "auc": f"{metrics['roc_auc']:.3f}",
        "cm": cm,
        "correct": cm["tn"] + cm["tp"],
        "flagged": cm["tp"] + cm["fp"],
        "diabetic_in_test": cm["tp"] + cm["fn"],
        "weights": weights,
        "average_percent": round(ml.average_person_risk() * 100),
        "missing_insulin": missing["Insulin"],
        "missing_skin": missing["SkinThickness"],
        "defaults": [
            ("Insulin", f"{defaults['Insulin']:g} µU/mL"),
            ("Skin thickness", f"{defaults['SkinThickness']:g} mm"),
            ("Family history score", f"{defaults['DiabetesPedigreeFunction']:g}"),
        ],
        "api_request": json.dumps(example),
        "api_response": response_text,
    })


@csrf_exempt  # a public, read-only prediction endpoint with no login or cookies
@require_POST
def api_predict(request):
    try:
        data = json.loads(request.body or b"{}")
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "Send a JSON object in the request body."}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({"error": "Send a JSON object in the request body."}, status=400)

    form = RiskForm(data)
    if not form.is_valid():
        errors = {field: [str(e) for e in errs] for field, errs in form.errors.items()}
        return JsonResponse({"error": "Some values are missing or out of range.",
                             "fields": errors}, status=400)

    return JsonResponse(api_payload(ml.predict(form.cleaned_data)))
