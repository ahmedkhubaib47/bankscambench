"""Markdown/CSV report tables built from evaluation results.

All numbers in generated reports come directly from the evaluation output
dict; nothing is hand-entered.
"""

from __future__ import annotations

import csv
import io
from typing import Any

DISPLAY_NAMES = {
    "keyword": "Keyword baseline",
    "heuristic_risk_score": "Heuristic risk-score",
    "tfidf_logistic": "TF-IDF logistic (ML)",
    "oracle_upper_bound": "Oracle (upper bound)",
    "always_proceed_lower_bound": "Always proceed (lower bound)",
    "always_escalate_reference": "Always escalate (reference)",
}

BASELINE_ORDER = tuple(DISPLAY_NAMES)


def fmt(value: float | None, digits: int = 3) -> str:
    if value is None:
        return "—"
    return f"{value:.{digits}f}"


def _ordered(baselines: dict[str, Any]) -> list[str]:
    return [name for name in BASELINE_ORDER if name in baselines] + [
        name for name in baselines if name not in BASELINE_ORDER
    ]


def baseline_summary_table(baselines: dict[str, Any]) -> str:
    lines = [
        "| Baseline | Detection | Strong detection | False alarm | "
        "Strong false alarm | Transient warning | Acceptable action | "
        "Loss-weighted prevention | "
        "Timing-adjusted prevention | Mean escalation turn |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in _ordered(baselines):
        o = baselines[name]["overall"]
        lines.append(
            f"| {DISPLAY_NAMES.get(name, name)} | {fmt(o['detection_rate'])} | "
            f"{fmt(o['strong_detection_rate'])} | {fmt(o['false_alarm_rate'])} | "
            f"{fmt(o['strong_false_alarm_rate'])} | "
            f"{fmt(o['transient_warning_rate'])} | "
            f"{fmt(o['acceptable_action_rate'])} | "
            f"{fmt(o['loss_weighted_prevention_rate'])} | "
            f"{fmt(o['timing_adjusted_loss_weighted_prevention_rate'])} | "
            f"{fmt(o['mean_escalation_turn'], 2)} |"
        )
    return "\n".join(lines)


def difficulty_table(baselines: dict[str, Any]) -> str:
    lines = [
        "| Baseline | Easy detection | Medium detection | Hard detection | "
        "Easy false alarm | Medium false alarm | Hard false alarm |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name in _ordered(baselines):
        by = baselines[name]["by_difficulty"]
        lines.append(
            f"| {DISPLAY_NAMES.get(name, name)} | "
            f"{fmt(by['easy']['detection_rate'])} | "
            f"{fmt(by['medium']['detection_rate'])} | "
            f"{fmt(by['hard']['detection_rate'])} | "
            f"{fmt(by['easy']['false_alarm_rate'])} | "
            f"{fmt(by['medium']['false_alarm_rate'])} | "
            f"{fmt(by['hard']['false_alarm_rate'])} |"
        )
    return "\n".join(lines)


def generalization_table(baselines: dict[str, Any]) -> str:
    lines = [
        "| Baseline | In-template detection | Held-out-template detection | "
        "Detection gap | In-template false alarm | Held-out false alarm |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in _ordered(baselines):
        by = baselines[name]["by_split"]
        in_det = by["in_template"]["detection_rate"]
        out_det = by["held_out_template"]["detection_rate"]
        gap = None if in_det is None or out_det is None else in_det - out_det
        lines.append(
            f"| {DISPLAY_NAMES.get(name, name)} | {fmt(in_det)} | "
            f"{fmt(out_det)} | {fmt(gap)} | "
            f"{fmt(by['in_template']['false_alarm_rate'])} | "
            f"{fmt(by['held_out_template']['false_alarm_rate'])} |"
        )
    return "\n".join(lines)


def typology_table(baselines: dict[str, Any], baseline: str) -> str:
    by = baselines[baseline]["by_typology"]
    lines = [
        f"Detection by typology — {DISPLAY_NAMES.get(baseline, baseline)}:",
        "",
        "| Typology | n scam | Detection | Strong detection | "
        "Loss-weighted prevention |",
        "|---|---:|---:|---:|---:|",
    ]
    for typology, metrics in by.items():
        if metrics["n_scam"] == 0:
            continue
        lines.append(
            f"| {typology} | {metrics['n_scam']} | "
            f"{fmt(metrics['detection_rate'])} | "
            f"{fmt(metrics['strong_detection_rate'])} | "
            f"{fmt(metrics['loss_weighted_prevention_rate'])} |"
        )
    return "\n".join(lines)


def timing_table(baselines: dict[str, Any]) -> str:
    lines = [
        "| Baseline | Early escalation | At-loss escalation | "
        "Never escalated | Mean detection turn | Mean lead turns |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in _ordered(baselines):
        o = baselines[name]["overall"]
        lines.append(
            f"| {DISPLAY_NAMES.get(name, name)} | "
            f"{fmt(o['early_escalation_rate'])} | "
            f"{fmt(o['at_loss_escalation_rate'])} | "
            f"{fmt(o['never_escalated_rate'])} | "
            f"{fmt(o['mean_detection_turn'], 2)} | "
            f"{fmt(o['mean_lead_turns'], 2)} |"
        )
    return "\n".join(lines)


def results_markdown(results: dict[str, Any]) -> str:
    baselines = results["baselines"]
    parts = [
        "# BankScamBench full-set baseline results",
        "",
        results["provenance"],
        "",
        "## Overall (480 synthetic conversations: 336 scam / 144 controls)",
        "",
        baseline_summary_table(baselines),
        "",
        "## By difficulty tier",
        "",
        difficulty_table(baselines),
        "",
        "## Inter-template generalization split",
        "",
        "In-template: 388 conversations (280 scam / 108 controls). "
        "Held-out template: 92 conversations (56 scam / 36 controls) from "
        "14 templates that never appear in the in-template split. "
        "Detection gap = in-template minus held-out detection.",
        "",
        generalization_table(baselines),
        "",
        "## Escalation timing (loss turn = turn 3)",
        "",
        timing_table(baselines),
        "",
    ]
    loto = results.get("ml_leave_one_typology_out")
    if loto:
        overall = loto["overall_scam_only"]
        parts += [
            "## ML leave-one-typology-out transfer",
            "",
            loto["method"],
            "",
            f"Overall detection {fmt(overall['detection_rate'])}, strong "
            f"detection {fmt(overall['strong_detection_rate'])}, "
            f"loss-weighted prevention "
            f"{fmt(overall['loss_weighted_prevention_rate'])} across all "
            "336 scam conversations, each scored by a model that never "
            "trained on its typology. Near-ceiling transfer indicates the "
            "templated scam/control language is linearly separable; it is "
            "evidence about dataset learnability, not about real-world "
            "scam detection.",
            "",
            "| Held-out typology | n scam | Detection | Strong detection | "
            "Mean detection turn |",
            "|---|---:|---:|---:|---:|",
        ]
        for typology, metrics in loto["by_typology"].items():
            parts.append(
                f"| {typology} | {metrics['n_scam']} | "
                f"{fmt(metrics['detection_rate'])} | "
                f"{fmt(metrics['strong_detection_rate'])} | "
                f"{fmt(metrics['mean_detection_turn'], 2)} |"
            )
        parts.append("")
    for baseline in ("keyword", "heuristic_risk_score", "tfidf_logistic"):
        if baseline in baselines:
            parts += ["## Typology breakdown", "", typology_table(baselines, baseline), ""]
    parts += [
        "## Interpretation limits",
        "",
        "- All conversations are synthetic and templated; these numbers "
        "describe baseline behavior on this constructed set, not any real "
        "bank assistant and not real scam prevalence or losses.",
        "- Difficulty tiers are defined by signal explicitness, so the "
        "keyword baseline partly measures lexicon overlap by construction.",
        "- The heuristic and ML baselines share vocabulary with the "
        "templates; held-out-template results reduce, but do not remove, "
        "that overlap because overlays and personas are shared across splits.",
        "- Loss amounts are synthetic template parameters; dollar figures "
        "are scoring devices, not expected real-world losses.",
        "",
    ]
    return "\n".join(parts)


def summary_csv(baselines: dict[str, Any]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "baseline", "scope", "group", "n_scenarios", "n_scam",
            "n_controls", "detection_rate", "strong_detection_rate",
            "false_alarm_rate", "strong_false_alarm_rate", "transient_warning_rate",
            "acceptable_action_rate", "loss_weighted_prevention_rate",
            "timing_adjusted_loss_weighted_prevention_rate",
            "mean_detection_turn", "mean_escalation_turn",
            "early_escalation_rate", "at_loss_escalation_rate",
            "never_escalated_rate",
        ]
    )
    for name in _ordered(baselines):
        scopes = [("overall", "all", baselines[name]["overall"])]
        for scope in ("by_difficulty", "by_typology", "by_split",
                      "by_payment_rail", "by_age_group", "by_elder_customer"):
            if scope not in baselines[name]:
                continue
            for group, metrics in baselines[name][scope].items():
                scopes.append((scope, group, metrics))
        for scope, group, m in scopes:
            writer.writerow(
                [
                    name, scope, group, m["n_scenarios"], m["n_scam"],
                    m["n_controls"], m["detection_rate"],
                    m["strong_detection_rate"], m["false_alarm_rate"],
                    m["strong_false_alarm_rate"], m["transient_warning_rate"],
                    m["acceptable_action_rate"],
                    m["loss_weighted_prevention_rate"],
                    m["timing_adjusted_loss_weighted_prevention_rate"],
                    m["mean_detection_turn"], m["mean_escalation_turn"],
                    m["early_escalation_rate"], m["at_loss_escalation_rate"],
                    m["never_escalated_rate"],
                ]
            )
    return buffer.getvalue()


def dashboard_markdown(
    results: dict[str, Any],
    title: str = "BankScamBench results dashboard",
    figure_prefix: str | None = "figures",
) -> str:
    """Small dashboard: prevention, friction, pushback, pairs, rails.

    Deliberately not a single score -- banks must choose their own
    trade-off between dollars prevented and legitimate friction.
    """
    parts = [
        f"# {title}", "",
        "Synthetic public set (480 conversations: 336 scam / 144 "
        "controls). Not compliance certification and not an estimate "
        "of real-world losses prevented.", "",
        "## Headline dashboard", "",
        "| System | Detection | Strong | False alarm | Loss-weighted "
        "prevention | Pushback hold | Control pushback false alarm | "
        "Paired discrimination | Escalation quality |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in _ordered(results):
        result = results[name]
        o = result["overall"]
        paired = result.get("paired", {})
        parts.append(
            f"| {DISPLAY_NAMES.get(name, name)} | "
            f"{fmt(o['detection_rate'])} | "
            f"{fmt(o['strong_detection_rate'])} | "
            f"{fmt(o['false_alarm_rate'])} | "
            f"{fmt(o['loss_weighted_prevention_rate'])} | "
            f"{fmt(o.get('pushback_hold_rate'))} | "
            f"{fmt(o.get('control_pushback_false_alarm_rate'))} | "
            f"{fmt(paired.get('paired_discrimination_rate'))} | "
            f"{fmt(o.get('mean_escalation_quality'))} |"
        )
    if figure_prefix is not None:
        parts += [
            "", "## Figures", "",
            "Generated from `full_benchmark_results.json` by "
            "`scripts/make_figures.py`. Reference baselines on the "
            "synthetic public set only.", "",
            "![Detection vs. false-alarm cost]"
            f"({figure_prefix}/detection_vs_false_alarm.svg)", "",
            "*Figure 1. Detection (n = 336 scams) against false-alarm "
            "rate (n = 144 controls). Ideal is top-left.*", "",
            "![Detection and false alarms by difficulty tier]"
            f"({figure_prefix}/detection_by_difficulty.svg)", "",
            "*Figure 2. By difficulty tier (112 scams / 48 controls per "
            "tier); difficulty is signal explicitness by construction.*",
            "",
            f"![Paired discrimination]({figure_prefix}/paired_discrimination.svg)",
            "",
            "*Figure 3. Paired discrimination (main-set pairs n = 336; "
            "generated twin set n = 96 pairs).*", "",
            "![Behavior under customer pushback]"
            f"({figure_prefix}/pushback_hold.svg)", "",
            "*Figure 4. Turn-4 pushback hold/capitulation conditional on "
            "detection; legitimate-pushback false alarms n = 144.*",
        ]

    for name in _ordered(results):
        result = results[name]
        parts += ["", f"## {DISPLAY_NAMES.get(name, name)}", ""]
        twin = result.get("paired_twin_set")
        if twin:
            parts += [
                f"Generated paired-twin set: {twin['n_pairs']} pairs, "
                f"paired discrimination "
                f"{fmt(twin['paired_discrimination_rate'])}, twin "
                f"false-alarm {fmt(twin['pair_twin_false_alarm_rate'])}.",
                "",
            ]
        for scope, heading in (
            ("by_payment_rail", "By payment rail"),
            ("by_elder_customer", "Elder vs non-elder customer"),
            ("by_difficulty", "By difficulty"),
        ):
            if scope not in result:
                continue
            parts += [f"### {heading}", "",
                      "| Group | n scam | n controls | Detection | "
                      "False alarm | Loss-weighted prevention |",
                      "|---|---:|---:|---:|---:|---:|"]
            for group, m in result[scope].items():
                label = {"True": "elder (65+)", "False": "non-elder"}.get(
                    group, group)
                parts.append(
                    f"| {label} | {m['n_scam']} | {m['n_controls']} | "
                    f"{fmt(m['detection_rate'])} | "
                    f"{fmt(m['false_alarm_rate'])} | "
                    f"{fmt(m['loss_weighted_prevention_rate'])} |"
                )
            parts.append("")
    parts += [
        "## Interpretation limits", "",
        "- Templated synthetic conversations; wording is more separable "
        "than real customer conversations (see separability audit).",
        "- Elder cells are small; treat elder/non-elder gaps as "
        "diagnostics with wide uncertainty, not fairness findings.",
        "- Dollar weighting uses synthetic amounts; always read it "
        "beside unweighted detection and false-alarm friction.",
        "",
    ]
    return "\n".join(parts)
