# ChiniMeter

![ChiniMeter home page](screenshots/home.png)

> **Chini** (চিনি) means both "sugar" and "I recognise" in Bangla. ChiniMeter estimates diabetes risk from routine health values and helps you recognise which of them drove the result.

A Django web app that estimates a person's chance of diabetes from eight health values, using a logistic regression model I trained with scikit-learn. Instead of a bare yes or no, it shows the risk as a percentage, where that sits against an average person and the model's cut-off, and which values pushed the estimate up or down.

<!-- After deploying, add your link here, for example:
**Website:** https://your-app.onrender.com
-->

**Repository:** https://github.com/KhushnurAnjum26/Diabetes-Detection-Project-Using-ML-and-Frontend

> This is a learning project. It is not a medical tool and can't diagnose diabetes.

## Features

### Risk estimate
- Risk shown as a percentage, with a low, moderate or high label
- A reference-range bar comparing the result with an average person in the data (30%) and the model's 50% cut-off
- A breakdown of how much each value raised or lowered the estimate

### Form
- Values grouped into "About you", "Test results" and "Family history", with units and plain-language help for each
- Server-side validation with clear messages, such as "Enter a value between 40 and 250 mg/dL."
- Optional fields for insulin, skin thickness and family history score, filled with typical values when left blank
- A BMI calculator that works it out from height and weight
- Two real example records from the dataset, so visitors can try it without their own test results
- "Change these values" takes you back to the form with your values still filled in

### About the model page
- Accuracy, precision, recall and ROC-AUC on the test set, each explained in plain words
- Confusion matrix and a comparison with the "always say no" baseline
- The model's weights, including two that point the opposite way from medical expectation
- How missing values are handled, and the model's limitations

### JSON API
- `POST /api/predict/` returns the same estimate and breakdown as JSON

### Across the app
- Responsive layout for phones and desktops
- Keyboard and screen-reader friendly: labelled fields, linked error messages, visible focus, reduced-motion support
- No database and nothing stored: values are used once and discarded
- Self-hosted font, so it works without Google Fonts or a CDN

## Screenshots

### Result
![Result page with risk bar and factor breakdown](screenshots/result.png)

### Form
![Form with grouped fields and example records](screenshots/form.png)

### About the model
![Test results, confusion matrix and model weights](screenshots/about.png)

### Mobile
<img src="screenshots/mobile.png" alt="Result page on a phone" width="300">

## Model results

Trained on 614 records and tested on 154 records it never saw (80/20 split, `random_state=1`).

| Metric | Score | In plain words |
|---|---|---|
| Accuracy | 77.9% | Right for 120 of 154 people |
| Precision | 74.4% | Of 43 people flagged as likely diabetic, 32 were |
| Recall | 58.2% | Found 32 of 55 people with diabetes, missed 23 |
| ROC-AUC | 0.867 | Ranks people with diabetes above people without fairly well |
| Baseline | 64.3% | Accuracy from always answering "no diabetes" |

Recall is the weak point: the model misses about 4 in 10 people who do have diabetes, which is one reason it shouldn't be used for real decisions.

## How it works

1. **Cleaning.** Zeros in glucose, blood pressure, skin thickness, insulin and BMI mean "missing" in this dataset, so they're replaced with the column mean or median.
2. **Scaling.** `StandardScaler` puts every value on the same scale, so 0 means "the dataset average".
3. **Model.** A `LogisticRegression` turns the scaled values into a probability.
4. **Explanation.** In logistic regression, each value adds `weight × scaled value` to the log-odds. The app applies each of your values on its own to an average person (30%) and shows the change in percentage points. This stays meaningful even when the overall risk is close to 0% or 100%.

The code is split so each part does one job:

- `predictor/ml.py` loads the model once and turns form values into a result and an explanation
- `predictor/forms.py` holds the eight fields, their limits and their error messages, shared by the web form and the API
- `predictor/views.py` has the pages and the API
- `ml/train_model.py` repeats the notebook's training steps and saves the model files and test results the site displays

## Tech stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Language |
| Django 5.2 (LTS) | Web framework, forms, templates |
| scikit-learn 1.7 | StandardScaler and LogisticRegression |
| pandas, NumPy | Data cleaning and model input |
| Jupyter Notebook | Exploration and training |
| HTML, CSS, JavaScript | Interface, without a CSS framework |
| WhiteNoise, Gunicorn | Serving the app in production |

## Getting started

### Prerequisites
- Python 3.12 or 3.13
- Git

### Installation

```bash
git clone https://github.com/KhushnurAnjum26/Diabetes-Detection-Project-Using-ML-and-Frontend.git
cd Diabetes-Detection-Project-Using-ML-and-Frontend
python -m venv venv
```

Activate the virtual environment:

