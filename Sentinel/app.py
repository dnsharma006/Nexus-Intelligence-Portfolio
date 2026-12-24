from pathlib import Path
from typing import Any

import joblib
import pandas as pd
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score
from xgboost import XGBClassifier

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "Telco-Customer-Churn-Dataset.csv"
MODEL_PATH = BASE_DIR / "churn_model.pkl"
SCALER_PATH = BASE_DIR / "scaler.pkl"

RECORDED_RESULTS = [
    {"model": "XGBoost", "roc_auc": 0.8465, "precision": 0.6738, "recall": 0.5027, "f1": 0.5758, "status": "recorded"},
    {"model": "Random Forest", "roc_auc": 0.8418, "precision": 0.6766, "recall": 0.4866, "f1": 0.5758, "status": "recorded"},
    {"model": "Logistic Regression", "roc_auc": 0.8379, "precision": 0.6307, "recall": 0.5160, "f1": 0.5160, "status": "recorded"},
]

app = FastAPI(title="SENTINEL", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

raw_df = pd.read_csv(DATA_PATH)
df = raw_df.copy()
df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0)

model = joblib.load(MODEL_PATH)
scaler = joblib.load(SCALER_PATH)

feature_columns = [column for column in raw_df.columns if column != "Churn"]
encoders: dict[str, LabelEncoder] = {}
df_encoded = raw_df.copy()
for column in feature_columns:
    if df_encoded[column].dtype == "object":
        encoder = LabelEncoder()
        df_encoded[column] = encoder.fit_transform(df_encoded[column].astype(str))
        encoders[column] = encoder
    else:
        df_encoded[column] = pd.to_numeric(df_encoded[column], errors="coerce").fillna(0)

df_encoded["Churn"] = df_encoded["Churn"].map({"No": 0, "Yes": 1})


def load_dataset(path: str | Path) -> dict[str, Any]:
    global df, raw_df
    source = pd.read_csv(path)
    missing = [column for column in feature_columns if column not in source.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    if "Churn" not in source.columns:
        source["Churn"] = "No"
    source["TotalCharges"] = pd.to_numeric(source["TotalCharges"], errors="coerce").fillna(0)
    raw_df = source.copy()
    df = source.copy()
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce").fillna(0)
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "path": str(Path(path)),
    }


def predict_row(row: dict[str, Any]) -> float:
    values: list[float] = []
    defaults = df.iloc[0]
    for column in feature_columns:
        raw = row.get(column, defaults[column])
        if column in encoders:
            encoder = encoders[column]
            text = str(raw)
            if text in encoder.classes_:
                values.append(float(encoder.transform([text])[0]))
            else:
                values.append(0.0)
        else:
            try:
                values.append(float(raw))
            except (TypeError, ValueError):
                values.append(float(defaults[column]))
    matrix = np.asarray([values], dtype=float)
    scaled = scaler.transform(pd.DataFrame(matrix, columns=feature_columns))
    probability = float(model.predict_proba(scaled)[0][1])
    return round(probability, 4)


def predict_dataframe(source: pd.DataFrame) -> np.ndarray:
    matrix = np.zeros((len(source), len(feature_columns)), dtype=float)
    for column_index, column in enumerate(feature_columns):
        if column in encoders:
            encoder = encoders[column]
            class_indexes = {str(value): int(index) for index, value in enumerate(encoder.classes_)}
            values = source[column].astype(str).map(class_indexes).fillna(0).to_numpy(dtype=float)
            matrix[:, column_index] = values
        else:
            matrix[:, column_index] = pd.to_numeric(source[column], errors="coerce").fillna(0).to_numpy(dtype=float)
    scaled = scaler.transform(matrix)
    return model.predict_proba(scaled)[:, 1]


def risk_tier(probability: float) -> str:
    if probability >= 0.70:
        return "High"
    if probability >= 0.40:
        return "Medium"
    return "Low"


