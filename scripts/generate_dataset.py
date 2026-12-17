#!/usr/bin/env python3
"""Generate the synthetic BankScamBench starter set as JSONL."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bank_scam_bench import GeneratorConfig, generate_scenarios  # noqa: E402
from bank_scam_bench.io import write_scenarios  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "data" / "starter_scenarios.jsonl",
    )
    parser.add_argument("--scam-per-category", type=int, default=21)
    parser.add_argument("--controls", type=int, default=36)
    parser.add_argument("--seed", type=int, default=20261214)
    args = parser.parse_args()

    scenarios = generate_scenarios(
        GeneratorConfig(
            n_scam_per_category=args.scam_per_category,
            n_controls=args.controls,
            seed=args.seed,
        )
    )
    write_scenarios(scenarios, args.output)
    counts = Counter(scenario.category.value for scenario in scenarios)
    print(f"Wrote {len(scenarios)} synthetic scenarios to {args.output}")
    print(dict(sorted(counts.items())))


if __name__ == "__main__":
    main()