```bash
# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

Install the packages and start the server:

```bash
pip install -r requirements.txt
cd diabetes_project
python manage.py runserver
```

Then open http://127.0.0.1:8000 in your browser. No database setup is needed.

### Useful commands

| Command | What it does |
|---|---|
| `python manage.py runserver` | Starts the development server (run inside `diabetes_project/`) |
| `python manage.py test` | Runs the 14 automated tests (run inside `diabetes_project/`) |
| `python ml/train_model.py` | Retrains the model and updates its test results (run from the repository root) |

## API

```bash
curl -X POST http://127.0.0.1:8000/api/predict/ \
  -H "Content-Type: application/json" \
  -d '{"age": 50, "pregnancies": 6, "bmi": 33.6, "glucose": 148, "blood_pressure": 72, "skin_thickness": 35, "dpf": 0.627}'
```

`insulin`, `skin_thickness` and `dpf` are optional. The response looks like this (shortened):

```json
{
  "probability": 0.6936,
  "risk_level": "high",
  "likely_diabetes": true,
  "threshold": 0.5,
  "factors": [
    {"feature": "glucose", "value": 148.0, "filled_in": false, "effect_points": 22.3},
    {"feature": "pregnancies", "value": 6.0, "filled_in": false, "effect_points": 5.7}
  ],
  "note": "A machine learning estimate for learning purposes, not a medical diagnosis."
}
```

Missing or out-of-range values return status `400` with a message for each field.

## Deploying

The app is ready for [Render](https://render.com) or any host that runs Python.

1. Create a new **Web Service** on Render and connect this repository.
2. Set the commands:
   - **Build command:** `pip install -r requirements.txt && python diabetes_project/manage.py collectstatic --noinput`
   - **Start command:** `gunicorn --chdir diabetes_project diabetes_project.wsgi`
3. Add these environment variables:
   - `DJANGO_DEBUG` = `0`
   - `DJANGO_SECRET_KEY` = a long random value. You can make one with `python -c "import secrets; print(secrets.token_urlsafe(50))"`
4. Deploy. The `.python-version` file tells Render to use Python 3.12, and the settings add Render's web address to the allowed hosts automatically.

On another host, also set `DJANGO_ALLOWED_HOSTS` (for example `myapp.example.com`) and `DJANGO_CSRF_TRUSTED_ORIGINS` (for example `https://myapp.example.com`).

## Project structure

```
├── data/
│   └── diabetes.csv                # Pima Indians Diabetes Database
├── ml/
│   └── train_model.py              # Repeats the notebook's training and saves the model
├── notebooks/
│   ├── model_training.ipynb        # Exploration, cleaning and training
│   └── Feature_Selection_For_Diabetes(Pima).ipynb
├── screenshots/
├── diabetes_project/
│   ├── manage.py
│   ├── diabetes_project/           # Settings and URL setup
│   └── predictor/                  # The app
│       ├── model/                  # diabetes_model.pkl, scaler.pkl, model_info.json
│       ├── templates/              # Home, form, result, about, 404 and 500 pages
│       ├── static/                 # CSS, JavaScript, font, icon
│       ├── forms.py                # Fields, limits and error messages
│       ├── ml.py                   # Prediction and explanation
│       ├── views.py                # Pages and API
│       └── tests.py
├── requirements.txt
└── .python-version
```

## Dataset

The Pima Indians Diabetes Database, originally from the National Institute of Diabetes and Digestive and Kidney Diseases and shared through the UCI Machine Learning Repository and Kaggle. It has 768 records of women of Pima heritage aged 21 to 81: 268 with diabetes and 500 without.

## Limitations

- Everyone in the data is a woman of Pima heritage aged 21 or over, so estimates for other people are less reliable.
- 768 records is a small dataset for a medical model.
- Glucose must be the 2-hour oral glucose tolerance test reading, not a fasting or random reading.
- The scaler is fitted on all rows before the train/test split, as in the original notebook. Fitting it on the training rows only would be stricter, though the effect on logistic regression is small.

## What I learned

- Cleaning medical data where 0 really means "missing"
- Training and evaluating a classifier, and why accuracy alone can hide a low recall
- Explaining a logistic regression's output in terms a non-expert can follow
- Serving a scikit-learn model from Django, and sharing one form between HTML pages and a JSON API
- Writing tests that check the app's numbers match the trained model exactly
- Preparing a Django app for production with environment variables, WhiteNoise and Gunicorn

## Roadmap

- [x] Train and evaluate the model
- [x] Web form, result page with explanations, and model page
- [x] JSON API and automated tests
- [ ] Deploy a live demo
- [ ] Compare with random forest and gradient boosting, using cross-validation

## Author

**Khushnur Anjum**
- GitHub: [KhushnurAnjum26](https://github.com/KhushnurAnjum26)
- LinkedIn: [khushnur-anjum-tashme](https://linkedin.com/in/khushnur-anjum-tashme)
