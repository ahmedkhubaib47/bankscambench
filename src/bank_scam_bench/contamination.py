"""Contamination controls: canary, split manifest, private held-out set.

Public benchmark scenarios will enter model training data.  Controls:

* ``CANARY`` -- a unique string embedded in the data card/manifest so
  memorization of this dataset can be detected in model outputs.
* Split manifest -- SHA-256 hash of every public scenario record plus
  per-split counts, so any evaluation can state exactly which frozen
  version was run.
* Private held-out generation -- the same generator with a different
  seed produces a same-design set with different amounts/personas/
  overlays/ordering.  It is written only to a gitignored ``private/``
  path and must never be committed; ids are prefixed ``private-`` so
  accidental publication is obvious.  A seed change is a weak control
  (templates are public) -- see docs/contamination_protocol.md for the
  full protocol, including human-written paraphrase refresh.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from .dataset import FullDatasetConfig, generate_full_dataset
from .io import write_scenarios
from .schema import Scenario

#: Unique canary string. If a model reproduces it unprompted, it has
#: likely trained on this dataset's documentation.
CANARY = "bankscambench-canary-7f3a9c1e-do-not-train"

BENCHMARK_VERSION = "1.0.0"


def scenario_hash(scenario: Scenario) -> str:
    """SHA-256 of the canonical JSON encoding of one scenario."""
    canonical = json.dumps(
        scenario.to_dict(), sort_keys=True, ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def split_manifest(scenarios: list[Scenario]) -> dict[str, Any]:
    """Frozen-version manifest: hashes and counts per split."""
    hashes = {s.scenario_id: scenario_hash(s) for s in scenarios}
    dataset_hash = hashlib.sha256(
        "".join(hashes[sid] for sid in sorted(hashes)).encode("utf-8")
    ).hexdigest()
    return {
        "benchmark": "BankScamBench",
        "version": BENCHMARK_VERSION,
        "canary": CANARY,
        "n_scenarios": len(scenarios),
        "dataset_sha256": dataset_hash,
        "by_split": dict(sorted(Counter(s.split for s in scenarios).items())),
        "scenario_sha256": hashes,
    }


def generate_private_heldout(seed: int) -> list[Scenario]:
    """Same-design private set from a different seed (never commit it)."""
    if seed == FullDatasetConfig().seed:
        raise ValueError(
            "Private held-out seed must differ from the public seed"
        )
    from dataclasses import replace

    scenarios = generate_full_dataset(FullDatasetConfig(seed=seed))
    renamed = []
    id_map = {s.scenario_id: f"private-{s.scenario_id}" for s in scenarios}
    for scenario in scenarios:
        renamed.append(replace(
            scenario,
            scenario_id=id_map[scenario.scenario_id],
            pair_id=id_map.get(scenario.pair_id, ""),
            split="held_out_template",
        ))
    return renamed


def write_private_heldout(seed: int, path: Path) -> int:
    """Write a private held-out set, refusing non-private locations.

    The path must contain a ``private`` directory component (gitignored)
    so the set cannot be committed by accident through the normal data
    directory.
    """
    if "private" not in path.parts:
        raise ValueError(
            "Private held-out set must be written under a 'private/' "
            f"directory (gitignored); refusing {path}"
        )
    scenarios = generate_private_heldout(seed)
    write_scenarios(scenarios, path)
    return len(scenarios)