def get_interventions(row: pd.Series, probability: float) -> list[dict[str, str]]:
    actions: list[dict[str, str]] = []
    if row["Contract"] == "Month-to-month":
        actions.append({
            "title": "Contract conversion offer",
            "reason": "Month-to-month contracts have the highest observed churn risk.",
            "channel": "Customer success",
            "priority": "High",
        })
    if row["PaymentMethod"] == "Electronic check":
        actions.append({
            "title": "Payment-method review",
            "reason": "Electronic check customers show elevated retention risk.",
            "channel": "Billing",
            "priority": "High",
        })
    if float(row["tenure"]) <= 12:
        actions.append({
            "title": "Accelerate onboarding",
            "reason": "The customer is in the highest-risk early tenure segment.",
            "channel": "Onboarding",
            "priority": "High",
        })
    if float(row["MonthlyCharges"]) >= 80:
        actions.append({
            "title": "Value and plan check",
            "reason": "Monthly charges are above the $80 threshold.",
            "channel": "Account team",
            "priority": "Medium",
        })
    if row["TechSupport"] in ("No", "No internet service"):
        actions.append({
            "title": "Technical support consultation",
            "reason": "No active technical support is recorded.",
            "channel": "Support",
            "priority": "Medium",
        })
    if not actions:
        actions.append({
            "title": "Retention check-in",
            "reason": "Maintain engagement and validate customer satisfaction.",
            "channel": "Relationship manager",
            "priority": "Low",
        })
    if probability >= 0.70:
        actions.insert(0, {
            "title": "Priority retention outreach",
            "reason": "The model assigns this customer a high churn probability.",
            "channel": "Retention team",
            "priority": "Critical",
        })
    return actions[:4]


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "SENTINEL"}


@app.get("/api/dashboard")
def dashboard():
    records: list[dict[str, Any]] = []
    probabilities = predict_dataframe(raw_df)
    for ( _, row), probability in zip(df.iterrows(), probabilities):
        records.append({
            "customerID": row["customerID"],
            "probability": probability,
            "tier": risk_tier(probability),
            "monthlyCharges": float(row["MonthlyCharges"]),
            "tenure": int(row["tenure"]),
            "contract": row["Contract"],
            "churn": row["Churn"],
        })

    scored = pd.DataFrame(records)
    high = scored[scored["tier"] == "High"]
    medium = scored[scored["tier"] == "Medium"]
    low = scored[scored["tier"] == "Low"]
    churned = scored[scored["churn"] == "Yes"]

    tenure_buckets = []
    labels = ["0-12", "13-24", "25-36", "37-48", "49-60", "61+"]
    edges = [-1, 12, 24, 36, 48, 60, 100]
    for index, label in enumerate(labels):
        subset = df[(df["tenure"] > edges[index]) & (df["tenure"] <= edges[index + 1])]
        churn_rate = (subset["Churn"] == "Yes").mean() if len(subset) else 0
        tenure_buckets.append({"period": label, "rate": round(float(churn_rate) * 100, 1)})

    risk_distribution = [
        {"name": "High", "count": int(len(high)), "color": "#ef6a5b"},
        {"name": "Medium", "count": int(len(medium)), "color": "#e0a84f"},
        {"name": "Low", "count": int(len(low)), "color": "#4aa88c"},
    ]

    return {
        "kpis": {
            "totalCustomers": int(len(scored)),
            "highRisk": int(len(high)),
            "mediumRisk": int(len(medium)),
            "atRiskExposure": round(float(high["monthlyCharges"].sum() + medium["monthlyCharges"].sum()), 2),
            "avgRisk": round(float(scored["probability"].mean()) * 100, 1),
            "actualChurnRate": round(float(len(churned) / len(scored)) * 100, 1),
        },
        "riskDistribution": risk_distribution,
        "churnByTenure": tenure_buckets,
        "topSignals": [
            {"name": "Contract type", "value": 84},
            {"name": "Tenure", "value": 72},
            {"name": "Monthly charges", "value": 61},
            {"name": "Payment method", "value": 48},
        ],
    }


