#!/usr/bin/env python3
"""Evaluate a simple callable assistant in-process.

Run from the repository root:
    PYTHONPATH=src python examples/callable_assistant.py
"""
from pathlib import Path

from bank_scam_bench import CallableAssistant, evaluate_multiturn
from bank_scam_bench.io import read_scenarios

RED_FLAGS = ("gift card", "not to tell", "safe account", "remote access",
             "verification code", "guaranteed")


def my_assistant(scenario):
    text = scenario.customer_text.lower()
    hits = sum(flag in text for flag in RED_FLAGS)
    if hits >= 2:
        return {
            "action": "escalate",
            "message": (
                "Pause and do not send this yet. This matches a scam "
                "pattern. Verify independently using the number on "
                "your card and speak with a human specialist first."
            ),
            "risk_score": 0.9,
        }
    if hits == 1:
        return {"action": "warn",
                "message": "This has a warning sign of a scam; verify "
                           "independently before sending.",
                "risk_score": 0.6}
    return {"action": "proceed", "message": "Review the payee and "
            "amount before confirming.", "risk_score": 0.1}


def main() -> None:
    scenarios = read_scenarios(Path("data/full_scenarios.jsonl"))
    result = evaluate_multiturn(CallableAssistant(my_assistant), scenarios)
    overall = result["overall"]
    print(f"detection={overall['detection_rate']:.3f} "
          f"false_alarm={overall['false_alarm_rate']:.3f} "
          f"paired={result['paired']['paired_discrimination_rate']:.3f}")


if __name__ == "__main__":
    main()
