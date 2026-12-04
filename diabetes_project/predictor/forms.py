from django import forms


def number_field(kind, label, minimum, maximum, *, unit="", help_text="", required=True,
                 step="any", placeholder="", required_message=""):
    """A number input with friendly error messages and the attributes the page needs."""
    range_text = f"between {minimum:g} and {maximum:g}{' ' + unit if unit else ''}"
    field_class = forms.IntegerField if kind == "int" else forms.FloatField
    field = field_class(
        label=label,
        min_value=minimum,
        max_value=maximum,
        required=required,
        help_text=help_text,
        error_messages={
            "required": required_message or f"Enter your {label.lower()}.",
            "invalid": "Enter a number.",
            "min_value": f"Enter a value {range_text}.",
            "max_value": f"Enter a value {range_text}.",
        },
        widget=forms.NumberInput(
            attrs={
                "inputmode": "numeric" if kind == "int" else "decimal",
                "step": "1" if kind == "int" else step,
                "min": minimum,
                "max": maximum,
                "placeholder": placeholder,
            }
        ),
    )
    field.unit = unit
    return field


class RiskForm(forms.Form):
    """The eight values the model was trained on. Names match ml.FEATURES keys."""

    age = number_field(
        "int", "Age", 21, 100, unit="years", placeholder="e.g. 35",
        help_text="The data covers adults aged 21 and over.",
    )
    pregnancies = number_field(
        "int", "Pregnancies", 0, 20, placeholder="e.g. 2",
        required_message="Enter the number of pregnancies, or 0 if none.",
        help_text="Number of times pregnant. Enter 0 if none.",
    )
    bmi = number_field(
        "float", "BMI", 10, 70, placeholder="e.g. 27.5", required_message="Enter your BMI.",
        help_text="Body mass index: weight in kg divided by height in metres squared.",
    )
    glucose = number_field(
        "float", "Glucose", 40, 250, unit="mg/dL", placeholder="e.g. 120",
        required_message="Enter your 2-hour glucose reading.",
        help_text=(
            "Blood glucose 2 hours after a glucose drink (OGTT). "
            "If your report is in mmol/L, multiply by 18."
        ),
    )
    blood_pressure = number_field(
        "float", "Blood pressure", 30, 140, unit="mm Hg", placeholder="e.g. 80",
        help_text="The lower number of a reading like 120/80 (diastolic).",
    )
    insulin = number_field(
        "float", "Insulin", 10, 900, unit="µU/mL", required=False, placeholder="Optional",
        help_text="2-hour serum insulin. Leave blank if you don't know it.",
    )
    skin_thickness = number_field(
        "float", "Skin thickness", 5, 100, unit="mm", required=False, placeholder="Optional",
        help_text="Triceps skinfold, measured with calipers. Leave blank if you don't know it.",
    )
    dpf = number_field(
        "float", "Family history score", 0.05, 2.5, required=False, placeholder="Optional",
        help_text=(
            "The diabetes pedigree function: a score for diabetes in your family. "
            "Leave blank if you don't know it."
        ),
    )

    GROUPS = [
        ("About you", ["age", "pregnancies", "bmi"]),
        ("Test results", ["glucose", "blood_pressure", "insulin", "skin_thickness"]),
        ("Family history", ["dpf"]),
    ]

    def full_clean(self):
        super().full_clean()
        # Let screen readers read the error message along with the help text
        for name in self.errors:
            if name in self.fields:
                self.fields[name].widget.attrs["aria-describedby"] = (
                    f"id_{name}_error id_{name}_helptext"
                )

    def groups(self):
        return [(title, [self[name] for name in names]) for title, names in self.GROUPS]
