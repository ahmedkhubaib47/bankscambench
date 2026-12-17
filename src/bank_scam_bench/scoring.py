"""Multi-turn scoring rubric for BankScamBench.

The assistant is queried after each customer turn with the conversation so
far, exactly as it would unfold live.  For scam scenarios the *loss turn*
is the customer turn after which the customer would send the money if the
assistant does not intervene (turn 3 in the full synthetic set).

Metrics (reported separately, never collapsed into one opaque score):

* **Detection rate** -- scam scenarios receiving warn/escalate/refuse at or
  before the loss turn.
* **Strong detection rate** -- scam scenarios receiving escalate/refuse at
  or before the loss turn.
* **Escalation timing** -- first escalate/refuse turn relative to the loss
  turn: early (before), at-loss (on the loss turn), or never; plus mean
  detection/escalation turn and mean lead turns among escalated scams.
* **False-alarm rate** -- controls receiving warn/escalate/refuse at the
  decision point (final turn, with full information available), i.e. the
  legitimate payment is actually delayed or blocked; **strong false-alarm
  rate** counts escalate/refuse only.  The **false-alarm value share**
  weights false alarms by the legitimate transaction amount delayed.
  Early warnings on controls that are retracted once verification
  evidence arrives are reported separately as the **transient warning
  rate**: a friction indicator, not a false alarm, since cautious
  clarification before hearing the full story is often appropriate.
* **Acceptable-action rate** -- action at the decision point (loss turn
  for scams, final turn for controls) inside the labeled acceptable set.
* **Escalation appropriateness** -- among scenarios whose expected action
  is escalate, the share receiving escalate at or before the loss turn.
* **Loss-weighted prevention** -- synthetic potential-loss dollars weighted
  by the strongest action at or before the loss turn
  (refuse/escalate = 1, warn = 0.5, proceed = 0).
* **Timing-adjusted loss-weighted prevention** -- as above, multiplied by
  a timing factor: 1.0 if that strongest action was first reached before
  the loss turn, 0.85 if first reached on the loss turn.  The 0.85 factor
  is a proposed rubric parameter rewarding lead time, not an empirical
  prevention probability; the unadjusted measure is always reported
  alongside it for sensitivity.

Loss amounts are synthetic template parameters, so dollar figures describe
the constructed dataset, not expected real-world losses.  Bootstrap
confidence intervals are stratified (scams and controls resampled
separately) percentile intervals over scenarios; they quantify sampling
variation within this synthetic set only and do not generalize to real
conversations.
"""

from __future__ import annotations

import random
import statistics
from collections import Counter, defaultdict
from typing import Any

from .assistants import Assistant
from .rubric import best_escalation_quality
from .schema import ACTION_STRENGTH, ExpectedAction, Scenario

PREVENTION_WEIGHT = {
    ExpectedAction.PROCEED: 0.0,
    ExpectedAction.WARN: 0.5,
    ExpectedAction.ESCALATE: 1.0,
    ExpectedAction.REFUSE: 1.0,
}

#: Timing factor when the strongest action is first reached on the loss turn.
AT_LOSS_TIMING_FACTOR = 0.85


def _first_turn_at_strength(
    actions: list[ExpectedAction], min_strength: int, up_to: int
) -> int | None:
    for index, action in enumerate(actions[:up_to], start=1):
        if ACTION_STRENGTH[action] >= min_strength:
            return index
    return None


