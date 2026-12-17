import random
import re
from app.ai.preprocess import (
    normalize_text,
    segment_sentences,
    extract_keywords_tfidf,
    extract_entities_and_concepts,
)


def _find_target_term_in_sentence(sentence, candidate_terms):
    sent_lower = sentence.lower()
    for term in candidate_terms:
        if len(term) < 3:
            continue
        pattern = r"\b" + re.escape(term.lower()) + r"\b"
        match = re.search(pattern, sent_lower)
        if match:
            return sentence[match.start():match.end()]
    return None


def _build_fill_blank(sentence, target):
    pattern = re.compile(re.escape(target), re.IGNORECASE)
    blanked = pattern.sub("_____", sentence, count=1)
    return f"Fill in the blank: {blanked}"


def _build_definition_or_short_question(sentence, target):
    lower = sentence.lower()
    if " is defined as " in lower or " refers to " in lower or " is a " in lower or " is an " in lower:
        return f"Explain the concept of '{target}' based on the course material."
    return f"Briefly describe the role or significance of '{target}' in the context: \"{_build_fill_blank(sentence, target)}\""


def generate_questions_from_material(
    text,
    subject_id,
    topic="General",
    question_type="mixed",
    count=5,
    difficulty="Medium",
    marks=1.0,
):
    """
    NLP-based template question generation using sentence segmentation,
    TF-IDF keyword importance, and entity/noun-phrase extraction.
    """
    norm_text = normalize_text(text)
    sentences = segment_sentences(norm_text)
    if not sentences:
        return [], "Insufficient readable sentences in the provided learning material."

    tfidf_keywords = [k["term"] for k in extract_keywords_tfidf(sentences, top_k=30)]
    entities = [e["text"] for e in extract_entities_and_concepts(norm_text)]

    # Combine unique candidate answer terms prioritizing entities and high-TF-IDF terms
    candidate_terms = []
    seen = set()
    for term in entities + tfidf_keywords:
        t_clean = term.strip()
        if len(t_clean) >= 3 and t_clean.lower() not in seen:
            seen.add(t_clean.lower())
            candidate_terms.append(t_clean)

    if not candidate_terms:
        return [], "Could not extract enough key concepts from the supplied material."

    requested_count = min(max(1, int(count)), 20)
    generated = []
    used_sentences = set()

    type_cycle = (
        ["single_mcq", "fill_blank", "short_answer", "true_false"]
        if question_type == "mixed"
        else [question_type]
    )

    for sent in sentences:
        if len(generated) >= requested_count:
            break
        if sent in used_sentences or len(sent.split()) < 6:
            continue

        target = _find_target_term_in_sentence(sent, candidate_terms)
        if not target:
            continue

        used_sentences.add(sent)
        q_type = type_cycle[len(generated) % len(type_cycle)]
        notes = []

        if q_type == "single_mcq":
            distractors = [
                t for t in candidate_terms
                if t.lower() != target.lower() and t.lower() not in target.lower() and target.lower() not in t.lower()
            ]
            if len(distractors) >= 3:
                chosen_distractors = random.sample(distractors[:12], 3)
                options = chosen_distractors + [target]
                random.shuffle(options)
                q_text = _build_fill_blank(sent, target)
                generated.append({
                    "subjectId": str(subject_id) if subject_id else None,
                    "topic": topic,
                    "questionType": "single_mcq",
                    "questionText": q_text,
                    "options": options,
                    "correctAnswer": target,
                    "referenceAnswer": sent,
                    "sourceSentence": sent,
                    "difficulty": difficulty,
                    "marks": float(marks),
                    "creationSource": "nlp_generated",
                    "generationMethod": "NLP-based template generation (TF-IDF & entity extraction)",
                    "reviewStatus": "Draft",
                    "needsReviewReason": None,
                })
                continue
            else:
                q_type = "fill_blank"
                notes.append("Converted from MCQ to fill_blank due to insufficient distinct distractors in source text.")

        if q_type == "fill_blank":
            generated.append({
                "subjectId": str(subject_id) if subject_id else None,
                "topic": topic,
                "questionType": "fill_blank",
                "questionText": _build_fill_blank(sent, target),
                "options": [],
                "correctAnswer": target,
                "acceptedAnswers": [target],
                "referenceAnswer": sent,
                "sourceSentence": sent,
                "difficulty": difficulty,
                "marks": float(marks),
                "creationSource": "nlp_generated",
                "generationMethod": "NLP-based template generation (TF-IDF & entity extraction)",
                "reviewStatus": "Draft",
                "needsReviewReason": "; ".join(notes) if notes else None,
            })
        elif q_type == "true_false":
            generated.append({
                "subjectId": str(subject_id) if subject_id else None,
                "topic": topic,
                "questionType": "true_false",
                "questionText": f"True or False: {sent}",
                "options": ["True", "False"],
                "correctAnswer": "True",
                "referenceAnswer": sent,
                "sourceSentence": sent,
                "difficulty": difficulty,
                "marks": float(marks),
                "creationSource": "nlp_generated",
                "generationMethod": "NLP-based template generation (source statement verification)",
                "reviewStatus": "Draft",
                "needsReviewReason": "Verify statement clarity before approval.",
            })
        else:
            generated.append({
                "subjectId": str(subject_id) if subject_id else None,
                "topic": topic,
                "questionType": "short_answer",
                "questionText": _build_definition_or_short_question(sent, target),
                "options": [],
                "correctAnswer": None,
                "referenceAnswer": sent,
                "rubric": [target],
                "sourceSentence": sent,
                "difficulty": difficulty,
                "marks": float(marks),
                "creationSource": "nlp_generated",
                "generationMethod": "NLP-based template generation (TF-IDF & entity extraction)",
                "reviewStatus": "Draft",
                "needsReviewReason": None,
            })

    if not generated:
        return [], "No suitable candidate questions could be formed from the supplied sentences."
    return generated, None
