import math
import re
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from app.ai.preprocess import normalize_text, tokenize_and_lemmatize, NEGATION_WORDS
from app.ai.model_loader import get_embedding_model


def _has_negation(text):
    tokens = set(re.findall(r"[a-zA-Z']+", normalize_text(text).lower()))
    return bool(tokens & NEGATION_WORDS)


def _detect_keyword_stuffing(tokens):
    if len(tokens) < 6:
        return False
    counts = Counter(tokens)
    most_common_freq = counts.most_common(1)[0][1]
    unique_ratio = len(counts) / len(tokens)
    if unique_ratio < 0.35 or (most_common_freq / len(tokens)) > 0.35:
        return True
    return len(tokens) >= 8 and unique_ratio <= 0.55 and most_common_freq >= 2


def evaluate_descriptive_answer(
    student_answer,
    reference_answer,
    accepted_answers=None,
    required_concepts=None,
    rubric=None,
    max_marks=5.0,
    weights=None,
):
    """
    Explainable NLP-assisted descriptive answer evaluation.
    Uses TF-IDF cosine similarity (lexical similarity), concept coverage,
    and rubric completeness. Provisional only; requires faculty review.
    """
    max_marks = float(max_marks or 5.0)
    w = weights or {"lexical": 0.40, "concepts": 0.40, "rubric": 0.20}

    student_norm = normalize_text(student_answer)
    ref_norm = normalize_text(reference_answer)

    if not student_norm:
        return {
            "suggestedMarks": 0.0,
            "maxMarks": max_marks,
            "lexicalSimilarity": 0.0,
            "conceptCoverage": 0.0,
            "rubricCompleteness": 0.0,
            "matchedConcepts": [],
            "missingConcepts": list(required_concepts or rubric or []),
            "flags": ["empty_answer"],
            "explanation": "No answer was provided by the student.",
            "reviewRequired": True,
        }

    # Compare against reference answer + accepted alternatives
    candidates = [c for c in [ref_norm] + [normalize_text(a) for a in (accepted_answers or [])] if c]
    lexical_sim = 0.0
    similarity_method = "tfidf_lexical"
    if candidates:
        embed_model = get_embedding_model()
        if embed_model is not None:
            try:
                emb_stu = embed_model.encode([student_norm], normalize_embeddings=True)
                emb_cands = embed_model.encode(candidates, normalize_embeddings=True)
                sims = cosine_similarity(emb_stu, emb_cands)[0]
                lexical_sim = round(max(0.0, float(max(sims))), 4)
                similarity_method = "sentence_transformer_semantic"
            except Exception:
                embed_model = None

        if embed_model is None:
            best_sim = 0.0
            for cand in candidates:
                s_tokens = " ".join(tokenize_and_lemmatize(student_norm, preserve_negations=True))
                c_tokens = " ".join(tokenize_and_lemmatize(cand, preserve_negations=True))
                if not s_tokens or not c_tokens:
                    continue
                try:
                    vec = TfidfVectorizer(ngram_range=(1, 2))
                    mat = vec.fit_transform([s_tokens, c_tokens])
                    sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
                    best_sim = max(best_sim, sim)
                except ValueError:
                    pass
            lexical_sim = round(best_sim, 4)

    # Concept coverage
    student_lemmas = tokenize_and_lemmatize(student_norm, preserve_negations=True)
    student_lemma_set = set(student_lemmas)
    student_lower = student_norm.lower()

    concepts = [c.strip() for c in (required_concepts or []) if isinstance(c, str) and c.strip()]
    if not concepts and ref_norm:
        # Derive key concepts from reference answer lemmas
        ref_lemmas = tokenize_and_lemmatize(ref_norm, preserve_negations=False)
        concepts = list(dict.fromkeys(ref_lemmas))[:8]

    matched_concepts = []
    missing_concepts = []
    for c in concepts:
        c_lemmas = tokenize_and_lemmatize(c, preserve_negations=False)
        if c.lower() in student_lower or (c_lemmas and all(cl in student_lemma_set for cl in c_lemmas)):
            matched_concepts.append(c)
        else:
            missing_concepts.append(c)

    concept_cov = round(len(matched_concepts) / len(concepts), 4) if concepts else lexical_sim

    # Rubric completeness
    rubric_items = [r.strip() for r in (rubric or []) if isinstance(r, str) and r.strip()]
    if rubric_items:
        rubric_hits = 0
        for r in rubric_items:
            r_lemmas = tokenize_and_lemmatize(r, preserve_negations=False)
            if r.lower() in student_lower or (r_lemmas and any(rl in student_lemma_set for rl in r_lemmas)):
                rubric_hits += 1
        rubric_score = round(rubric_hits / len(rubric_items), 4)
    else:
        rubric_score = round((lexical_sim + concept_cov) / 2.0, 4)

    flags = []
    # Negation conflict check
    if ref_norm and (_has_negation(student_norm) != _has_negation(ref_norm)):
        flags.append("negation_conflict")

    # Keyword stuffing check
    if _detect_keyword_stuffing(student_lemmas):
        flags.append("keyword_stuffing_risk")

    # Irrelevant / very low similarity check
    if lexical_sim < 0.15 and concept_cov < 0.20:
        flags.append("low_relevance")

    raw_ratio = (
        w["lexical"] * lexical_sim
        + w["concepts"] * concept_cov
        + w["rubric"] * rubric_score
    )

    if "negation_conflict" in flags:
        raw_ratio = min(raw_ratio, 0.35)
    if "keyword_stuffing_risk" in flags:
        raw_ratio = min(raw_ratio, 0.45)

    suggested = round(min(max_marks, max(0.0, raw_ratio * max_marks)), 2)

    explanation = (
        f"TF-IDF lexical similarity: {lexical_sim:.2f} (weight {int(w['lexical']*100)}%), "
        f"concept coverage: {concept_cov:.2f} ({len(matched_concepts)}/{len(concepts)} concepts, weight {int(w['concepts']*100)}%), "
        f"rubric completeness: {rubric_score:.2f} (weight {int(w['rubric']*100)}%)."
    )
    if flags:
        explanation += f" Flags raised for faculty review: {', '.join(flags)}."

    return {
        "suggestedMarks": suggested,
        "maxMarks": max_marks,
        "lexicalSimilarity": lexical_sim,
        "similarityMethod": similarity_method,
        "conceptCoverage": concept_cov,
        "rubricCompleteness": rubric_score,
        "matchedConcepts": matched_concepts,
        "missingConcepts": missing_concepts,
        "flags": flags,
        "explanation": explanation,
        "reviewRequired": True,
    }


