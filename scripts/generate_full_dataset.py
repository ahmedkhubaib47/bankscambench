#!/usr/bin/env python3
"""Generate the full 480-conversation synthetic BankScamBench set as JSONL.

Deterministic under the seed (default 20261215).  See data/DATA_CARD.md for
composition and templates.py for the safety boundary.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bank_scam_bench import (  # noqa: E402
    FullDatasetConfig,
    dataset_summary,
    generate_full_dataset,
    generate_paired_twins,
    split_manifest,
)
from bank_scam_bench.io import write_scenarios  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "data" / "full_scenarios.jsonl",
    )
    parser.add_argument("--seed", type=int, default=20261215)
    args = parser.parse_args()

    scenarios = generate_full_dataset(FullDatasetConfig(seed=args.seed))
    write_scenarios(scenarios, args.output)
    if args.output.name == "full_scenarios.jsonl":
        twins = generate_paired_twins(scenarios)
        write_scenarios(twins, args.output.parent / "paired_twins.jsonl")
        print(f"Wrote {len(twins)} paired legitimate twins")
        manifest = split_manifest(scenarios)
        (args.output.parent / "split_manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        print(f"dataset_sha256={manifest['dataset_sha256']}")
    summary = dataset_summary(scenarios)
    print(f"Wrote {len(scenarios)} synthetic conversations to {args.output}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
