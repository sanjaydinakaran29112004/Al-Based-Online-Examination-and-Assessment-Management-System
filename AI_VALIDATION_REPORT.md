# AI & ML Validation Report – ExamAI

**Verification Date:** 2026-12-15

## 1. NLP Pipeline & Question Generation
- **Implementation:** `backend/ai/preprocess.py`, `backend/ai/question_generator.py`
- **Libraries:** NLTK, spaCy, Scikit-learn `TfidfVectorizer`, `pypdf`, `python-docx`.
- **Verification:** `test_nlp_question_generation` passed. Generated candidate questions from source text with `reviewStatus: "Draft"`, `creationSource: "nlp_generated"`, and `sourceSentence` attribution.
- **Note on spaCy Model:** `spacy.util.is_package('en_core_web_sm')` returned `False` in the current virtual environment; `preprocess.py` automatically used its documented regex/NLTK fallback. Run `python -m spacy download en_core_web_sm` for full spaCy NER.

## 2. Question Difficulty Prediction (Random Forest)
- **Implementation:** `backend/ai/difficulty_predictor.py`, `backend/ai/train_model.py`
- **Dataset Status:** **BLOCKED** — No genuine faculty-labeled institutional dataset (`backend/datasets/difficulty_labeled.csv`) is present. A documented template is provided at `backend/datasets/difficulty_labeled_template.csv`.
- **Model Registry Status:** `backend/models/registry.json` has `activeModel: null`; the backend operates in `rule_based_fallback` mode.
- **Unit-Test Verification:** `test_difficulty_fallback_and_ml_training` verified training `RandomForestClassifier(n_estimators=100, class_weight="balanced")` on a 21-row temporary fixture, persisting `difficulty_model.joblib` with SHA256 checksum, and loading via `load_difficulty_model()`.

## 3. AI-Assisted Descriptive Answer Evaluation
- **Implementation:** `backend/ai/answer_evaluator.py`
- **Signals:** TF-IDF cosine similarity (`lexicalSimilarity`, 40% weight), required concept coverage (40% weight), rubric completeness (20% weight).
- **Safety Flags Verified (`test_descriptive_answer_evaluation_and_flags`):**
  - Paraphrased correct answer scored > 2.0/5.0 with `reviewRequired: True`.
  - Negated statement triggered `negation_conflict` flag and capped suggested marks (`<= 1.75`).
  - Repeated keyword stuffing triggered `keyword_stuffing_risk` flag.
- **Human-Graded Validation Dataset Status:** **BLOCKED** — No genuine human-graded validation dataset is present; `validate_scoring_against_human()` MAE/RMSE computation was verified on unit-test examples (`test_ai_validation_metrics`).

## 4. Known Limitations
1. English-language NLP processing only.
2. Scanned PDFs without extractable text (OCR) are not supported.
3. All AI-generated questions and descriptive marks require faculty review before formal use.
