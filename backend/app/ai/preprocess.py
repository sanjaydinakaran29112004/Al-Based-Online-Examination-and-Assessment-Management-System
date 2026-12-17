import io
import re
import unicodedata
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.stem import WordNetLemmatizer
    from nltk.tokenize import sent_tokenize, word_tokenize
except Exception:
    nltk = None

try:
    import spacy
    try:
        _SPACY_NLP = spacy.load("en_core_web_sm")
    except Exception:
        _SPACY_NLP = None
except Exception:
    _SPACY_NLP = None

from pypdf import PdfReader
import docx

NEGATION_WORDS = {"no", "not", "never", "none", "neither", "nor", "without", "cannot", "cant", "n't", "hardly", "barely"}
DEFAULT_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with",
    "by", "from", "up", "about", "into", "over", "after", "is", "are", "was", "were",
    "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "must", "can", "this", "that", "these", "those",
    "it", "its", "they", "them", "their", "we", "our", "you", "your", "he", "she", "his", "her",
    "as", "if", "when", "where", "which", "who", "whom", "what", "how", "why", "than", "then",
}


def get_stopwords(preserve_negations=True):
    sw = set(DEFAULT_STOPWORDS)
    if nltk is not None:
        try:
            sw.update(stopwords.words("english"))
        except (LookupError, OSError, PermissionError):
            pass
    if preserve_negations:
        sw -= NEGATION_WORDS
    return sw


def normalize_text(text):
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", str(text))
    text = re.sub(r"\s+", " ", text).strip()
    return text


def segment_sentences(text):
    text = normalize_text(text)
    if not text:
        return []
    if nltk is not None:
        try:
            sents = sent_tokenize(text)
            return [s.strip() for s in sents if len(s.strip()) > 15]
        except (LookupError, OSError, PermissionError):
            pass
    sents = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sents if len(s.strip()) > 15]


def tokenize_and_lemmatize(text, preserve_negations=True, remove_stopwords=True):
    norm = normalize_text(text).lower()
    if not norm:
        return []

    if _SPACY_NLP is not None:
        doc = _SPACY_NLP(norm)
        sw = get_stopwords(preserve_negations=preserve_negations)
        tokens = []
        for tok in doc:
            if tok.is_punct or tok.is_space:
                continue
            lemma = tok.lemma_.lower().strip()
            if not lemma:
                continue
            if remove_stopwords and lemma in sw:
                continue
            tokens.append(lemma)
        return tokens

    if nltk is not None:
        try:
            raw_tokens = word_tokenize(norm)
        except (LookupError, OSError, PermissionError):
            raw_tokens = re.findall(r"[a-zA-Z0-9_'-]+", norm)
        lemmatizer = WordNetLemmatizer()
        sw = get_stopwords(preserve_negations=preserve_negations)
        tokens = []
        for t in raw_tokens:
            if not re.match(r"^[a-zA-Z0-9_'-]+$", t):
                continue
            try:
                lemma = lemmatizer.lemmatize(t)
            except (LookupError, OSError, PermissionError):
                lemma = t
            if remove_stopwords and lemma in sw:
                continue
            tokens.append(lemma)
        return tokens

    sw = get_stopwords(preserve_negations=preserve_negations)
    raw_tokens = re.findall(r"[a-zA-Z0-9_'-]+", norm)
    if remove_stopwords:
        return [t for t in raw_tokens if t not in sw]
    return raw_tokens


def extract_keywords_tfidf(sentences, top_k=20):
    if not sentences:
        return []
    sw = list(get_stopwords(preserve_negations=False))
    try:
        vectorizer = TfidfVectorizer(stop_words=sw, ngram_range=(1, 2), max_features=200)
        tfidf_matrix = vectorizer.fit_transform(sentences)
        scores = np.asarray(tfidf_matrix.sum(axis=0)).ravel()
        terms = vectorizer.get_feature_names_out()
        ranked = sorted(zip(terms, scores), key=lambda x: x[1], reverse=True)
        return [{"term": t, "score": round(float(s), 4)} for t, s in ranked[:top_k]]
    except ValueError:
        return []


def extract_entities_and_concepts(text):
    norm = normalize_text(text)
    entities = []
    if _SPACY_NLP is not None:
        doc = _SPACY_NLP(norm)
        for ent in doc.ents:
            if 2 <= len(ent.text.strip()) <= 50:
                entities.append({"text": ent.text.strip(), "label": ent.label_})
        for chunk in doc.noun_chunks:
            c = chunk.text.strip()
            if 3 <= len(c) <= 45 and len(c.split()) <= 4:
                entities.append({"text": c, "label": "NOUN_PHRASE"})
    else:
        # Capitalized multi-word phrases and technical terms fallback
        caps = re.findall(r"\b[A-Z][a-zA-Z0-9-]+(?:\s+[A-Z][a-zA-Z0-9-]+){0,3}\b", norm)
        for c in caps:
            if len(c) >= 3:
                entities.append({"text": c, "label": "CONCEPT"})

    seen = set()
    unique = []
    for e in entities:
        key = e["text"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(e)
    return unique


def extract_text_from_file(filename, raw, max_bytes=10 * 1024 * 1024):
    filename = (filename or "").lower()
    if len(raw) > max_bytes:
        return None, f"File exceeds maximum allowed size ({max_bytes // (1024 * 1024)} MB)."

    if filename.endswith(".txt"):
        try:
            return raw.decode("utf-8-sig"), None
        except UnicodeDecodeError:
            return raw.decode("latin-1", errors="replace"), None

    if filename.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(raw))
            pages = [page.extract_text() or "" for page in reader.pages]
            text = "\n".join(pages).strip()
            if not text:
                return None, "No extractable text found in PDF (scanned PDFs without OCR are not supported)."
            return text, None
        except Exception as exc:
            return None, f"Failed to read PDF: {exc}"

    if filename.endswith(".docx"):
        try:
            document = docx.Document(io.BytesIO(raw))
            text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
            if not text:
                return None, "No text found in DOCX document."
            return text, None
        except Exception as exc:
            return None, f"Failed to read DOCX: {exc}"

    return None, "Unsupported file format. Only .txt, .pdf, and .docx are supported."
