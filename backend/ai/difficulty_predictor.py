import hashlib
import json
import os
import re
import joblib
import numpy as np

QUESTION_TYPE_MAP = {
    "single_mcq": 0,
    "multiple_mcq": 1,
    "true_false": 2,
    "fill_blank": 3,
    "short_answer": 4,
    "descriptive": 5,
    "numerical": 6,
}

DIFFICULTY_CLASSES = ["Easy", "Medium", "Hard"]

_LOADED_PIPELINE = None
_MODEL_STATUS = {
    "available": False,
    "mode": "rule_based_fallback",
    "version": None,
    "message": "Trained ML difficulty model not found. Using transparent rule-based difficulty suggestion.",
}


def extract_question_features(question_data):
    text = str(question_data.get("questionText") or "")
    words = re.findall(r"[a-zA-Z0-9-]+", text)
    word_count = len(words)
    avg_word_length = (sum(len(w) for w in words) / word_count) if word_count > 0 else 0.0
    q_type = QUESTION_TYPE_MAP.get(question_data.get("questionType", "single_mcq"), 0)
    num_options = len(question_data.get("options") or [])
    marks = float(question_data.get("marks") or 1.0)
    estimated_time = int(question_data.get("estimatedTime") or 60)
    technical_keywords = sum(1 for w in words if len(w) >= 7)
    sentence_count = max(1, len(re.split(r"[.!?]+", text.strip())))

    return {
        "word_count": word_count,
        "avg_word_length": round(avg_word_length, 3),
        "question_type": q_type,
        "num_options": num_options,
        "marks": marks,
        "estimated_time": estimated_time,
        "technical_keyword_count": technical_keywords,
        "sentence_count": sentence_count,
    }


def _file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def load_difficulty_model(model_dir):
    global _LOADED_PIPELINE, _MODEL_STATUS
    registry_path = os.path.join(model_dir, "registry.json")
    model_path = os.path.join(model_dir, "difficulty_model.joblib")

    if not os.path.exists(registry_path) or not os.path.exists(model_path):
        _LOADED_PIPELINE = None
        _MODEL_STATUS = {
            "available": False,
            "mode": "rule_based_fallback",
            "version": None,
            "message": "Trained ML difficulty model not available. Using transparent rule-based fallback.",
        }
        return _MODEL_STATUS

    try:
        with open(registry_path, "r", encoding="utf-8") as f:
            registry = json.load(f)
        active = registry.get("activeModel")
        if not active or not active.get("isActive"):
            raise ValueError("No active model in registry.")
        expected_checksum = active.get("checksum")
        actual_checksum = _file_sha256(model_path)
        if expected_checksum and expected_checksum != actual_checksum:
            raise ValueError("Model checksum mismatch.")
        _LOADED_PIPELINE = joblib.load(model_path)
        _MODEL_STATUS = {
            "available": True,
            "mode": "random_forest_ml",
            "version": active.get("version"),
            "trainedAt": active.get("trainedAt"),
            "metrics": active.get("metrics", {}),
            "message": "Trained Random Forest difficulty model loaded.",
        }
    except Exception as exc:
        _LOADED_PIPELINE = None
        _MODEL_STATUS = {
            "available": False,
            "mode": "rule_based_fallback",
            "version": None,
            "message": f"Model unavailable ({exc}). Using rule-based fallback.",
        }
    return _MODEL_STATUS


def get_model_status():
    return dict(_MODEL_STATUS)


def predict_difficulty(question_data):
    features = extract_question_features(question_data)

    if _LOADED_PIPELINE is not None:
        feature_vec = np.array([[
            features["word_count"],
            features["avg_word_length"],
            features["question_type"],
            features["num_options"],
            features["marks"],
            features["estimated_time"],
            features["technical_keyword_count"],
            features["sentence_count"],
        ]])
        pred = _LOADED_PIPELINE.predict(feature_vec)[0]
        proba = None
        if hasattr(_LOADED_PIPELINE, "predict_proba"):
            probs = _LOADED_PIPELINE.predict_proba(feature_vec)[0]
            classes = list(_LOADED_PIPELINE.classes_)
            proba = {str(classes[i]): round(float(probs[i]), 4) for i in range(len(classes))}
        return {
            "suggestedDifficulty": str(pred),
            "mode": "random_forest_ml",
            "probabilities": proba,
            "features": features,
            "limitations": "Model predictions are advisory; faculty may override difficulty.",
        }

    # Transparent rule-based fallback when ML model is not trained
    score = 0
    if features["word_count"] >= 25 or features["marks"] >= 5 or features["question_type"] == 5:
        score += 2
    elif features["word_count"] >= 14 or features["marks"] >= 2:
        score += 1

    if features["technical_keyword_count"] >= 5 or features["estimated_time"] >= 180:
        score += 1

    if score >= 3:
        difficulty = "Hard"
    elif score >= 1:
        difficulty = "Medium"
    else:
        difficulty = "Easy"

    return {
        "suggestedDifficulty": difficulty,
        "mode": "rule_based_fallback",
        "probabilities": None,
        "features": features,
        "limitations": "ML model not trained yet; using rule-based heuristic on word count, marks, question type, and technical terms.",
    }