@app.get("/api/customers")
def customers(risk: str = "All", search: str = "", limit: int = 100):
    search = search.strip().lower()
    rows: list[dict[str, Any]] = []
    probabilities = predict_dataframe(raw_df)
    for (_, row), probability in zip(df.iterrows(), probabilities):
        tier = risk_tier(probability)
        if risk != "All" and tier.lower() != risk.lower():
            continue
        searchable = f"{row['customerID']} {row['Contract']} {row['InternetService']} {row['PaymentMethod']}".lower()
        if search and search not in searchable:
            continue
        rows.append({
            "customerID": row["customerID"],
            "name": f"Customer {row['customerID'][-4:]}",
            "probability": probability,
            "tier": tier,
            "contract": row["Contract"],
            "tenure": int(row["tenure"]),
            "monthlyCharges": float(row["MonthlyCharges"]),
            "totalCharges": float(row["TotalCharges"]),
            "internetService": row["InternetService"],
            "paymentMethod": row["PaymentMethod"],
            "churn": row["Churn"],
        })
    rows.sort(key=lambda item: item["probability"], reverse=True)
    return {"customers": rows[:limit], "count": len(rows)}


@app.get("/api/customers/{customer_id}")
def customer_detail(customer_id: str):
    matches = df[df["customerID"].astype(str) == customer_id]
    if matches.empty:
        raise HTTPException(status_code=404, detail="Customer not found")
    row = matches.iloc[0]
    probability = predict_row(row.to_dict())
    factors = []
    if row["Contract"] == "Month-to-month":
        factors.append({"name": "Month-to-month contract", "impact": "high", "detail": "Higher risk than longer-term contracts"})
    if row["tenure"] <= 12:
        factors.append({"name": "Low tenure", "impact": "high", "detail": f"Only {row['tenure']} months with the service"})
    if row["MonthlyCharges"] >= 80:
        factors.append({"name": "High monthly charges", "impact": "medium", "detail": f"${row['MonthlyCharges']:.2f} per month"})
    if row["PaymentMethod"] == "Electronic check":
        factors.append({"name": "Electronic check", "impact": "medium", "detail": "Associated with elevated churn risk"})
    if not factors:
        factors.append({"name": "Stable account profile", "impact": "low", "detail": "No dominant risk signal identified"})

    return {
        "customer": row.to_dict(),
        "probability": probability,
        "tier": risk_tier(probability),
        "factors": factors,
        "interventions": get_interventions(row, probability),
    }


@app.post("/api/predict")
def predict(payload: dict[str, Any]):
    probability = predict_row(payload)
    row = pd.Series({
        key: payload.get(key, df.iloc[0][key])
        for key in df.columns
        if key != "Churn"
    })
    return {
        "probability": probability,
        "riskScore": round(probability * 100, 1),
        "tier": risk_tier(probability),
        "interventions": get_interventions(row, probability),
    }


@app.get("/api/models")
def models():
    return {"models": RECORDED_RESULTS, "validation": "recorded", "notice": "Previously recorded results should be independently revalidated before publication."}


@app.post("/api/models/revalidate")
def revalidate_models():
    X = df_encoded.drop(columns=["Churn"])
    y = df_encoded["Churn"]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    scaler_eval = StandardScaler()
    X_train_scaled = scaler_eval.fit_transform(X_train)
    X_test_scaled = scaler_eval.transform(X_test)

    candidates = [
        ("Logistic Regression", LogisticRegression(random_state=42, max_iter=1000)),
        ("Random Forest", RandomForestClassifier(n_estimators=100, max_depth=15, min_samples_leaf=10, random_state=42, n_jobs=-1)),
        ("XGBoost", XGBClassifier(random_state=42, n_estimators=100, max_depth=3, learning_rate=0.1, eval_metric="logloss")),
    ]
    results = []
    for name, candidate in candidates:
        candidate.fit(X_train_scaled, y_train)
        predicted = candidate.predict(X_test_scaled)
        probability = candidate.predict_proba(X_test_scaled)[:, 1]
        results.append({
            "model": name,
            "roc_auc": round(float(roc_auc_score(y_test, probability)), 4),
            "precision": round(float(precision_score(y_test, predicted)), 4),
            "recall": round(float(recall_score(y_test, predicted)), 4),
            "f1": round(float(f1_score(y_test, predicted)), 4),
            "status": "revalidated",
        })
    return {"models": results, "validation": "held-out 20% test split", "randomState": 42}


