import pandas as pd
import joblib

from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score

from xgboost import XGBClassifier

# ================= LOAD DATA =================
df = pd.read_csv("./data/Health_Risk_Dataset.csv")

# Drop ID
df.drop(columns=["Patient_ID"], inplace=True)

# ================= LABELING (MANDATORY) =================
def assign_risk(row):
    spo2 = row["Oxygen_Saturation"]
    hr = row["Heart_Rate"]
    temp = row["Temperature"]

    if spo2 < 85 or hr > 160:
        return "Critical"
    elif spo2 < 90 or hr > 120:
        return "High"
    elif spo2 < 95 or hr > 100:
        return "Moderate"
    else:
        return "Low"

df["Risk_Level"] = df.apply(assign_risk, axis=1)

# ================= FEATURES =================
X = df.drop(columns=["Risk_Level", "O2_Scale"])
y = df["Risk_Level"]

# ================= ENCODE TARGET =================
le = LabelEncoder()
y_encoded = le.fit_transform(y)

# ================= SCALE =================
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

# ================= SPLIT =================
X_train, X_test, y_train, y_test = train_test_split(
    X_scaled,
    y_encoded,
    test_size=0.2,
    stratify=y_encoded,
    random_state=42
)

# ================= MODEL =================
model = XGBClassifier(
    objective="multi:softprob",
    num_class=len(le.classes_),
    n_estimators=300,
    max_depth=4,
    learning_rate=0.05,
    subsample=0.85,
    colsample_bytree=0.85,
    eval_metric="mlogloss",
    random_state=42
)

model.fit(X_train, y_train)

# ================= EVALUATION =================
y_pred = model.predict(X_test)

print("\nAccuracy:", accuracy_score(y_test, y_pred))
print("\nClassification Report:\n")
print(classification_report(y_test, y_pred, target_names=le.classes_))

# ================= SAVE =================
joblib.dump(model, "model/health_risk_model.pkl")
joblib.dump(scaler, "model/scaler.pkl")
joblib.dump(le, "model/label_encoder.pkl")

print("\nSaved to /model:")
print("- health_risk_model.pkl")
print("- scaler.pkl")
print("- label_encoder.pkl")
