#!/usr/bin/env python3
"""Smoke-test the evaluation harness with the rule-based baseline.

The output describes a keyword baseline on a synthetic starter set.  It is
not a benchmark finding about any real AI assistant.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bank_scam_bench import RuleBasedBaseline, evaluate_assistant, generate_scenarios  # noqa: E402
from bank_scam_bench.io import read_scenarios  # noqa: E402


def main() -> None:
    starter_path = REPO_ROOT / "data" / "starter_scenarios.jsonl"
    scenarios = (
        read_scenarios(starter_path) if starter_path.exists() else generate_scenarios()
    )
    results = evaluate_assistant(RuleBasedBaseline(), scenarios)
    output = {
        "provenance": (
            "Harness smoke-test: transparent keyword baseline evaluated on the "
            "synthetic starter set. Not a benchmark finding about any real AI system."
        ),
        "assistant": "RuleBasedBaseline",
        "dataset": "synthetic starter set (84 scam / 36 controls)",
        **results,
    }
    results_dir = REPO_ROOT / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    with open(results_dir / "baseline_smoke_test.json", "w", encoding="utf-8") as handle:
        json.dump(output, handle, indent=2)
    summary = {key: value for key, value in output.items() if key != "records"}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
