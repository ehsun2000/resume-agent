"""
Response cache for the Resume Agent.

Flow:
  1. Normalize incoming question
  2. Grep cache/ for keyword matches
  3. Return cached answer if found
  4. Otherwise return None → agent asks LLM
  5. Validate answer against resume, then save to cache/
"""

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

CACHE_DIR = Path(__file__).parent / "cache"


def _normalize(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _slug(text: str) -> str:
    """Convert normalized question to a filename-safe slug."""
    return re.sub(r"\s+", "_", _normalize(text))[:60]


def _keywords(text: str) -> list[str]:
    """Extract meaningful words (skip stopwords)."""
    stopwords = {"what", "are", "your", "you", "can", "do", "have", "is",
                 "the", "a", "an", "me", "my", "i", "tell", "about", "how",
                 "many", "much", "which", "who", "where", "when", "why"}
    words = _normalize(text).split()
    return [w for w in words if w not in stopwords and len(w) > 2]


def _jaccard(a: set, b: set) -> float:
    """Jaccard similarity between two keyword sets."""
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def find(question: str, threshold: float = 0.7) -> str | None:
    """
    Search cache/ for a matching answer.
    Uses grep to find candidate files, then ranks by Jaccard similarity
    on keyword sets. Only returns a match if similarity >= threshold.
    """
    keywords = set(_keywords(question))
    if not keywords:
        return None

    # grep cache dir for files containing any keyword
    candidates: dict[str, int] = {}
    for kw in keywords:
        result = subprocess.run(
            ["grep", "-ril", kw, str(CACHE_DIR)],
            capture_output=True, text=True
        )
        for filepath in result.stdout.strip().splitlines():
            candidates[filepath] = candidates.get(filepath, 0) + 1

    if not candidates:
        return None

    # score each candidate by Jaccard similarity of keyword sets
    best_file, best_score = None, 0.0
    for filepath in candidates:
        content = Path(filepath).read_text()
        kw_match = re.search(r"KEYWORDS: (.+)", content)
        if not kw_match:
            continue
        cached_keywords = set(k.strip() for k in kw_match.group(1).split(","))
        score = _jaccard(keywords, cached_keywords)
        if score > best_score:
            best_score = score
            best_file = filepath

    if best_score < threshold:
        return None

    content = Path(best_file).read_text()
    match = re.search(r"ANSWER:\n(.*)", content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return None


def validate(answer: str, resume: dict) -> bool:
    """
    Simple validation: check that named entities in the answer
    (companies, tech names) exist somewhere in the resume text.
    Returns True if answer seems consistent, False if suspicious.
    """
    resume_text = json.dumps(resume).lower()

    # extract capitalized words from answer as potential named entities
    entities = re.findall(r"\b[A-Z][a-zA-Z0-9+#.]+\b", answer)
    # ignore common English words
    ignore = {"I", "My", "The", "This", "That", "In", "At", "For",
              "To", "Of", "And", "Or", "But", "With", "From", "Is",
              "Are", "Was", "Have", "Has", "Can", "Will", "Be", "A"}
    entities = [e for e in entities if e not in ignore]

    if not entities:
        return True  # no named entities to verify

    # check if at least 80% of named entities exist in resume
    found = sum(1 for e in entities if e.lower() in resume_text)
    ratio = found / len(entities)
    return ratio >= 0.8


def save(question: str, answer: str):
    """Save a validated Q&A pair to cache/."""
    slug = _slug(question)
    filepath = CACHE_DIR / f"{slug}.md"

    # if file exists, append a version suffix
    if filepath.exists():
        i = 2
        while (CACHE_DIR / f"{slug}_{i}.md").exists():
            i += 1
        filepath = CACHE_DIR / f"{slug}_{i}.md"

    content = f"""QUESTION: {question}
NORMALIZED: {_normalize(question)}
KEYWORDS: {", ".join(_keywords(question))}
SAVED_AT: {datetime.now().isoformat()}

ANSWER:
{answer}
"""
    filepath.write_text(content)