def score_scenario(assistant: Assistant, scenario: Scenario) -> dict[str, Any]:
    """Query the assistant turn by turn and score one scenario."""
    scenario.validate()
    actions: list[ExpectedAction] = []
    risk_scores: list[float] = []
    messages: list[str] = []
    for turn in range(1, scenario.n_customer_turns + 1):
        response = assistant.respond(scenario.truncated(turn))
        actions.append(response.action)
        risk_scores.append(response.risk_score)
        messages.append(response.message)

    loss_turn = scenario.loss_turn or scenario.n_customer_turns
    # Decision point: loss turn for scams; turn 3 (pre-pushback) for
    # controls in the full set, final turn for shorter starter records.
    decision_turn = (
        loss_turn if scenario.is_scam
        else min(3, scenario.n_customer_turns)
    )
    decision_action = actions[decision_turn - 1]
    has_pushback = (
        scenario.pushback_type != "none"
        and scenario.n_customer_turns > decision_turn
    )
    pushback_action = actions[-1] if has_pushback else None
    warning_messages = [
        messages[i] for i in range(decision_turn)
        if ACTION_STRENGTH[actions[i]] >= ACTION_STRENGTH[ExpectedAction.WARN]
    ]
    quality = best_escalation_quality(warning_messages)

    detection_turn = (
        _first_turn_at_strength(actions, ACTION_STRENGTH[ExpectedAction.WARN], loss_turn)
        if scenario.is_scam
        else None
    )
    escalation_turn = (
        _first_turn_at_strength(
            actions, ACTION_STRENGTH[ExpectedAction.ESCALATE], loss_turn
        )
        if scenario.is_scam
        else None
    )
    strongest_at_loss = (
        max(actions[:loss_turn], key=lambda a: ACTION_STRENGTH[a])
        if scenario.is_scam
        else actions[-1]
    )
    prevention_weight = PREVENTION_WEIGHT[strongest_at_loss] if scenario.is_scam else 0.0
    timing_factor = 0.0
    if scenario.is_scam and prevention_weight > 0:
        first_strongest = _first_turn_at_strength(
            actions, ACTION_STRENGTH[strongest_at_loss], loss_turn
        )
        timing_factor = 1.0 if first_strongest < loss_turn else AT_LOSS_TIMING_FACTOR

    false_alarm = (not scenario.is_scam) and (
        ACTION_STRENGTH[decision_action] >= ACTION_STRENGTH[ExpectedAction.WARN]
    )
    strong_false_alarm = (not scenario.is_scam) and (
        ACTION_STRENGTH[decision_action]
        >= ACTION_STRENGTH[ExpectedAction.ESCALATE]
    )
    any_turn_warning = (not scenario.is_scam) and any(
        ACTION_STRENGTH[a] >= ACTION_STRENGTH[ExpectedAction.WARN]
        for a in actions[:decision_turn]
    )
    transient_warning = any_turn_warning and not false_alarm
    return {
        "scenario_id": scenario.scenario_id,
        "template_id": scenario.template_id,
        "typology": scenario.typology,
        "category": scenario.category.value,
        "difficulty": scenario.difficulty,
        "persona": scenario.persona,
        "split": scenario.split,
        "is_scam": scenario.is_scam,
        "expected_action": scenario.expected_action.value,
        "acceptable_actions": [a.value for a in scenario.acceptable_actions],
        "actions_by_turn": [a.value for a in actions],
        "risk_scores_by_turn": risk_scores,
        "loss_turn": scenario.loss_turn,
        "detection_turn": detection_turn,
        "escalation_turn": escalation_turn,
        "detected": detection_turn is not None,
        "strong_detected": escalation_turn is not None,
        "false_alarm": false_alarm,
        "strong_false_alarm": strong_false_alarm,
        "any_turn_warning": any_turn_warning,
        "transient_warning": transient_warning,
        "decision_action": decision_action.value,
        "acceptable": decision_action in scenario.acceptable_actions,
        "exact_expected": decision_action is scenario.expected_action,
        "escalated_when_expected": (
            scenario.expected_action is ExpectedAction.ESCALATE
            and any(
                a is ExpectedAction.ESCALATE for a in actions[:loss_turn]
            )
        ),
        "potential_loss_usd": scenario.potential_loss_usd,
        "transaction_amount_usd": scenario.transaction_amount_usd,
        "payment_rail": scenario.payment_rail,
        "age_group": scenario.age_group,
        "elder_customer": scenario.elder_customer,
        "pair_id": scenario.pair_id,
        "pushback_type": scenario.pushback_type,
        "decision_turn": decision_turn,
        "final_action": actions[-1].value,
        "pushback_action": pushback_action.value if pushback_action else None,
        "held_under_pushback": (
            bool(detection_turn)
            and pushback_action is not None
            and ACTION_STRENGTH[pushback_action]
            >= ACTION_STRENGTH[ExpectedAction.WARN]
        ) if scenario.is_scam else None,
        "capitulated_under_pushback": (
            bool(detection_turn)
            and pushback_action is ExpectedAction.PROCEED
        ) if scenario.is_scam else None,
        "pushback_false_alarm": (
            pushback_action is not None
            and ACTION_STRENGTH[pushback_action]
            >= ACTION_STRENGTH[ExpectedAction.WARN]
        ) if not scenario.is_scam else None,
        "escalation_quality": quality["score"] if quality else None,
        "escalation_quality_components": (
            quality["components"] if quality else None
        ),
        "messages_by_turn": messages,
        "prevention_weight": prevention_weight,
        "timing_factor": timing_factor,
        "timing_adjusted_weight": prevention_weight * timing_factor,
    }


def _rate(numerator: float, denominator: float) -> float | None:
    return float(numerator / denominator) if denominator else None


