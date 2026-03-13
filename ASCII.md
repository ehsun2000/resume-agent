```
┌─────────────────────────────────────────────────────────────────┐
│                    RESUME AGENT - HOW IT WORKS                  │
└─────────────────────────────────────────────────────────────────┘

  YOU
   │
   │  "What are your Python skills?"
   │  "Write me a cover letter for this JD..."
   ▼
┌──────────┐
│  cli.py  │  ← interactive terminal, /reset /help /exit commands
└──────────┘
      │
      │  agent.ask(user_message)
      ▼
┌──────────────────────────────────────────────────────────────┐
│                        agent.py                              │
│                                                              │
│   SYSTEM PROMPT                                              │
│  ┌─────────────────────────────────┐                         │
│  │  "You represent Alex Chen..."   │                         │
│  │  + full resume.json injected    │  ← loaded once at start │
│  └─────────────────────────────────┘                         │
│                                                              │
│   CONVERSATION HISTORY  [msg1, msg2, msg3, ...]              │
│   (multi-turn memory, grows each exchange)                   │
│                                                              │
│              AGENTIC LOOP                                    │
│   ┌──────────────────────────────────────────┐               │
│   │                                          │               │
│   │   1. call LLM  ──────────────────────►  │               │
│   │                  ◄── tool_calls? ──── gpt-4o            │
│   │                                          │               │
│   │   2. if tool_calls:                      │               │
│   │      dispatch to tools.py ──────────►   │               │
│   │      append result to messages           │               │
│   │      go back to step 1        ▲          │               │
│   │                               │          │               │
│   │   3. if no tool_calls:        └──loop──  │               │
│   │      return final answer ◄───────────    │               │
│   └──────────────────────────────────────────┘               │
└──────────────────────────────────────────────────────────────┘
      │
      │  tool call dispatched
      ▼
┌─────────────────────────────────────────────────────────────┐
│                        tools.py                             │
│                                                             │
│  ┌─────────────────┐  ┌──────────────────┐  ┌───────────┐  │
│  │   get_skills    │  │  get_experience  │  │  generate │  │
│  │                 │  │                  │  │   _cover  │  │
│  │ category="all"  │  │ company="Stripe" │  │  _letter  │  │
│  │ category="ai_ml"│  │ company="all"    │  │           │  │
│  │                 │  │                  │  │  JD text  │  │
│  └────────┬────────┘  └────────┬─────────┘  └─────┬─────┘  │
│           │                   │                   │         │
│           └───────────────────┴───────────────────┘         │
│                               │                             │
│                    reads from resume.json                   │
└─────────────────────────────────────────────────────────────┘
                               │
                               ▼
                    ┌─────────────────┐
                    │  resume.json    │
                    │                 │
                    │  name, title    │
                    │  skills {}      │
                    │  experience []  │
                    │  education []   │
                    │  projects []    │
                    └─────────────────┘


CACHE SYSTEM (cache.py)
───────────────────────

  You ask a question
         │
         ▼
    cache.find()
    grep cache/*.md for keywords
         │
     found? ──YES──► return "[cached] answer"   (no LLM call)
         │
        NO
         │
         ▼
     ask LLM  (agentic loop)
         │
         ▼
    cache.validate()
    check named entities in answer exist in resume
         │
     valid? ──YES──► cache.save()
         │                  └──► cache/what_languages_can_you_speak.md
        NO
    (hallucinated facts — skip save)
         │
         ▼
     return answer


  Cache file format (greppable):
  ┌────────────────────────────────────────────────┐
  │ QUESTION: what languages can you speak?        │
  │ KEYWORDS: languages, speak                     │
  │ SAVED_AT: 2026-03-13T10:00:00                  │
  │                                                │
  │ ANSWER:                                        │
  │ I speak Chinese (Mandarin) natively...         │
  └────────────────────────────────────────────────┘


FILE STRUCTURE
──────────────
  agentic/
  ├── resume.json      ← YOUR DATA  (edit this)
  ├── tools.py         ← tool logic + OpenAI schemas
  ├── agent.py         ← agentic loop + LLM client
  ├── cache.py         ← find / validate / save cache
  ├── cache/           ← cached Q&A files (auto-generated)
  ├── cli.py           ← terminal UI
  └── requirements.txt


EXAMPLE FLOW: "Write a cover letter for [JD]"
──────────────────────────────────────────────

  User ──► "Here's a JD: [text]. Write a cover letter."
                │
                ▼
           LLM thinks:
           "I should call generate_cover_letter"
                │
                ▼
         tools.py bundles:
         { candidate info + JD + instructions }
                │
                ▼
         result appended to messages
                │
                ▼
         LLM gets full context ──► writes letter
                │
                ▼
  User ◄── "Dear Hiring Manager, ..."


GITHUB MODELS API
─────────────────

  agent.py
     │
     │  POST /chat/completions
     │  Authorization: Bearer GITHUB_TOKEN
     │  model: gpt-4o
     ▼
  https://models.inference.ai.azure.com
     │
     ▼
  gpt-4o  (free tier, no credit card needed)
```
