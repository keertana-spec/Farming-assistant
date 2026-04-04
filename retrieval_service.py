import json
import os
import re

DATASET_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "farming_data.json")
# Load dataset into memory
_dataset = []

try:
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        _dataset = json.load(f)
except Exception as e:
    print(f"Warning: Could not load dataset: {e}")

def _tokenize_text(text: str) -> list:
    """Return tokenized words for Tamil and English text (lowercase, punctuation removed)."""
    text = text.lower()
    # Keep Tamil chars, English letters/numbers, and spaces
    text = re.sub(r"[^\u0b80-\u0bffa-z0-9\s]", " ", text)
    return [tok for tok in text.split() if tok]


def get_rag_answer(user_input: str) -> str:
    """
    Finds the best matching entry from the dataset using keyword scoring.
    Counts keyword hits, picks the highest-scoring dataset entry,
    and ignores low-score results.
    """
    if not _dataset:
        return ""

    normalized_input = user_input.lower().strip()
    input_tokens = set(_tokenize_text(user_input))

    best_match = None
    highest_score = 0
    best_ratio = 0.0

    # Minimum number of keyword hits required to consider a match
    MIN_SCORE_THRESHOLD = 1

    for item in _dataset:
        keywords = item.get("keywords", [])
        score = 0

        for kw in keywords:
            kw_normal = kw.lower().strip()
            if not kw_normal:
                continue

            # direct whole phrase match first
            if kw_normal in normalized_input:
                score += 1
                continue

            # match all component tokens (useful for multi-word keywords)
            kw_tokens = [tok for tok in re.split(r"\s+", kw_normal) if tok]
            if any(tok in normalized_input for tok in kw_tokens):
                score += 0.5
                print("---- DEBUG ----")
                print(f"User Input: {user_input}")
                print(f"Keywords: {keywords}")
                print(f"Score: {score}")
            elif kw_tokens and all(tok in input_tokens for tok in kw_tokens):
                score += 1

        if score <= 0:
            continue

        ratio = score / max(len(keywords), 1)

        if score > highest_score or (score == highest_score and ratio > best_ratio):
            highest_score = score
            best_ratio = ratio
            best_match = item

    if best_match and highest_score >= MIN_SCORE_THRESHOLD:
        category = best_match.get("category", "")
        problem = best_match.get("problem", "")
        cause = best_match.get("cause", "")
        steps = best_match.get("steps", [])

        response_lines = []
        if category:
            response_lines.append(f"பயிர்/வகை (Category): {category}")
        if problem:
            response_lines.append(f"பிரச்சனை (Problem): {problem}")
        if cause:
            response_lines.append(f"காரணம் (Cause): {cause}")
        if steps:
            response_lines.append("தீர்வு (Steps):")
            response_lines.extend(f"{idx}. {step}" for idx, step in enumerate(steps, 1))

        return "\n".join(response_lines).strip()

    return ""
