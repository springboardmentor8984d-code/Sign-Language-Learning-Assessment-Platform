import os
import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score


# --------------------------------------------------
# Project Paths
# --------------------------------------------------

PROJECT_ROOT = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        "../../../../../"
    )
)

DATA_PATH = os.path.join(
    PROJECT_ROOT,
    "backend",
    "app",
    "ai",
    "data"
)

MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "backend",
    "app",
    "ai",
    "models",
    "gesture_model.pkl"
)

TRAIN_CSV = os.path.join(
    DATA_PATH,
    "train.csv"
)

TEST_CSV = os.path.join(
    DATA_PATH,
    "test.csv"
)


# --------------------------------------------------
# Load Dataset
# --------------------------------------------------

print("\nLoading Dataset...")
print("-" * 50)

train_df = pd.read_csv(TRAIN_CSV)

test_df = pd.read_csv(TEST_CSV)

print("Datasets Loaded Successfully")

print(f"Training Samples : {len(train_df)}")

print(f"Testing Samples  : {len(test_df)}")


# --------------------------------------------------
# Features / Labels
# --------------------------------------------------

X_train = train_df.drop(
    columns=["label"]
)

Y_train = train_df["label"]

X_test = test_df.drop(
    columns=["label"]
)

Y_test = test_df["label"]


# --------------------------------------------------
# Train Model
# --------------------------------------------------

print("\nTraining Random Forest...")
print("-" * 50)

model = RandomForestClassifier(

    n_estimators=100,

    random_state=42,

    n_jobs=-1

)

model.fit(

    X_train,

    Y_train

)


# --------------------------------------------------
# Accuracy
# --------------------------------------------------

train_predictions = model.predict(
    X_train
)

test_predictions = model.predict(
    X_test
)

train_accuracy = accuracy_score(

    Y_train,

    train_predictions

)

test_accuracy = accuracy_score(

    Y_test,

    test_predictions

)

print(f"Training Accuracy : {train_accuracy:.4f}")

print(f"Testing Accuracy  : {test_accuracy:.4f}")


# --------------------------------------------------
# Save Model
# --------------------------------------------------

joblib.dump(

    model,

    MODEL_PATH

)

print("\nModel Saved Successfully")

print(MODEL_PATH)