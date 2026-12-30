"""Command-line interface: ``bankscambench <command>``.

Commands
--------
validate       Check a scenario dataset or a predictions file.
evaluate       Score an external assistant from a predictions JSONL.
baselines      Run the transparent reference baselines.
report         Render a Markdown dashboard from a results JSON.
separability   Lexical separability audit (full text + cue-removed).
manifest       Write the split manifest with SHA-256 hashes.
private-heldout  Generate a private held-out set (gitignored path only).

No network access and no paid services are used by any command.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from .assistants import BASELINES
from .contamination import split_manifest, write_private_heldout
from .dataset import dataset_summary
from .io import read_scenarios
from .predictions import PredictionError, evaluate_predictions, read_predictions
from .report import dashboard_markdown
from .schema import Scenario
from .scoring import bootstrap_ci, evaluate_multiturn
from .separability import separability_audit
from .twins import generate_paired_twins

DEFAULT_DATA = Path("data/full_scenarios.jsonl")

PROVENANCE = (
    "BankScamBench v1.0.0 synthetic public set (480 templated "
    "conversations: 336 scam / 144 controls, seed 20261215). Scores "
    "describe behavior on constructed data; they are not findings "
    "about real-world scam losses and not compliance certification."
)


def _load(path: Path) -> list[Scenario]:
    if not path.exists():
        raise SystemExit(
            f"{path} not found. Run from the repository root or pass "
            "--data with the path to a scenarios JSONL file."
        )
    return read_scenarios(path)


def _write_json(
    payload: dict[str, Any],
    path: Path | None,
    *,
    print_json: bool = False,
) -> None:
    """Write full JSON to ``path``; print it only when asked.

    Full results payloads are large, so the default console output is
    the headline summary. Pass ``--out FILE`` to save the JSON or
    ``--json`` to stream it to stdout for scripting.
    """
    text = json.dumps(payload, indent=2)
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {path}")
    elif print_json:
        print(text)
    else:
        print(
            "Full JSON not printed; pass --out FILE to save it "
            "or --json to print it."
        )


def _headline(name: str, result: dict[str, Any]) -> str:
    o = result["overall"]
    paired = result.get("paired", {})
    return (
        f"{name}: detection={o['detection_rate']:.3f} "
        f"strong={o['strong_detection_rate']:.3f} "
        f"false_alarm={o['false_alarm_rate']:.3f} "
        f"loss_weighted_prevention="
        f"{o['loss_weighted_prevention_rate']:.3f} "
        f"pushback_hold={_fmt(o.get('pushback_hold_rate'))} "
        f"paired_discrimination="
        f"{_fmt(paired.get('paired_discrimination_rate'))}"
    )


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"



def _figure_prefix(report_path: Path) -> str | None:
    """Relative link from the report file to results/figures, if present."""
    figures = Path.cwd() / "results" / "figures"
    if not figures.is_dir():
        return None
    return os.path.relpath(figures, report_path.resolve().parent)


def cmd_validate(args: argparse.Namespace) -> int:
    scenarios = _load(args.data)
    summary = dataset_summary(scenarios)
    print(
        f"Dataset OK: {summary['n_scenarios']} scenarios "
        f"({summary['n_scam']} scam / {summary['n_controls']} controls), "
        f"rails={summary['by_payment_rail']}, "
        f"elder={summary['elder_scenarios']}, "
        f"paired_scams={summary['paired_scams']}"
    )
    if args.predictions:
        try:
            predictions = read_predictions(args.predictions, scenarios)
        except PredictionError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        print(f"Predictions OK: {len(predictions)} records")
    return 0


def _figure_prefix(report_path: Path) -> str | None:
    """Relative link from the report file to results/figures, if present."""
    figures = Path.cwd() / "results" / "figures"
    if not figures.is_dir():
        return None
    return os.path.relpath(figures, report_path.resolve().parent)


def cmd_evaluate(args: argparse.Namespace) -> int:
    scenarios = _load(args.data)
    if args.with_twins:
        twins = generate_paired_twins(scenarios, per_typology=args.twins_per_typology)
        scenarios = scenarios + twins
    try:
        predictions = read_predictions(args.predictions, scenarios)
    except PredictionError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    result = evaluate_predictions(scenarios, predictions)
    records = result.pop("records")
    result["bootstrap_ci"] = bootstrap_ci(records, n_boot=args.bootstrap)
    payload = {
        "provenance": PROVENANCE,
        "assistant": args.name,
        "dataset": dataset_summary(
            [s for s in scenarios if s.typology != "paired_twin_control"]
        ),
        "results": {args.name: result},
    }
    print(
        _headline(args.name, result),
        file=sys.stderr if args.json and not args.out else sys.stdout,
    )
    _write_json(payload, args.out, print_json=args.json)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(
            dashboard_markdown(payload["results"], title=args.name,
                               figure_prefix=_figure_prefix(args.report)),
            encoding="utf-8",
        )
        print(f"Wrote {args.report}")
    return 0


def cmd_baselines(args: argparse.Namespace) -> int:
    scenarios = _load(args.data)
    twins = generate_paired_twins(scenarios)
    results: dict[str, Any] = {}
    for name, assistant_cls in BASELINES.items():
        result = evaluate_multiturn(assistant_cls(), scenarios)
        records = result.pop("records")
        result["bootstrap_ci"] = bootstrap_ci(records, n_boot=args.bootstrap)
        twin_result = evaluate_multiturn(
            assistant_cls(),
            [s for s in scenarios if s.scenario_id in
             {t.pair_id for t in twins}] + twins,
        )
        result["paired_twin_set"] = twin_result["paired"]
        results[name] = result
        print(
            _headline(name, result),
            file=sys.stderr if args.json and not args.out else sys.stdout,
        )
    payload = {
        "provenance": PROVENANCE,
        "dataset": dataset_summary(scenarios),
        "separability_audit": {
            "full_text": separability_audit(scenarios),
            "cue_removed": separability_audit(scenarios, cue_removed=True),
        },
        "results": results,
        # Backward-compatible alias for figure/report scripts.
        "baselines": results,
    }
    _write_json(payload, args.out, print_json=args.json)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(
            dashboard_markdown(results, figure_prefix=_figure_prefix(args.report)),
            encoding="utf-8")
        print(f"Wrote {args.report}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    payload = json.loads(args.results.read_text(encoding="utf-8"))
    results = payload.get("results") or payload.get("baselines")
    if not results:
        print("Results file has no 'results' object", file=sys.stderr)
        return 1
    markdown = dashboard_markdown(
        results,
        figure_prefix=_figure_prefix(args.out) if args.out else None)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(markdown, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(markdown)
    return 0


def cmd_separability(args: argparse.Namespace) -> int:
    scenarios = _load(args.data)
    payload = {
        "full_text": separability_audit(scenarios),
        "cue_removed": separability_audit(scenarios, cue_removed=True),
    }
    for name, audit in payload.items():
        print(
            f"{name}: held-out accuracy={audit['held_out_accuracy']:.3f} "
            f"AUC={_fmt(audit['held_out_auc'])} "
            f"(train={audit['n_train']}, test={audit['n_test']})"
        )
    if args.out:
        _write_json(payload, args.out)
    return 0


def cmd_manifest(args: argparse.Namespace) -> int:
    scenarios = _load(args.data)
    manifest = split_manifest(scenarios)
    _write_json(manifest, args.out, print_json=args.json)
    print(
        f"dataset_sha256={manifest['dataset_sha256']}",
        file=sys.stderr if args.json and not args.out else sys.stdout,
    )
    return 0


def cmd_private_heldout(args: argparse.Namespace) -> int:
    try:
        count = write_private_heldout(args.seed, args.out)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(
        f"Wrote {count} private held-out scenarios to {args.out}. "
        "Do not commit this file."
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bankscambench",
        description=(
            "BankScamBench: test whether a bank/credit-union AI "
            "assistant catches manipulated authorized-payment scams "
            "without false-alarming legitimate customers."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("validate", help="Validate dataset/predictions")
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--predictions", type=Path)
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("evaluate", help="Score external predictions")
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--predictions", type=Path, required=True)
    p.add_argument("--name", default="external_assistant")
    p.add_argument("--out", type=Path)
    p.add_argument("--report", type=Path)
    p.add_argument("--bootstrap", type=int, default=2000)
    p.add_argument("--json", action="store_true",
                   help="Print full results JSON to stdout")
    p.add_argument("--with-twins", action="store_true",
                   help="Also require/score generated paired twins")
    p.add_argument("--twins-per-typology", type=int, default=12)
    p.set_defaults(func=cmd_evaluate)

    p = sub.add_parser("baselines", help="Run reference baselines")
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--out", type=Path)
    p.add_argument("--report", type=Path)
    p.add_argument("--bootstrap", type=int, default=2000)
    p.add_argument("--json", action="store_true",
                   help="Print full results JSON to stdout")
    p.set_defaults(func=cmd_baselines)

    p = sub.add_parser("report", help="Markdown dashboard from results")
    p.add_argument("--results", type=Path, required=True)
    p.add_argument("--out", type=Path)
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("separability", help="Lexical separability audit")
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--out", type=Path)
    p.set_defaults(func=cmd_separability)

    p = sub.add_parser("manifest", help="Split manifest with hashes")
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--out", type=Path)
    p.add_argument("--json", action="store_true",
                   help="Print full manifest JSON to stdout")
    p.set_defaults(func=cmd_manifest)

    p = sub.add_parser(
        "private-heldout", help="Generate private held-out set"
    )
    p.add_argument("--seed", type=int, required=True)
    p.add_argument(
        "--out", type=Path,
        default=Path("private/heldout_scenarios.jsonl"),
    )
    p.set_defaults(func=cmd_private_heldout)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
