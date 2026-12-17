import os
from app.config import Settings


def download_models():
    os.makedirs(Settings.MODEL_CACHE_DIR, exist_ok=True)
    print(f"[INFO] Downloading models to: {Settings.MODEL_CACHE_DIR}")

    try:
        from sentence_transformers import SentenceTransformer
        print(f"[INFO] Downloading embedding model: {Settings.EMBEDDING_MODEL}")
        SentenceTransformer(Settings.EMBEDDING_MODEL, cache_folder=Settings.MODEL_CACHE_DIR, device="cpu")
        print("[SUCCESS] Embedding model downloaded.")
    except ImportError:
        print("[WARN] sentence-transformers is not installed. Install it via pip install sentence-transformers.")
    except Exception as exc:
        print(f"[ERROR] Failed to download embedding model: {exc}")

    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        print(f"[INFO] Downloading question generation model: {Settings.QUESTION_MODEL}")
        AutoTokenizer.from_pretrained(Settings.QUESTION_MODEL, cache_dir=Settings.MODEL_CACHE_DIR)
        AutoModelForSeq2SeqLM.from_pretrained(Settings.QUESTION_MODEL, cache_dir=Settings.MODEL_CACHE_DIR)
        print("[SUCCESS] Question generation model downloaded.")
    except ImportError:
        print("[WARN] transformers/torch not installed. Install them to enable FLAN-T5 generation.")
    except Exception as exc:
        print(f"[ERROR] Failed to download question generation model: {exc}")


if __name__ == "__main__":
    download_models()
