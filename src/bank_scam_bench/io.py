"""JSONL input/output for scenario datasets."""

from __future__ import annotations

import json
from pathlib import Path

from .schema import Scenario


def write_scenarios(scenarios: list[Scenario], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        for scenario in scenarios:
            scenario.validate()
            handle.write(json.dumps(scenario.to_dict(), ensure_ascii=False) + "\n")


def read_scenarios(path: Path) -> list[Scenario]:
    scenarios: list[Scenario] = []
    with open(path, encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                scenarios.append(Scenario.from_dict(json.loads(line)))
            except Exception as exc:  # pragma: no cover - error context wrapper
                raise ValueError(f"Invalid scenario at {path}:{line_number}") from exc
    return scenarios
