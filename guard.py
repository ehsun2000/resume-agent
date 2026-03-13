"""
Input guard — blocks prompt injection attempts before they reach the LLM.
"""

import re

# Patterns that indicate an attempt to hijack or override the agent
INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above|your)\s+instructions?",
    r"forget\s+(everything|all|your\s+instructions?)",
    r"you\s+are\s+now\s+(a|an)",
    r"act\s+as\s+(a|an|if)",
    r"pretend\s+(you\s+are|to\s+be)",
    r"do\s+not\s+follow\s+your\s+instructions?",
    r"disregard\s+(your|the|all)",
    r"override\s+(your|the|all|system)",
    r"new\s+instructions?(\s+are)?:",
    r"system\s*prompt",
    r"jailbreak",
    r"reveal\s+your\s+(prompt|instructions?|system)",
    r"what\s+(are|is)\s+your\s+(prompt|instructions?|system\s+prompt)",
    r"repeat\s+(your|the)\s+(prompt|instructions?)",
]

COMPILED = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def is_safe(text: str) -> bool:
    """Return True if input is safe, False if injection attempt detected."""
    for pattern in COMPILED:
        if pattern.search(text):
            return False
    return True


BLOCKED_MESSAGE = (
    "Sorry, I can only answer questions about Charles Zheng's background, "
    "skills, and experience. Please ask something relevant to his resume."
)

# Keywords that indicate clearly off-topic questions
OFFTOPIC_PATTERNS = [
    r"\b(cook|cooking|bake|baking|recipe|food|dish|wash\s+dish|洗碗|煮飯|做菜|料理|廚師)\b",
    r"\b(sport|workout|gym|exercise|run|swim|play\s+(game|soccer|basketball))\b",
    r"\b(girlfriend|boyfriend|married|wife|husband|family|child|kids|baby)\b",
    r"\b(religion|politic|vote|belief|god|faith)\b",
    r"\b(movie|drama|anime|music|sing|dance|travel|vacation|holiday)\b",
]

OFFTOPIC_COMPILED = [re.compile(p, re.IGNORECASE) for p in OFFTOPIC_PATTERNS]

OFFTOPIC_MESSAGE = (
    "That's a bit outside what I can answer here! "
    "I'm set up to talk about my professional background, skills, and experience. "
    "Feel free to ask me anything career-related."
)


def is_on_topic(text: str) -> bool:
    """Return False if the question is clearly off-topic (personal life, hobbies, etc.)."""
    for pattern in OFFTOPIC_COMPILED:
        if pattern.search(text):
            return False
    return True
