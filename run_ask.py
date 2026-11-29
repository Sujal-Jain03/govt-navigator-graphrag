"""Ask the Govt Navigator one question and print the cited answer.

Usage:
    python run_ask.py "What is the age limit for IBPS PO?"

No server needed: this calls the service layer in-process (the same path
the cloud UI uses). Needs at least one free LLM key in .env
(GROQ_API_KEY, ZHIPU_API_KEY, or NVIDIA_API_KEY) — see .env.example.

Exit codes: 0 answered (or abstained, with a clear note), 2 the question
was blocked by guardrails, 3 no LLM key is configured.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import config as app_config
from app.api.service import ask_question


def _keys_configured():
    present = []
    for name in ("GROQ_API_KEY", "ZHIPU_API_KEY", "NVIDIA_API_KEY"):
        if getattr(app_config, name, ""):
            present.append(name)
    return present


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Ask the Govt Navigator one question; print the cited answer.")
    parser.add_argument("question", help="the question to ask, in quotes")
    args = parser.parse_args(argv)

    keys = _keys_configured()
    if not keys:
        print("No LLM key configured. Put at least one free key in .env "
              "(see .env.example): GROQ_API_KEY, ZHIPU_API_KEY, or "
              "NVIDIA_API_KEY. All three are free, no card needed.",
              file=sys.stderr)
        return 3

    try:
        result = ask_question(args.question)
    except ValueError as exc:
        print(f"Blocked: {exc}", file=sys.stderr)
        return 2

    print(result["answer"])
    if result["abstained"]:
        print("\n(Abstained: the documents do not contain this answer.)")
    else:
        n_evidence = len(result.get("evidence") or [])
        print(f"\n[model: {result['model']} | evidence items: {n_evidence} | "
              f"citations valid: {result['citations_valid']}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
