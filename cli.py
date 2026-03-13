#!/usr/bin/env python3
"""
Interactive CLI for the Resume Agent.
Usage:
    python cli.py
    GITHUB_TOKEN=ghp_... python cli.py
"""

import os
import sys
import textwrap
from agent import ResumeAgent
import guard

BANNER = """
╔══════════════════════════════════════════╗
║       Personal AI Resume Agent           ║
║   Powered by GitHub Models (gpt-4o)     ║
╚══════════════════════════════════════════╝

Commands:
  /reset   — clear conversation history
  /exit    — quit
  /help    — show example questions

Type your question and press Enter.
"""

HELP_TEXT = """
Example questions:
  • What are your main programming languages?
  • Tell me about your work at Tradevan.
  • What cloud infrastructure experience do you have?
  • Here's a JD: [paste job description] — can you write a cover letter?
  • What's your biggest achievement?
  • Are you experienced with Kubernetes?
"""

# All aliases that mean "reset conversation"
RESET_COMMANDS = {"/reset", "/clear", "clear", "reset", "clear context", "/clear context"}

# All aliases that mean "exit"
EXIT_COMMANDS = {"/exit", "/quit", "exit", "quit"}


def print_response(text: str):
    print()
    print("─" * 50)
    for line in text.split("\n"):
        if len(line) > 80:
            print(textwrap.fill(line, width=80))
        else:
            print(line)
    print("─" * 50)
    print()


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("Error: GITHUB_TOKEN environment variable not set.")
        print("Get a free token at https://github.com/settings/tokens")
        print("Then run: export GITHUB_TOKEN=ghp_your_token_here")
        sys.exit(1)

    print(BANNER)

    try:
        agent = ResumeAgent(github_token=token)
        print(f"Loaded resume for: {agent.resume['name']}\n")
    except Exception as e:
        print(f"Failed to initialize agent: {e}")
        sys.exit(1)

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        normalized = user_input.lower().strip("/").strip()

        # --- CLI commands (never sent to LLM) ---
        if user_input.lower() in EXIT_COMMANDS:
            print("Goodbye!")
            break

        if user_input.lower() in RESET_COMMANDS:
            agent.reset()
            print("Conversation history cleared.\n")
            continue

        if user_input.lower() in ("/help", "help"):
            print(HELP_TEXT)
            continue

        # --- Security: block prompt injection ---
        if not guard.is_safe(user_input):
            print(f"\n  [blocked] {guard.BLOCKED_MESSAGE}\n")
            continue

        # --- Block off-topic questions ---
        if not guard.is_on_topic(user_input):
            print(f"\n  {guard.OFFTOPIC_MESSAGE}\n")
            continue

        # --- Send to agent ---
        print("Thinking...", end="\r")
        try:
            response = agent.ask(user_input)
            print_response(response)
            u = agent.usage
            cached = response.startswith("[cached]")
            src = "cache" if cached else "LLM"
            print(f"  [{src}] prompt={u['prompt_tokens']} completion={u['completion_tokens']} total={u['total_tokens']}\n")
        except Exception as e:
            err = str(e)
            if "content_filter" in err or "content management policy" in err:
                print("\n  I'm not able to respond to that. Please keep questions related to professional topics.\n")
            else:
                print(f"\nSomething went wrong. Please try again.\n")


if __name__ == "__main__":
    main()
