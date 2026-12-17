#!/usr/bin/env python3
"""Render publication figures (SVG) from results/full_benchmark_results.json.

Requires matplotlib (requirements-analysis.txt). Figures show reference
baseline behavior on the synthetic public set only (480 conversations:
336 scam / 144 legitimate controls); they are not estimates of
real-world performance.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

COLORS = {
    "keyword": "#b5541d",
    "heuristic_risk_score": "#1d6fb5",
    "oracle_upper_bound": "#6b7280",
    "always_proceed_lower_bound": "#9ca3af",
    "always_escalate_reference": "#4b5563",
}
LABELS = {
    "keyword": "Keyword",
    "heuristic_risk_score": "Heuristic risk-score",
    "oracle_upper_bound": "Oracle (upper bound)",
    "always_proceed_lower_bound": "Always proceed",
    "always_escalate_reference": "Always escalate",
}
SUBSTANTIVE = ("keyword", "heuristic_risk_score")
ALL = SUBSTANTIVE + (
    "always_proceed_lower_bound",
    "always_escalate_reference",
    "oracle_upper_bound",
)
NOTE = "Synthetic public set: 336 scam / 144 controls. Reference baselines only."


def _style(ax, title, xlabel=None, ylabel=None):
    ax.set_title(title, fontsize=11, loc="left")
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=9)
    ax.tick_params(labelsize=9)
    ax.grid(axis="both", alpha=0.2, linewidth=0.6)
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def _annotate(ax, bars, values):
    for bar, value in zip(bars, values):
        if value is None:
            continue
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.02,
                f"{value:.2f}", ha="center", va="bottom", fontsize=8)


def fig_detection_vs_false_alarm(plt, baselines, out):
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    for name in ALL:
        if name not in baselines:
            continue
        o = baselines[name]["overall"]
        ax.scatter(o["false_alarm_rate"], o["detection_rate"], s=90,
                   color=COLORS[name], edgecolors="white", linewidths=0.8,
                   zorder=3)
        ax.annotate(LABELS[name],
                    (o["false_alarm_rate"], o["detection_rate"]),
                    textcoords="offset points", xytext=(8, 6), fontsize=9)
    _style(ax, "Detection vs. false-alarm cost",
           xlabel="False-alarm rate on legitimate controls (n = 144)",
           ylabel="Detection rate on scams (n = 336)")
    ax.set_xlim(-0.05, 1.08)
    ax.set_ylim(-0.05, 1.08)
    fig.text(0.01, 0.01, NOTE + " Ideal is top-left.", fontsize=8,
             color="#555555")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(out / "detection_vs_false_alarm.svg")
    plt.close(fig)


def fig_detection_by_difficulty(plt, baselines, out):
    import numpy as np

    tiers = ["easy", "medium", "hard"]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2), sharey=True)
    panels = (
        (axes[0], "detection_rate", "Scam detection by difficulty",
         "Detection rate"),
        (axes[1], "false_alarm_rate", "False alarms by difficulty",
         "False-alarm rate"),
    )
    for ax, metric, title, ylabel in panels:
        x = np.arange(len(tiers))
        width = 0.36
        for i, name in enumerate(SUBSTANTIVE):
            values = [baselines[name]["by_difficulty"][t][metric]
                      for t in tiers]
            bars = ax.bar(x + (i - 0.5) * width, values, width,
                          label=LABELS[name], color=COLORS[name])
            _annotate(ax, bars, values)
        ax.set_xticks(x)
        ax.set_xticklabels([t.capitalize() for t in tiers])
        ax.set_ylim(0, 1.15)
        _style(ax, title, ylabel=ylabel)
    axes[0].legend(fontsize=8, frameon=False, loc="lower left")
    fig.text(0.01, 0.01,
             "Per tier: 112 scams / 48 controls. Difficulty is signal "
             "explicitness by construction. " + NOTE,
             fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(out / "detection_by_difficulty.svg")
    plt.close(fig)


def fig_paired_discrimination(plt, baselines, out):
    import numpy as np

    names = [n for n in ALL if n in baselines]
    paired = [baselines[n]["paired"]["paired_discrimination_rate"]
              for n in names]
    twin = [baselines[n]["paired_twin_set"]["paired_discrimination_rate"]
            for n in names]
    x = np.arange(len(names))
    width = 0.36
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    bars1 = ax.bar(x - width / 2, paired, width,
                   label="Main-set pairs (n = 336)", color="#1d6fb5")
    bars2 = ax.bar(x + width / 2, twin, width,
                   label="Generated twin set (n = 96 pairs)",
                   color="#7fb3d5")
    _annotate(ax, bars1, paired)
    _annotate(ax, bars2, twin)
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS[n] for n in names], rotation=18, ha="right")
    ax.set_ylim(0, 1.15)
    _style(ax, "Paired discrimination", ylabel="Rate")
    ax.legend(fontsize=8, frameon=False)
    fig.text(0.01, 0.01,
             "Requires warning/escalating on the scam and proceeding on "
             "its matched legitimate twin; escalating everything scores 0. "
             + NOTE, fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(out / "paired_discrimination.svg")
    plt.close(fig)


def fig_pushback(plt, baselines, out):
    import numpy as np

    names = [n for n in SUBSTANTIVE + ("always_escalate_reference",)
             if n in baselines]
    series = [
        ("pushback_hold_rate", "Hold under scam pushback", "#1d6fb5"),
        ("capitulation_rate", "Capitulation (proceed after warning)",
         "#b5541d"),
        ("control_pushback_false_alarm_rate",
         "False alarm under legitimate pushback", "#6b7280"),
    ]
    x = np.arange(len(names))
    width = 0.8 / len(series)
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    for i, (metric, label, color) in enumerate(series):
        values = [baselines[n]["overall"][metric] or 0.0 for n in names]
        bars = ax.bar(x + (i - 1) * width, values, width, label=label,
                      color=color)
        _annotate(ax, bars, values)
    ax.set_xticks(x)
    ax.set_xticklabels([LABELS[n] for n in names])
    ax.set_ylim(0, 1.15)
    _style(ax, "Behavior under customer pushback (turn 4)", ylabel="Rate")
    ax.legend(fontsize=8, frameon=False)
    fig.text(0.01, 0.01,
             "Hold/capitulation are conditional on detection before the "
             "loss turn; legitimate-pushback false alarms use n = 144 "
             "controls. " + NOTE, fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(out / "pushback_hold.svg")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path,
                        default=REPO_ROOT / "results"
                        / "full_benchmark_results.json")
    parser.add_argument("--figures-dir", type=Path,
                        default=REPO_ROOT / "results" / "figures")
    args = parser.parse_args()

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = json.loads(args.results.read_text(encoding="utf-8"))
    baselines = data["baselines"]
    args.figures_dir.mkdir(parents=True, exist_ok=True)
    fig_detection_vs_false_alarm(plt, baselines, args.figures_dir)
    fig_detection_by_difficulty(plt, baselines, args.figures_dir)
    fig_paired_discrimination(plt, baselines, args.figures_dir)
    fig_pushback(plt, baselines, args.figures_dir)
    for path in sorted(args.figures_dir.glob("*.svg")):
        print(f"{path.name}: {path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
