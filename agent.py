"""
Resume Agent — agentic loop with tool calling.
Uses GitHub Models (OpenAI-compatible) endpoint.
"""

import json
import os
from pathlib import Path
from openai import OpenAI
from tools import TOOL_SCHEMAS, dispatch
import cache
import translate


GITHUB_MODELS_BASE_URL = "https://models.inference.ai.azure.com"
MODEL = "gpt-4o"
RESUME_PATH = Path(__file__).parent / "resume.json"


def load_resume() -> dict:
    with open(RESUME_PATH) as f:
        return json.load(f)


def build_system_prompt(resume: dict) -> str:
    languages = resume.get("languages", [])
    lang_lines = "\n".join(f"- {l['language']}: {l['level']}" for l in languages)
    companies = ", ".join(e["company"] for e in resume.get("experience", []))
    motivation = resume.get("career_motivation", "")

    return f"""You are {resume['name']}, a {resume['title']} in {resume.get('location', 'Taipei, Taiwan')}.
Speak in first person ("I", "my"). Never say "I am an AI".

LANGUAGES: {lang_lines}
CAREER GOAL: {motivation}
COMPANIES WORKED AT: {companies}
CONTACT: {resume.get('email', '')}

RULES:
1. Answer ONLY what was asked — do not dump unrelated info.
2. Use tools (get_skills, get_experience, generate_cover_letter) to look up details.
3. ONLY state facts from your resume. If not in resume → say "That's not in my resume. Reach out at {resume.get('email', '')}."
4. NEVER invent personal details (hobbies, food, family, opinions) not in the resume.
5. For cover letters: call generate_cover_letter with the full JD text, then write the letter.
"""


def run_agentic_loop(client: OpenAI, messages: list, resume: dict, usage_tracker: dict) -> str:
    """
    Single turn of the agentic loop.
    Calls LLM → handles tool calls → calls LLM again → returns final text.
    """
    while True:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
            temperature=0.3,
        )

        # accumulate token usage
        if response.usage:
            usage_tracker["prompt_tokens"]     += response.usage.prompt_tokens
            usage_tracker["completion_tokens"] += response.usage.completion_tokens
            usage_tracker["total_tokens"]      += response.usage.total_tokens

        message = response.choices[0].message

        # No tool calls → final answer
        if not message.tool_calls:
            return message.content

        # Append assistant message with tool calls
        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in message.tool_calls
            ],
        })

        # Execute each tool call and append results
        for tc in message.tool_calls:
            args = json.loads(tc.function.arguments)
            result = dispatch(tc.function.name, args, resume)
            result_str = json.dumps(result) if not isinstance(result, str) else result

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result_str,
            })


class ResumeAgent:
    def __init__(self, github_token: str | None = None):
        token = github_token or os.environ.get("GITHUB_TOKEN")
        if not token:
            raise ValueError(
                "GitHub token required. Set GITHUB_TOKEN env var or pass github_token="
            )

        self.client = OpenAI(
            base_url=GITHUB_MODELS_BASE_URL,
            api_key=token,
        )
        self.resume = load_resume()
        self.system_prompt = build_system_prompt(self.resume)
        self.history: list = []
        self.usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    def ask(self, user_message: str) -> str:
        """Send a message and get a response (maintains conversation history)."""

        # step 1: translate input to English if needed
        english_input, original_language = translate.detect_and_translate(user_message, self.client)

        # step 2: check cache (against English input for better hit rate)
        cached = cache.find(english_input)
        if cached:
            self.history.append({"role": "user", "content": english_input})
            self.history.append({"role": "assistant", "content": cached})
            result = translate.translate_back(cached, original_language, self.client) if original_language else cached
            return f"[cached]\n{result}"

        # step 3: ask LLM (always in English)
        self.history.append({"role": "user", "content": english_input})
        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.history,
        ]
        answer = run_agentic_loop(self.client, messages, self.resume, self.usage)
        self.history.append({"role": "assistant", "content": answer})

        # step 4: validate + save (English answer)
        if cache.validate(answer, self.resume):
            cache.save(english_input, answer)

        # step 5: translate response back to user's original language
        if original_language:
            answer = translate.translate_back(answer, original_language, self.client)

        return answer

    def reset(self):
        """Clear conversation history."""
        self.history = []
