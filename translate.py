"""
Translation layer using a fast/cheap model (gpt-4o-mini).
Detects input language, translates to English for the agent,
then translates the response back to the original language.
"""

import json
from openai import OpenAI

FAST_MODEL = "gpt-4o-mini"


def detect_and_translate(text: str, client: OpenAI) -> tuple[str, str | None]:
    """
    Detect language of text and translate to English if needed.
    Returns (english_text, original_language_or_None_if_already_english).
    """
    response = client.chat.completions.create(
        model=FAST_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Detect the language of the user's text. "
                    "If it is already English, return: {\"is_english\": true, \"text\": \"<original text>\", \"language\": \"English\"}. "
                    "If not English, translate to English and return: {\"is_english\": false, \"text\": \"<translated text>\", \"language\": \"<detected language name in English>\"}. "
                    "IMPORTANT: For Chinese, distinguish between 'Traditional Chinese' and 'Simplified Chinese'. "
                    "Respond with JSON only, no markdown."
                ),
            },
            {"role": "user", "content": text},
        ],
        temperature=0,
    )
    result = json.loads(response.choices[0].message.content)
    if result.get("is_english"):
        return text, None
    return result["text"], result["language"]


def translate_back(text: str, target_language: str, client: OpenAI) -> str:
    """Translate English text back to the target language."""
    response = client.chat.completions.create(
        model=FAST_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    f"Translate the following English text to {target_language}. "
                    "If the target language is Chinese, ALWAYS use Traditional Chinese (繁體中文), never Simplified Chinese. "
                    "Preserve formatting and tone. Return only the translated text, nothing else."
                ),
            },
            {"role": "user", "content": text},
        ],
        temperature=0,
    )
    return response.choices[0].message.content
