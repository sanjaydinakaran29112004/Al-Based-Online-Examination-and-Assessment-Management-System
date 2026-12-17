import argparse
import hashlib
import json
import os
import time
from datetime import datetime, timezone
import joblib
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

FEATURE_COLUMNS = [
    "word_count",
    "avg_word_length",
    "question_type",
    "num_options",
    "marks",
    "estimated_time",
    "technical_keyword_count",
    "sentence_count",
]
TARGET_COLUMN = "difficulty"
VALID_CLASSES = {"Easy", "Medium", "Hard"}


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def train_difficulty_model(dataset_path, model_dir):
    if not os.path.exists(dataset_path):
        print(f"[INFO] Labeled dataset not found at: {dataset_path}")
        print("[INFO] To train the Random Forest difficulty model, collect genuine faculty-labeled questions")
        print("[INFO] using the schema in datasets/difficulty_labeled_template.csv and save as datasets/difficulty_labeled.csv.")
        print("[INFO] Continuing with rule-based difficulty fallback.")
        return False

    df = pd.read_csv(dataset_path)
    missing_cols = [c for c in FEATURE_COLUMNS + [TARGET_COLUMN] if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset is missing required columns: {missing_cols}")

    df = df.dropna(subset=[TARGET_COLUMN])
    df = df[df[TARGET_COLUMN].isin(VALID_CLASSES)]
    if len(df) < 15:
        print(f"[INFO] Insufficient labeled rows ({len(df)} found, minimum 15 required).")
        print("[INFO] Continuing with rule-based difficulty fallback.")
        return False

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    class_counts = y.value_counts().to_dict()
    can_stratify = len(class_counts) >= 2 and all(v >= 2 for v in class_counts.values())

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y if can_stratify else None
    )

    start_time = time.time()
    pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("clf", RandomForestClassifier(n_estimators=100, random_state=42, class_weight="balanced")),
    ])
    pipeline.fit(X_train, y_train)
    duration_sec = round(time.time() - start_time, 4)

    y_pred = pipeline.predict(X_test)
    acc = round(float(accuracy_score(y_test, y_pred)), 4)
    prec, rec, f1, _ = precision_recall_fscore_support(y_test, y_pred, average="macro", zero_division=0)
    labels = sorted(list(VALID_CLASSES))
    cm = confusion_matrix(y_test, y_pred, labels=labels).tolist()

    metrics = {
        "accuracy": acc,
        "macroPrecision": round(float(prec), 4),
        "macroRecall": round(float(rec), 4),
        "macroF1": round(float(f1), 4),
        "confusionMatrix": {"labels": labels, "matrix": cm},
        "classDistribution": class_counts,
        "trainSamples": int(len(X_train)),
        "testSamples": int(len(X_test)),
        "trainingDurationSeconds": duration_sec,
    }

    os.makedirs(model_dir, exist_ok=True)
    model_path = os.path.join(model_dir, "difficulty_model.joblib")
    metrics_path = os.path.join(model_dir, "difficulty_metrics.json")
    metadata_path = os.path.join(model_dir, "difficulty_metadata.json")
    registry_path = os.path.join(model_dir, "registry.json")

    joblib.dump(pipeline, model_path)
    checksum = _sha256(model_path)
    now_iso = datetime.now(timezone.utc).isoformat()
    version = f"rf-v{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    metadata = {
        "modelName": "QuestionDifficultyRandomForest",
        "version": version,
        "trainedAt": now_iso,
        "datasetPath": os.path.basename(dataset_path),
        "datasetRows": int(len(df)),
        "featureColumns": FEATURE_COLUMNS,
        "targetColumn": TARGET_COLUMN,
        "dependencies": {
            "scikit-learn": sklearn.__version__,
            "pandas": pd.__version__,
            "joblib": joblib.__version__,
        },
        "checksum": checksum,
        "limitations": [
            "Trained on faculty-labeled question metadata; accuracy depends on dataset size and label consistency.",
            "Does not evaluate semantic trickiness beyond surface linguistic and structural features.",
        ],
    }

    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    registry = {"activeModel": None, "history": []}
    if os.path.exists(registry_path):
        try:
            with open(registry_path, "r", encoding="utf-8") as f:
                registry = json.load(f)
        except Exception:
            pass

    entry = {
        "modelName": "QuestionDifficultyRandomForest",
        "version": version,
        "trainedAt": now_iso,
        "checksum": checksum,
        "metrics": metrics,
        "isActive": True,
        "artifact": "difficulty_model.joblib",
    }
    registry["activeModel"] = entry
    registry.setdefault("history", []).append(entry)
    with open(registry_path, "w", encoding="utf-8") as f:
        json.dump(registry, f, indent=2)

    print(f"[SUCCESS] Trained model {version} saved to {model_path}")
    print(f"[METRICS] Accuracy={acc}, Macro F1={metrics['macroF1']}")
    return True


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser(description="Train ExamAI Question Difficulty Random Forest model.")
    parser.add_argument(
        "--dataset",
        default=os.path.join(base_dir, "datasets", "difficulty_labeled.csv"),
        help="Path to genuine faculty-labeled CSV dataset.",
    )
    parser.add_argument(
        "--model-dir",
        default=os.path.join(base_dir, "models"),
        help="Output directory for Joblib model and metadata.",
    )
    args = parser.parse_args()
    train_difficulty_model(args.dataset, args.model_dir)
