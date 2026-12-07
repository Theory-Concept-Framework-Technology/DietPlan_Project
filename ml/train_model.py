
import os
import json
import numpy as np
import pandas as pd
import psycopg2
import joblib
import mlflow

from dotenv import load_dotenv
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

# ==========================================
# 1. PROJECT CONFIGURATION
# ==========================================

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL not found in .env")

os.makedirs("ml/models", exist_ok=True)
os.makedirs("ml/data", exist_ok=True)

# ==========================================
# 2. DATA EXTRACTION
# ==========================================

conn = psycopg2.connect(DATABASE_URL)

query = """
SELECT
    gender,
    date_of_birth,
    height_cm,
    current_weight_kg
FROM users
WHERE
    date_of_birth IS NOT NULL
    AND height_cm IS NOT NULL
    AND current_weight_kg IS NOT NULL
"""

df = pd.read_sql_query(query, conn)
conn.close()

print("\n========== DATA EXTRACTION ==========")
print("Records fetched:", len(df))

# ==========================================
# 3. DATA CLEANING
# ==========================================

df["date_of_birth"] = pd.to_datetime(df["date_of_birth"])

today = pd.Timestamp.today().normalize()

df["age"] = (
    today.year
    - df["date_of_birth"].dt.year
    - (
        (df["date_of_birth"].dt.month > today.month)
        |
        (
            (df["date_of_birth"].dt.month == today.month)
            &
            (df["date_of_birth"].dt.day > today.day)
        )
    ).astype(int)
)

df["gender"] = (
    df["gender"]
    .fillna("Unknown")
    .astype(str)
    .str.strip()
    .str.lower()
)

df["gender_encoded"] = df["gender"].map(
    lambda x: (
        1.0 if x in ["male", "m"]
        else 0.0 if x in ["female", "f"]
        else 0.5
    )
)

df = df[
    df["age"].between(18, 100)
    & df["height_cm"].between(100, 250)
    & df["current_weight_kg"].between(25, 300)
].copy()

print("\n========== DATA CLEANING ==========")
print("Valid records:", len(df))

if len(df) < 20:
    raise ValueError("Not enough valid records for training.")

# ==========================================
# 4. DEMO TARGET GENERATION
# ==========================================

gender_adjustment = df["gender"].map(
    lambda x: (
        5 if x in ["male", "m"]
        else -161 if x in ["female", "f"]
        else -78
    )
)

df["demo_bmr_kcal"] = (
    10 * df["current_weight_kg"]
    + 6.25 * df["height_cm"]
    - 5 * df["age"]
    + gender_adjustment
)

df.to_csv(
    "ml/data/bmr_demo_dataset.csv",
    index=False
)

# ==========================================
# 5. FEATURE SELECTION
# ==========================================

X = df[
    [
        "age",
        "height_cm",
        "current_weight_kg",
        "gender_encoded"
    ]
]

y = df["demo_bmr_kcal"]

# ==========================================
# 6. TRAIN TEST SPLIT
# ==========================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42
)

print("\n========== DATA SPLIT ==========")
print("Training records:", len(X_train))
print("Testing records:", len(X_test))

# ==========================================
# 7. MODEL TRAINING
# ==========================================

model = Pipeline([
    ("scaler", StandardScaler()),
    ("regressor", LinearRegression())
])

print("\n========== MODEL TRAINING ==========")

model.fit(X_train, y_train)

predictions = model.predict(X_test)

# ==========================================
# 8. MODEL EVALUATION
# ==========================================

mae = mean_absolute_error(y_test, predictions)

rmse = np.sqrt(
    mean_squared_error(y_test, predictions)
)

r2 = r2_score(y_test, predictions)

print("\n========== MODEL PERFORMANCE ==========")
print(f"MAE: {mae:.2f}")
print(f"RMSE: {rmse:.2f}")
print(f"R2 Score: {r2:.4f}")

# ==========================================
# 9. SAVE MODEL
# ==========================================

model_path = "ml/models/bmr_regression_model.pkl"

joblib.dump(model, model_path)

metrics = {
    "model_name": "LinearRegression",
    "target": "demo_bmr_kcal",
    "mae": float(mae),
    "rmse": float(rmse),
    "r2_score": float(r2),
    "training_records": int(len(X_train)),
    "testing_records": int(len(X_test)),
    "dataset_type": "synthetic_demo"
}

metrics_path = "ml/models/metrics.json"

with open(metrics_path, "w") as file:
    json.dump(metrics, file, indent=4)

print("\n========== MODEL SAVED ==========")
print("Model:", model_path)
print("Metrics:", metrics_path)

# ==========================================
# 10. MLFLOW TRACKING - SQLITE BACKEND
# ==========================================

# Use local SQLite database for MLflow tracking
mlflow.set_tracking_uri("sqlite:///mlflow.db")

# Create or select experiment
mlflow.set_experiment("DietPlan-BMR-Demo")

with mlflow.start_run():

    # Log parameters
    mlflow.log_param("model_name", "LinearRegression")
    mlflow.log_param("algorithm", "Linear Regression")
    mlflow.log_param("test_size", 0.20)
    mlflow.log_param("dataset_records", len(df))

    # Log evaluation metrics
    mlflow.log_metric("MAE", float(mae))
    mlflow.log_metric("RMSE", float(rmse))
    mlflow.log_metric("R2_Score", float(r2))

    # Log model and metrics as artifacts
    mlflow.log_artifact(model_path)
    mlflow.log_artifact(metrics_path)

print("\n========== MLFLOW TRACKING ==========")
print("Experiment: DietPlan-BMR-Demo")
print("Tracking database: mlflow.db")

print("\n====================================")
print("ML TRAINING COMPLETED SUCCESSFULLY!")
print("MLFLOW TRACKING COMPLETED SUCCESSFULLY!")
print("====================================")
