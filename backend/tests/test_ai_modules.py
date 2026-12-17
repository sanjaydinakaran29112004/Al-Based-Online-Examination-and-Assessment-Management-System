import os
import tempfile
import pandas as pd
from app.ai.question_generator import generate_questions_from_material
from app.ai.answer_evaluator import evaluate_descriptive_answer, validate_scoring_against_human
from app.ai.difficulty_predictor import predict_difficulty, load_difficulty_model
from app.ai.adaptive_assessment import next_adaptive_difficulty
from app.ai.train_model import train_difficulty_model


def test_nlp_question_generation():
    material = (
        "Random Forest is an ensemble machine learning algorithm that constructs multiple decision trees during training. "
        "TF-IDF stands for Term Frequency Inverse Document Frequency and measures word importance across documents. "
        "Cosine Similarity computes the cosine of the angle between two non-zero vectors in an inner product space. "
        "Natural Language Processing enables computers to analyze and structure human language text."
    )
    candidates, err = generate_questions_from_material(
        text=material,
        subject_id="507f1f77bcf86cd799439011",
        topic="AI & NLP",
        question_type="mixed",
        count=4,
    )
    assert err is None
    assert len(candidates) >= 2
    for c in candidates:
        assert c["reviewStatus"] == "Draft"
        assert c["creationSource"] == "nlp_generated"
        assert c["sourceSentence"]


def test_descriptive_answer_evaluation_and_flags():
    ref = "TF-IDF converts documents into weighted term vectors, and cosine similarity measures the angle between vectors."
    good = evaluate_descriptive_answer(
        student_answer="Cosine similarity measures the angle between TF-IDF weighted term vectors of documents.",
        reference_answer=ref,
        required_concepts=["TF-IDF", "cosine similarity", "vectors"],
        max_marks=5.0,
    )
    assert good["reviewRequired"] is True
    assert good["suggestedMarks"] > 2.0
    assert good["lexicalSimilarity"] > 0.2

    negated = evaluate_descriptive_answer(
        student_answer="TF-IDF does not convert documents and cosine similarity never measures vectors.",
        reference_answer=ref,
        required_concepts=["TF-IDF", "cosine similarity", "vectors"],
        max_marks=5.0,
    )
    assert "negation_conflict" in negated["flags"]
    assert negated["suggestedMarks"] <= 1.75

    stuffed = evaluate_descriptive_answer(
        student_answer="vectors vectors vectors vectors vectors vectors vectors vectors",
        reference_answer=ref,
        required_concepts=["vectors"],
        max_marks=5.0,
    )
    assert "keyword_stuffing_risk" in stuffed["flags"]


def test_ai_validation_metrics():
    examples = [
        {
            "studentAnswer": "Random Forest combines multiple decision trees.",
            "referenceAnswer": "Random Forest is an ensemble of decision trees.",
            "requiredConcepts": ["Random Forest", "decision trees"],
            "maxMarks": 5.0,
            "humanMarks": 4.5,
        },
        {
            "studentAnswer": "Unrelated text about cooking.",
            "referenceAnswer": "Random Forest is an ensemble of decision trees.",
            "requiredConcepts": ["Random Forest", "decision trees"],
            "maxMarks": 5.0,
            "humanMarks": 0.0,
        },
    ]
    report = validate_scoring_against_human(examples, tolerance=1.5)
    assert report["status"] == "evaluated"
    assert report["sampleCount"] == 2
    assert "mae" in report and "rmse" in report


def test_difficulty_fallback_and_ml_training():
    fallback = predict_difficulty({"questionText": "Define AI.", "questionType": "short_answer", "marks": 1})
    assert fallback["suggestedDifficulty"] in ("Easy", "Medium", "Hard")

    # Train RF on synthetic unit-test fixture in temp dir
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "labeled.csv")
        rows = []
        for i in range(21):
            diff = ["Easy", "Medium", "Hard"][i % 3]
            rows.append({
                "word_count": 8 + (i % 3) * 12,
                "avg_word_length": 4.5 + (i % 3) * 0.8,
                "question_type": (i % 3) * 2,
                "num_options": 4 if i % 3 == 0 else 0,
                "marks": 1 + (i % 3) * 2,
                "estimated_time": 30 + (i % 3) * 90,
                "technical_keyword_count": 1 + (i % 3) * 3,
                "sentence_count": 1 + (i % 3),
                "difficulty": diff,
            })
        pd.DataFrame(rows).to_csv(csv_path, index=False)
        model_dir = os.path.join(tmpdir, "models")
        trained = train_difficulty_model(csv_path, model_dir)
        assert trained is True
        status = load_difficulty_model(model_dir)
        assert status["available"] is True
        assert status["mode"] == "random_forest_ml"


def test_adaptive_difficulty_engine():
    assert next_adaptive_difficulty("Medium", [True, True]) == "Hard"
    assert next_adaptive_difficulty("Medium", [False, False]) == "Easy"
    assert next_adaptive_difficulty("Medium", [True, False]) == "Medium"