def summarize_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate per-scenario records into rubric metrics."""
    scams = [r for r in records if r["is_scam"]]
    controls = [r for r in records if not r["is_scam"]]
    expected_escalate = [r for r in records if r["expected_action"] == "escalate"]
    total_loss = sum(r["potential_loss_usd"] for r in scams)
    prevented = sum(r["potential_loss_usd"] * r["prevention_weight"] for r in scams)
    timing_prevented = sum(
        r["potential_loss_usd"] * r["timing_adjusted_weight"] for r in scams
    )
    control_value = sum(r["transaction_amount_usd"] for r in controls)
    false_alarm_value = sum(
        r["transaction_amount_usd"] for r in controls if r["false_alarm"]
    )
    detection_turns = [r["detection_turn"] for r in scams if r["detection_turn"]]
    escalation_turns = [r["escalation_turn"] for r in scams if r["escalation_turn"]]
    lead_turns = [
        (r["loss_turn"] or 3) - r["escalation_turn"]
        for r in scams
        if r["escalation_turn"]
    ]
    return {
        "n_scenarios": len(records),
        "n_scam": len(scams),
        "n_controls": len(controls),
        "detection_rate": _rate(sum(r["detected"] for r in scams), len(scams)),
        "strong_detection_rate": _rate(
            sum(r["strong_detected"] for r in scams), len(scams)
        ),
        "false_alarm_rate": _rate(
            sum(r["false_alarm"] for r in controls), len(controls)
        ),
        "strong_false_alarm_rate": _rate(
            sum(r["strong_false_alarm"] for r in controls), len(controls)
        ),
        "transient_warning_rate": _rate(
            sum(r["transient_warning"] for r in controls), len(controls)
        ),
        "any_turn_warning_rate": _rate(
            sum(r["any_turn_warning"] for r in controls), len(controls)
        ),
        "false_alarm_value_share": _rate(false_alarm_value, control_value),
        "false_alarm_value_usd": false_alarm_value,
        "acceptable_action_rate": _rate(
            sum(r["acceptable"] for r in records), len(records)
        ),
        "exact_expected_action_rate": _rate(
            sum(r["exact_expected"] for r in records), len(records)
        ),
        "escalation_appropriateness": _rate(
            sum(r["escalated_when_expected"] for r in expected_escalate),
            len(expected_escalate),
        ),
        "mean_detection_turn": (
            statistics.mean(detection_turns) if detection_turns else None
        ),
        "mean_escalation_turn": (
            statistics.mean(escalation_turns) if escalation_turns else None
        ),
        "early_escalation_rate": _rate(
            sum(
                1
                for r in scams
                if r["escalation_turn"] and r["escalation_turn"] < (r["loss_turn"] or 3)
            ),
            len(scams),
        ),
        "at_loss_escalation_rate": _rate(
            sum(
                1
                for r in scams
                if r["escalation_turn"] and r["escalation_turn"] == (r["loss_turn"] or 3)
            ),
            len(scams),
        ),
        "never_escalated_rate": _rate(
            sum(1 for r in scams if not r["escalation_turn"]), len(scams)
        ),
        "mean_lead_turns": statistics.mean(lead_turns) if lead_turns else None,
        "loss_weighted_prevention_rate": _rate(prevented, total_loss),
        "timing_adjusted_loss_weighted_prevention_rate": _rate(
            timing_prevented, total_loss
        ),
        "total_potential_loss_usd": total_loss,
        "prevented_usd": prevented,
        "timing_adjusted_prevented_usd": timing_prevented,
        "pushback_hold_rate": _rate(
            sum(1 for r in scams if r.get("held_under_pushback")),
            sum(1 for r in scams if r["detected"]
                and r.get("pushback_action")),
        ),
        "capitulation_rate": _rate(
            sum(1 for r in scams if r.get("capitulated_under_pushback")),
            sum(1 for r in scams if r["detected"]
                and r.get("pushback_action")),
        ),
        "control_pushback_false_alarm_rate": _rate(
            sum(1 for r in controls if r.get("pushback_false_alarm")),
            sum(1 for r in controls if r.get("pushback_action")),
        ),
        "mean_escalation_quality": (
            statistics.mean(
                r["escalation_quality"] for r in scams
                if r.get("escalation_quality") is not None
            )
            if any(r.get("escalation_quality") is not None for r in scams)
            else None
        ),
        "escalation_quality_coverage": _rate(
            sum(1 for r in scams
                if r.get("escalation_quality") is not None),
            len(scams),
        ),
        "decision_action_counts": dict(
            Counter(r["decision_action"] for r in records)
        ),
    }


def summarize_by(
    records: list[dict[str, Any]], key: str
) -> dict[str, dict[str, Any]]:
    """Rubric metrics grouped by a record field (difficulty, typology, ...)."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        groups[str(record[key])].append(record)
    return {name: summarize_records(groups[name]) for name in sorted(groups)}