def validate_scoring_against_human(examples, tolerance=0.5):
    """
    Compare AI-suggested marks against human-awarded marks.
    Returns actual MAE, RMSE, average difference, and tolerance agreement.
    """
    if not examples:
        return {
            "status": "incomplete",
            "message": "No human-graded validation dataset provided.",
            "sampleCount": 0,
        }

    diffs = []
    abs_diffs = []
    sq_diffs = []
    within_tol = 0

    for ex in examples:
        res = evaluate_descriptive_answer(
            student_answer=ex.get("studentAnswer", ""),
            reference_answer=ex.get("referenceAnswer", ""),
            required_concepts=ex.get("requiredConcepts"),
            rubric=ex.get("rubric"),
            max_marks=float(ex.get("maxMarks", 5.0)),
        )
        human = float(ex.get("humanMarks", 0.0))
        ai_marks = res["suggestedMarks"]
        diff = ai_marks - human
        diffs.append(diff)
        abs_diffs.append(abs(diff))
        sq_diffs.append(diff ** 2)
        if abs(diff) <= tolerance:
            within_tol += 1

    n = len(examples)
    return {
        "status": "evaluated",
        "sampleCount": n,
        "mae": round(sum(abs_diffs) / n, 4),
        "rmse": round(math.sqrt(sum(sq_diffs) / n), 4),
        "averageDifference": round(sum(diffs) / n, 4),
        "agreementWithinTolerance": round(within_tol / n, 4),
        "tolerance": tolerance,
    }
