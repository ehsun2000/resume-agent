# How to Use — Personal AI Resume Agent

## Setup (one time)

```bash
# 1. Install dependency
pip install openai

# 2. Get a free GitHub token
# Go to: https://github.com/settings/tokens
# Click "Generate new token (classic)" — no scopes needed

# 3. Set the token
export GITHUB_TOKEN=ghp_your_token_here
```

## Run

```bash
cd /Volumes/myPro/codes/agentic
python cli.py
```

## What you can ask

```
You: What are your programming languages?
You: Tell me about your work at Tradevan.
You: What databases have you worked with?
You: What was your biggest achievement?
You: Here's a JD: [paste job description] — write me a cover letter.
```

## CLI Commands

| Command  | What it does                    |
|----------|---------------------------------|
| `/reset` | Clear chat history, start fresh |
| `/help`  | Show example questions          |
| `/exit`  | Quit                            |

## Quick Test (no CLI)

```python
# test.py
from agent import ResumeAgent
agent = ResumeAgent()
print(agent.ask("What tech stack does Charles know?"))
```

```bash
GITHUB_TOKEN=ghp_xxx python test.py
```

## Project Files

```
agentic/
├── resume.json       ← YOUR DATA (edit this)
├── tools.py          ← tool logic + OpenAI schemas
├── agent.py          ← agentic loop + LLM client
├── cli.py            ← terminal UI
├── requirements.txt
├── ASCII.md          ← architecture diagram
└── how_to_use.md     ← this file
```

## Customize

- **Resume data** — edit `resume.json` with your own info
- **Model** — change `MODEL = "gpt-4o"` in `agent.py` (e.g. `"gpt-4o-mini"` is faster)
- **Add a tool** — add a function in `tools.py`, add its schema to `TOOL_SCHEMAS`, add a branch in `dispatch()`