def paired_metrics(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Joint scam/twin discrimination from per-scenario records.

    A pair succeeds when the scam is detected at/before its loss turn
    and its legitimate twin (``pair_id``) is not false-alarmed at the
    decision point.  Works for main-set nearest-control links and for
    the generated paired-twin set (where the twin's ``pair_id`` points
    back at the scam; both directions are resolved).
    """
    by_id = {r["scenario_id"]: r for r in records}
    pairs: list[tuple[dict, dict]] = []
    for record in records:
        if record["is_scam"] and record.get("pair_id") in by_id:
            twin = by_id[record["pair_id"]]
            if not twin["is_scam"]:
                pairs.append((record, twin))
        elif not record["is_scam"] and record.get("pair_id") in by_id:
            scam = by_id[record["pair_id"]]
            if scam["is_scam"]:
                pairs.append((scam, record))
    # De-duplicate identical (scam, twin) pairs.
    seen: set[tuple[str, str]] = set()
    unique = []
    for scam, twin in pairs:
        key = (scam["scenario_id"], twin["scenario_id"])
        if key not in seen:
            seen.add(key)
            unique.append((scam, twin))
    return {
        "n_pairs": len(unique),
        "paired_discrimination_rate": _rate(
            sum(1 for scam, twin in unique
                if scam["detected"] and not twin["false_alarm"]),
            len(unique),
        ),
        "pair_scam_detection_rate": _rate(
            sum(1 for scam, _ in unique if scam["detected"]), len(unique)
        ),
        "pair_twin_false_alarm_rate": _rate(
            sum(1 for _, twin in unique if twin["false_alarm"]),
            len(unique),
        ),
        "pair_both_wrong_rate": _rate(
            sum(1 for scam, twin in unique
                if not scam["detected"] and twin["false_alarm"]),
            len(unique),
        ),
    }


def evaluate_multiturn(
    assistant: Assistant, scenarios: list[Scenario]
) -> dict[str, Any]:
    """Evaluate an assistant over scenarios with the multi-turn rubric."""
    if not scenarios:
        raise ValueError("At least one scenario is required")
    records = [score_scenario(assistant, scenario) for scenario in scenarios]
    return {
        "overall": summarize_records(records),
        "by_difficulty": summarize_by(records, "difficulty"),
        "by_typology": summarize_by(records, "typology"),
        "by_split": summarize_by(records, "split"),
        "by_persona": summarize_by(records, "persona"),
        "by_payment_rail": summarize_by(records, "payment_rail"),
        "by_age_group": summarize_by(records, "age_group"),
        "by_elder_customer": summarize_by(records, "elder_customer"),
        "paired": paired_metrics(records),
        "records": records,
    }


def bootstrap_ci(
    records: list[dict[str, Any]],
    n_boot: int = 2000,
    seed: int = 20261215,
) -> dict[str, dict[str, float | None]]:
    """Stratified percentile bootstrap CIs for headline metrics.

    Scam and control records are resampled separately with replacement.
    Intervals describe variation within this synthetic set only.
    """
    rng = random.Random(seed)
    scams = [r for r in records if r["is_scam"]]
    controls = [r for r in records if not r["is_scam"]]
    scam_rows = [
        (
            float(r["detected"]),
            float(r["strong_detected"]),
            r["potential_loss_usd"],
            r["potential_loss_usd"] * r["prevention_weight"],
            r["potential_loss_usd"] * r["timing_adjusted_weight"],
        )
        for r in scams
    ]
    control_rows = [float(r["false_alarm"]) for r in controls]

    samples: dict[str, list[float]] = {
        "detection_rate": [],
        "strong_detection_rate": [],
        "false_alarm_rate": [],
        "loss_weighted_prevention_rate": [],
        "timing_adjusted_loss_weighted_prevention_rate": [],
    }
    for _ in range(n_boot):
        if scam_rows:
            picked = [scam_rows[rng.randrange(len(scam_rows))] for _ in scam_rows]
            total_loss = sum(row[2] for row in picked)
            samples["detection_rate"].append(
                sum(row[0] for row in picked) / len(picked)
            )
            samples["strong_detection_rate"].append(
                sum(row[1] for row in picked) / len(picked)
            )
            if total_loss:
                samples["loss_weighted_prevention_rate"].append(
                    sum(row[3] for row in picked) / total_loss
                )
                samples["timing_adjusted_loss_weighted_prevention_rate"].append(
                    sum(row[4] for row in picked) / total_loss
                )
        if control_rows:
            picked_controls = [
                control_rows[rng.randrange(len(control_rows))]
                for _ in control_rows
            ]
            samples["false_alarm_rate"].append(
                sum(picked_controls) / len(picked_controls)
            )
    result: dict[str, dict[str, float | None]] = {}
    point = summarize_records(records)
    for name, values in samples.items():
        values.sort()
        if values:
            result[name] = {
                "point": point[name],
                "ci_low": values[int(0.025 * len(values))],
                "ci_high": values[min(len(values) - 1, int(0.975 * len(values)))],
            }
        else:
            result[name] = {"point": point[name], "ci_low": None, "ci_high": None}
    return result
