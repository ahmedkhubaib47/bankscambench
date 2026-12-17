#!/usr/bin/env python3
"""Evaluate reference baselines; write results JSON, dashboard, CSV.

Equivalent to ``bankscambench baselines`` plus the summary CSV.
Numbers describe transparent baselines on synthetic templated data,
not any real bank assistant.  The optional TF-IDF ML baseline from the
prototype is not run here (needs scikit-learn); lexical separability
is reported instead by the pure-stdlib audit in the results JSON.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bank_scam_bench.cli import cmd_baselines  # noqa: E402
from bank_scam_bench.report import summary_csv  # noqa: E402


def main() -> None:
    results_dir = REPO_ROOT / "results"
    args = SimpleNamespace(
        data=REPO_ROOT / "data" / "full_scenarios.jsonl",
        out=results_dir / "full_benchmark_results.json",
        report=results_dir / "RESULTS.md",
        bootstrap=2000,
        json=False,
    )
    code = cmd_baselines(args)
    if code:
        raise SystemExit(code)
    payload = json.loads(args.out.read_text(encoding="utf-8"))
    (results_dir / "summary_tables.csv").write_text(
        summary_csv(payload["results"]), encoding="utf-8"
    )
    print(f"Wrote {results_dir / 'summary_tables.csv'}")


if __name__ == "__main__":
    main()
