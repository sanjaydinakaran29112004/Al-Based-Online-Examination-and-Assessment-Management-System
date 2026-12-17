import os
from app.config import Settings

_EMBEDDING_MODEL = None
_QUESTION_PIPELINE = None


def get_embedding_model():
    """
    Lazily load SentenceTransformer (all-MiniLM-L6-v2) from local cache.
    Returns None if sentence-transformers is not installed or model is not cached.
    """
    global _EMBEDDING_MODEL
    if _EMBEDDING_MODEL is not None:
        return _EMBEDDING_MODEL
    try:
        from sentence_transformers import SentenceTransformer
        cache_dir = Settings.MODEL_CACHE_DIR
        os.makedirs(cache_dir, exist_ok=True)
        _EMBEDDING_MODEL = SentenceTransformer(
            Settings.EMBEDDING_MODEL,
            cache_folder=cache_dir,
            device="cpu",
        )
        return _EMBEDDING_MODEL
    except Exception:
        return None


def get_question_generator_pipeline():
    """
    Lazily load Hugging Face T5/FLAN-T5 question generation pipeline from local cache.
    Returns None if transformers/torch is not installed or model is unavailable.
    """
    global _QUESTION_PIPELINE
    if _QUESTION_PIPELINE is not None:
        return _QUESTION_PIPELINE
    try:
        from transformers import pipeline
        cache_dir = Settings.MODEL_CACHE_DIR
        os.makedirs(cache_dir, exist_ok=True)
        _QUESTION_PIPELINE = pipeline(
            "text2text-generation",
            model=Settings.QUESTION_MODEL,
            model_kwargs={"cache_dir": cache_dir},
            device=-1,
        )
        return _QUESTION_PIPELINE
    except Exception:
        return None


def get_ai_models_health():
    return {
        "questionModel": {
            "name": Settings.QUESTION_MODEL,
            "loaded": _QUESTION_PIPELINE is not None,
            "fallback": "NLP template generator (NLTK/spaCy/TF-IDF)",
        },
        "embeddingModel": {
            "name": Settings.EMBEDDING_MODEL,
            "loaded": _EMBEDDING_MODEL is not None,
            "fallback": "TF-IDF cosine similarity",
        },
        "cacheDir": Settings.MODEL_CACHE_DIR,
    }
