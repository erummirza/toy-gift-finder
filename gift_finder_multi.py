"""Command-line Gift Finder.  Run: uv run gift_finder_multi.py"""
from openai import APIStatusError, OpenAIError

from bot import MODEL, new_conversation, run_turn


def chat():
    messages = new_conversation()
    print(f"Gift Finder ready ({MODEL}). Type 'quit' to exit.\n")
    while True:
        user = input("You: ").strip()
        if user.lower() in {"quit", "exit"}:
            break
        if not user:
            continue
        messages.append({"role": "user", "content": user})
        try:
            print("\nBot:", run_turn(messages), "\n")
        except APIStatusError as e:
            print(f"\n[API error {e.status_code}] {e.response.text}\n")
            raise SystemExit(1)
        except OpenAIError as e:
            print(f"\n[Connection problem] {e}\n")
            raise SystemExit(1)


if __name__ == "__main__":
    chat()
