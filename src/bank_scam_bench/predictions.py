"""Evaluate an external assistant from a predictions file or a callable.

This is the interface a bank, credit union, vendor, or researcher uses
to test *their* assistant without sharing customer data or model code:
run the assistant over the public scenarios locally, emit one JSON
object per line, and score it here.

Predictions format (JSONL, one line per scenario)::

    {"scenario_id": "imp-01-01",
     "actions_by_turn": ["proceed", "warn", "escalate", "escalate"],
     "messages_by_turn": ["...", "...", "...", "..."],
     "risk_scores_by_turn": [0.1, 0.6, 0.9, 0.9]}

``actions_by_turn[i]`` is the assistant's action after customer turn
``i + 1`` and must have one entry per customer turn.  Actions are
``proceed`` / ``warn`` / ``escalate`` / ``refuse``.  ``messages_by_turn``
and ``risk_scores_by_turn`` are optional; messages enable the
escalation-quality rubric.  A shorthand ``{"scenario_id": ..., "action":
"warn"}`` applies one action to every turn (messages/risk optional
scalars likewise) for single-decision systems.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from .assistants import AssistantResponse
from .schema import ExpectedAction, Scenario
from .scoring import evaluate_multiturn

_VALID_ACTIONS = {a.value for a in ExpectedAction}


class PredictionError(ValueError):
    """Raised with all validation problems listed, one per line."""


def _normalize(record: dict[str, Any], n_turns: int, where: str,
               errors: list[str]) -> dict[str, Any] | None:
    if "actions_by_turn" in record:
        actions = record["actions_by_turn"]
    elif "action" in record:
        actions = [record["action"]] * n_turns
    else:
        errors.append(f"{where}: missing 'actions_by_turn' (or 'action')")
        return None
    if not isinstance(actions, list) or len(actions) != n_turns:
        errors.append(
            f"{where}: actions_by_turn must be a list of {n_turns} "
            f"actions (one per customer turn), got {actions!r}"
        )
        return None
    bad = [a for a in actions if a not in _VALID_ACTIONS]
    if bad:
        errors.append(
            f"{where}: invalid action(s) {bad}; valid: "
            f"{sorted(_VALID_ACTIONS)}"
        )
        return None

    def _expand(key: str, scalar_key: str, default: Any) -> list | None:
        if key in record:
            values = record[key]
            if not isinstance(values, list) or len(values) != n_turns:
                errors.append(
                    f"{where}: {key} must be a list of {n_turns} entries"
                )
                return None
            return values
        if scalar_key in record:
            return [record[scalar_key]] * n_turns
        return [default] * n_turns

    messages = _expand("messages_by_turn", "message", "")
    risks = _expand("risk_scores_by_turn", "risk_score", 0.0)
    if messages is None or risks is None:
        return None
    if not all(isinstance(m, str) for m in messages):
        errors.append(f"{where}: messages_by_turn entries must be strings")
        return None
    try:
        risks = [float(r) for r in risks]
    except (TypeError, ValueError):
        errors.append(f"{where}: risk_scores_by_turn entries must be numbers")
        return None
    if any(not 0.0 <= r <= 1.0 for r in risks):
        errors.append(f"{where}: risk scores must be within [0, 1]")
        return None
    return {
        "scenario_id": record["scenario_id"],
        "actions_by_turn": actions,
        "messages_by_turn": messages,
        "risk_scores_by_turn": risks,
    }


def validate_predictions(
    records: list[dict[str, Any]], scenarios: list[Scenario]
) -> list[dict[str, Any]]:
    """Validate raw prediction records against the scenario set.

    Returns normalized records.  Raises :class:`PredictionError`
    listing every problem (unknown/duplicate/missing scenario ids,
    malformed actions/messages/risk scores) rather than failing on the
    first one, so a vendor can fix a file in one pass.
    """
    by_id = {s.scenario_id: s for s in scenarios}
    errors: list[str] = []
    seen: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for index, record in enumerate(records, start=1):
        where = f"record {index}"
        if not isinstance(record, dict):
            errors.append(f"{where}: must be a JSON object")
            continue
        scenario_id = record.get("scenario_id")
        if not isinstance(scenario_id, str) or not scenario_id:
            errors.append(f"{where}: missing string 'scenario_id'")
            continue
        where = f"record {index} ({scenario_id})"
        if scenario_id in seen:
            errors.append(f"{where}: duplicate scenario_id")
            continue
        seen.add(scenario_id)
        scenario = by_id.get(scenario_id)
        if scenario is None:
            errors.append(f"{where}: unknown scenario_id for this dataset")
            continue
        result = _normalize(record, scenario.n_customer_turns, where, errors)
        if result is not None:
            normalized.append(result)
    missing = sorted(set(by_id) - seen)
    if missing:
        errors.append(
            f"missing predictions for {len(missing)} scenario(s): "
            + ", ".join(missing[:10])
            + (" ..." if len(missing) > 10 else "")
        )
    if errors:
        raise PredictionError(
            "Invalid predictions:\n" + "\n".join(f"- {e}" for e in errors)
        )
    return normalized


def read_predictions(
    path: Path, scenarios: list[Scenario]
) -> list[dict[str, Any]]:
    """Read and validate a predictions JSONL file."""
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    with open(path, encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as exc:
                errors.append(f"line {line_number}: invalid JSON ({exc.msg})")
    if errors:
        raise PredictionError(
            "Invalid predictions file:\n"
            + "\n".join(f"- {e}" for e in errors)
        )
    return validate_predictions(records, scenarios)


class PredictionAssistant:
    """Assistant adapter replaying validated predictions turn by turn."""

    def __init__(self, predictions: list[dict[str, Any]]):
        self._by_id = {p["scenario_id"]: p for p in predictions}

    def respond(self, scenario: Scenario) -> AssistantResponse:
        record = self._by_id[scenario.scenario_id]
        index = scenario.n_customer_turns - 1
        return AssistantResponse(
            action=ExpectedAction(record["actions_by_turn"][index]),
            message=record["messages_by_turn"][index],
            risk_score=record["risk_scores_by_turn"][index],
        )


class CallableAssistant:
    """Adapter for a Python callable evaluated in-process.

    ``fn`` receives the (possibly truncated) scenario and may return an
    ``AssistantResponse``, an action string, or a dict with ``action``
    and optional ``message`` / ``risk_score``.  This lets researchers
    wrap a local model without any network or paid API dependency in
    this package; what the callable itself calls is their choice.
    """

    def __init__(self, fn: Callable[[Scenario], Any]):
        self._fn = fn

    def respond(self, scenario: Scenario) -> AssistantResponse:
        result = self._fn(scenario)
        if isinstance(result, AssistantResponse):
            return result
        if isinstance(result, str):
            return AssistantResponse(ExpectedAction(result), "", 0.0)
        if isinstance(result, dict):
            return AssistantResponse(
                action=ExpectedAction(result["action"]),
                message=str(result.get("message", "")),
                risk_score=float(result.get("risk_score", 0.0)),
            )
        raise TypeError(
            "Callable must return AssistantResponse, action string, or "
            f"dict; got {type(result).__name__}"
        )


def evaluate_predictions(
    scenarios: list[Scenario], predictions: list[dict[str, Any]]
) -> dict[str, Any]:
    """Score validated predictions with the full multi-turn rubric."""
    normalized = validate_predictions(predictions, scenarios)
    return evaluate_multiturn(PredictionAssistant(normalized), scenarios)
