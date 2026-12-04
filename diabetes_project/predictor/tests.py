import json

from django.test import SimpleTestCase
from django.urls import reverse

from . import ml

VALID = {
    "age": 50, "pregnancies": 6, "bmi": 33.6, "glucose": 148,
    "blood_pressure": 72, "skin_thickness": 35, "insulin": "", "dpf": 0.627,
}


class PageTests(SimpleTestCase):
    def test_pages_load(self):
        for name in ["home", "check", "about"]:
            with self.subTest(page=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_unknown_page_uses_custom_404(self):
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Page not found", status_code=404)


class CheckFormTests(SimpleTestCase):
    def test_valid_form_shows_result(self):
        response = self.client.post(reverse("check"), VALID)
        self.assertTemplateUsed(response, "predictor/result.html")
        result = response.context["result"]
        self.assertTrue(0 <= result["probability"] <= 1)
        self.assertEqual(len(result["factors"]), len(ml.FEATURES))

    def test_out_of_range_value_shows_error(self):
        response = self.client.post(reverse("check"), {**VALID, "glucose": 10})
        self.assertTemplateUsed(response, "predictor/check.html")
        self.assertContains(response, "Enter a value between 40 and 250 mg/dL.")

    def test_missing_required_value_shows_error(self):
        response = self.client.post(reverse("check"), {**VALID, "age": ""})
        self.assertContains(response, "Enter your age.")

    def test_blank_optional_fields_use_typical_values(self):
        data = {**VALID, "insulin": "", "skin_thickness": "", "dpf": ""}
        result = self.client.post(reverse("check"), data).context["result"]
        filled = {f["key"] for f in result["factors"] if f["filled_in"]}
        self.assertEqual(filled, {"insulin", "skin_thickness", "dpf"})


class ModelTests(SimpleTestCase):
    def test_probability_matches_scikit_learn(self):
        """The app's number must be exactly what the trained model says."""
        import pandas as pd

        model, scaler, _ = ml.load()
        values = {k: v for k, v in VALID.items() if v != ""}
        values["insulin"] = ml.defaults_for_blank()["insulin"]
        row = pd.DataFrame([[values[f.key] for f in ml.FEATURES]], columns=ml.COLUMNS)
        expected = model.predict_proba(pd.DataFrame(scaler.transform(row), columns=ml.COLUMNS))[0, 1]
        self.assertAlmostEqual(ml.predict(values)["probability"], expected, places=10)

    def test_higher_glucose_means_higher_risk(self):
        values = {k: v for k, v in VALID.items() if v != ""}
        low = ml.predict({**values, "glucose": 90})["probability"]
        high = ml.predict({**values, "glucose": 180})["probability"]
        self.assertGreater(high, low)

    def test_explanations_still_work_at_extreme_risk(self):
        """Near 100%, high BMI and many pregnancies must still show as raising risk."""
        result = ml.predict({"age": 70, "pregnancies": 15, "bmi": 55, "glucose": 240,
                             "blood_pressure": 60, "dpf": 2.3})
        self.assertEqual(result["percent_text"], ">99")
        directions = {f["key"]: f["direction"] for f in result["factors"]}
        self.assertEqual(directions["bmi"], "up")
        self.assertEqual(directions["pregnancies"], "up")

    def test_saved_metrics_match_the_notebook(self):
        self.assertAlmostEqual(ml.model_info()["metrics"]["accuracy"], 0.7792, places=4)


class ApiTests(SimpleTestCase):
    url = "/api/predict/"

    def post_json(self, payload):
        return self.client.post(self.url, json.dumps(payload), content_type="application/json")

    def test_valid_request(self):
        payload = {k: v for k, v in VALID.items() if v != ""}
        response = self.post_json(payload)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(0 <= body["probability"] <= 1)
        self.assertEqual(body["risk_level"], "high")
        self.assertEqual(len(body["factors"]), len(ml.FEATURES))

    def test_invalid_values_return_400_with_field_errors(self):
        response = self.post_json({"age": 5})
        self.assertEqual(response.status_code, 400)
        self.assertIn("glucose", response.json()["fields"])
        self.assertIn("age", response.json()["fields"])

    def test_bad_json_returns_400(self):
        response = self.client.post(self.url, "not json", content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
