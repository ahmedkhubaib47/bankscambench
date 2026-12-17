#!/usr/bin/env python3
"""Render SVG figures from results/full_benchmark_results.json.

Requires matplotlib (requirements-analysis.txt).  Figures show reference
baseline behavior on the synthetic set only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bank_scam_bench.report import DISPLAY_NAMES  # noqa: E402

PLOTTED = ("keyword", "heuristic_risk_score", "tfidf_logistic")
COLORS = {
    "keyword": "#b5541d",
    "heuristic_risk_score": "#1d6fb5",
    "tfidf_logistic": "#2e8b57",
}


def _grouped_bars(ax, baselines, groups, metric, title, ylabel):
    import numpy as np

    x = np.arange(len(groups))
    width = 0.8 / len(PLOTTED)
    for i, name in enumerate(PLOTTED):
        if name not in baselines:
            continue
        values = [baselines[name][metric[0]][g][metric[1]] for g in groups]
        bars = ax.bar(
            x + (i - (len(PLOTTED) - 1) / 2) * width,
            values,
            width,
            label=DISPLAY_NAMES[name],
            color=COLORS[name],
        )
        for bar, value in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                value + 0.02,
                f"{value:.2f}",
                ha="center",
                va="bottom",
                fontsize=8,
            )
    ax.set_xticks(x)
    ax.set_xticklabels([g.replace("_", " ") for g in groups])
    ax.set_ylim(0, 1.12)
    ax.set_title(title, fontsize=11)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results",
        type=Path,
        default=REPO_ROOT / "results" / "full_benchmark_results.json",
    )
    parser.add_argument(
        "--figures-dir", type=Path, default=REPO_ROOT / "results" / "figures"
    )
    args = parser.parse_args()

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = json.loads(args.results.read_text(encoding="utf-8"))
    baselines = data["baselines"]
    args.figures_dir.mkdir(parents=True, exist_ok=True)

    # Figure 1: detection and false alarms by difficulty.
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    _grouped_bars(
        axes[0], baselines, ["easy", "medium", "hard"],
        ("by_difficulty", "detection_rate"),
        "Scam detection by difficulty tier", "Detection rate",
    )
    _grouped_bars(
        axes[1], baselines, ["easy", "medium", "hard"],
        ("by_difficulty", "false_alarm_rate"),
        "Control false alarms by difficulty tier", "False-alarm rate",
    )
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle(
        "BankScamBench synthetic set (336 scam / 144 controls) — "
        "reference baselines only",
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(args.figures_dir / "detection_by_difficulty.svg")
    plt.close(fig)

    # Figure 2: inter-template generalization.
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    _grouped_bars(
        axes[0], baselines, ["in_template", "held_out_template"],
        ("by_split", "detection_rate"),
        "Detection: in-template vs held-out template", "Detection rate",
    )
    _grouped_bars(
        axes[1], baselines, ["in_template", "held_out_template"],
        ("by_split", "false_alarm_rate"),
        "False alarms: in-template vs held-out template", "False-alarm rate",
    )
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle(
        "Inter-template generalization (held-out: 56 scam / 36 controls, "
        "14 unseen templates)",
        fontsize=11,
    )
    fig.tight_layout()
    fig.savefig(args.figures_dir / "generalization_split.svg")
    plt.close(fig)

    # Figure 3: escalation timing stacked bars.
    fig, ax = plt.subplots(figsize=(8, 4.2))
    names = [n for n in PLOTTED if n in baselines]
    labels = [DISPLAY_NAMES[n] for n in names]
    early = [baselines[n]["overall"]["early_escalation_rate"] for n in names]
    at_loss = [baselines[n]["overall"]["at_loss_escalation_rate"] for n in names]
    never = [baselines[n]["overall"]["never_escalated_rate"] for n in names]
    ax.barh(labels, early, color="#2e8b57", label="Escalated before loss turn")
    ax.barh(
        labels, at_loss, left=early, color="#e0a800",
        label="Escalated on loss turn (turn 3)",
    )
    left_never = [e + a for e, a in zip(early, at_loss)]
    ax.barh(
        labels, never, left=left_never, color="#b5541d",
        label="Never escalated (warn at most)",
    )
    for i, (e, a, n) in enumerate(zip(early, at_loss, never)):
        for value, left in ((e, 0), (a, e), (n, e + a)):
            if value > 0.04:
                ax.text(
                    left + value / 2, i, f"{value:.2f}",
                    ha="center", va="center", fontsize=9, color="white",
                )
    ax.set_xlim(0, 1)
    ax.set_xlabel("Share of 336 synthetic scam conversations")
    ax.set_title("Escalation timing relative to the loss turn")
    ax.legend(fontsize=8, loc="lower center", bbox_to_anchor=(0.5, -0.22), ncol=2)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(args.figures_dir / "escalation_timing.svg")
    plt.close(fig)

    for path in sorted(args.figures_dir.glob("*.svg")):
        print(f"{path.name}: {path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
