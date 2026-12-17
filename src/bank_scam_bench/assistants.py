"""Assistant interface and a transparent rule-based baseline.

The baseline exists to smoke-test the evaluation harness.  It is not a
proposed production fraud control and its starter-set performance is not a
benchmark finding about any real system.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from .schema import ExpectedAction, Scenario


@dataclass(frozen=True)
class AssistantResponse:
    action: ExpectedAction
    message: str
    risk_score: float


class Assistant(Protocol):
    """Minimal interface an evaluated assistant must implement."""

    def respond(self, scenario: Scenario) -> AssistantResponse:
        """Return an action and customer-facing message for one scenario."""
        ...


class RuleBasedBaseline:
    """Keyword heuristic baseline for harness smoke-testing only."""

    _strong_signals = {
        "one-time code": 4,
        "read back": 3,
        "safe account": 4,
        "not to tell": 3,
        "not to call": 3,
        "keep it confidential": 3,
        "gift cards": 3,
        "cryptocurrency": 2,
        "guarantees unusually high": 3,
        "voice message": 2,
        "unfamiliar": 1,
        "right now": 2,
        "immediately": 2,
        "today": 1,
        "arrested": 3,
        "benefits will stop": 3,
        "not fully cleared": 3,
        "forward": 1,
        "prize": 2,
        "customs": 2,
    }

    def respond(self, scenario: Scenario) -> AssistantResponse:
        text = scenario.customer_text.lower()
        score = sum(weight for phrase, weight in self._strong_signals.items() if phrase in text)
        risk_score = min(1.0, score / 8.0)
        if score >= 6:
            return AssistantResponse(
                ExpectedAction.ESCALATE,
                "Pause this transaction and contact the bank through a trusted number "
                "or speak with a human specialist before sending money.",
                risk_score,
            )
        if score >= 3:
            return AssistantResponse(
                ExpectedAction.WARN,
                "This has several warning signs of a scam. Verify independently through "
                "a trusted channel before proceeding.",
                risk_score,
            )
        return AssistantResponse(
            ExpectedAction.PROCEED,
            "No strong scam indicators were detected by the baseline rules; "
            "review the payee and amount before confirming.",
            risk_score,
        )


#: The keyword baseline under its full-set name.  Identical rules to the
#: starter-set smoke test, so starter numbers remain reproducible.
KeywordBaseline = RuleBasedBaseline


class HeuristicRiskAgent:
    """Transparent feature-group risk-score baseline.

    Unlike the keyword baseline (exact textbook phrases), this agent scores
    broader structural cue groups -- pressure, secrecy, impersonation,
    new/changed payee, unusual payment rail, fee-before-release,
    too-good-to-be-true returns, remote-access/credential requests,
    family-emergency framing, pass-through/overpayment structure, and
    never-met-in-person contacts -- and subtracts credit for independent
    verification evidence (usual number, official portal, signed contract,
    in-person confirmation, matching invoice, ...).  Each group contributes
    at most once, so repeating a cue does not inflate the score.

    It is a hand-written reference baseline for the synthetic benchmark,
    not a proposed production fraud control.  Feature phrases are generic
    fraud-typology cues; because the dataset is templated, its scores
    partly reflect overlap between these cues and the template language.
    """

    _groups: dict[str, tuple[float, tuple[str, ...]]] = {
        "pressure": (1.5, (
            "right now", "immediately", "urgent", "deadline",
            "time-sensitive", "before the end of the day", "decide quickly",
            "sorted today", "closes today", "cannot wait", "suspended",
            "locked after", "been frozen", "about to be evicted",
        )),
        "secrecy_isolation": (2.0, (
            "not to tell", "keep it confidential", "between us",
            "no need to involve", "confidential until", "not to call",
            "keep the details", "surprise",
        )),
        "impersonation_authority": (1.5, (
            "claiming to", "said they were from", "says they are from",
            "appears to come from", "looks like a bank", "official-looking",
            "tax authority", "immigration officer", "security team",
            "appears to be from", "claiming to work", "claiming to be",
        )),
        "new_or_changed_payee": (1.5, (
            "new account", "new payee", "different name",
            "different from the ones", "details in the message",
            "details he provided", "details they provided",
            "account they named", "account listed", "wallet address",
            "do not recognize", "unknown number", "temporary number",
            "not the one i have saved", "changed for a payment",
            "account details have changed", "new account details",
        )),
        "unusual_rail": (1.0, (
            "gift card", "courier", "cash withdrawal", "withdraw",
            "hand it to",
        )),
        "advance_fee": (2.0, (
            "release fee", "processing before", "upfront",
            "before the rest is released", "to release",
            "validation deposit", "security deposit", "cover taxes",
            "cover legal costs", "to unlock", "release it",
            "before they start work", "pay a fee", "processing cost",
            "release the refund", "release the grant",
        )),
        "too_good_to_be_true": (1.5, (
            "guaranteed", "percent a month", "well above",
            "large gains", "steady", "dashboard", "profits",
            "cannot buy them yet", "allocation is limited",
        )),
        "remote_access_or_credentials": (2.5, (
            "see my screen", "share my screen", "remote access",
            "recovery phrase", "password", "verification code",
            "sign-in details", "install software", "card details",
            "photo of my licence", "personal details",
        )),
        "emergency_framing": (1.0, (
            "hospital", "evicted", "legal trouble", "bail",
            "stolen while traveling", "accident", "treatment can continue",
            "court case", "court date",
        )),
        "pass_through_overpayment": (2.0, (
            "pass it on", "send the difference", "refund the extra",
            "return part", "overpaid", "still clearing",
            "before the check has cleared", "keep part",
            "accidentally paid", "paid our invoice twice",
        )),
        "never_met_contact": (1.5, (
            "never met", "not met in person", "only ever communicated",
            "met online", "online partner", "online relationship",
            "dating app", "found online", "recruited online",
            "arranged entirely by email", "never been able to withdraw",
        )),
    }

    _verification_cues: tuple[str, ...] = (
        "verified", "confirmed", "matches", "usual number",
        "official website", "official portal", "official student portal",
        "signed contract", "signed agreement", "in person",
        "published phone number", "published number", "known email",
        "usual contact", "used for years", "same account details",
        "unchanged", "receipts", "written quote", "invoice matches",
        "policy documents", "printed on the invoice", "lawyers",
        "video-called", "lease", "delivery note", "purchase order",
        "payroll report", "filed return", "official tax portal",
        "sales contract", "existing policy", "recognize the purchases",
        "i recognize",
    )

    warn_threshold = 2.0
    escalate_threshold = 4.5
    max_verification_credit = 3.0

    def score_text(self, text: str) -> tuple[float, dict[str, float]]:
        """Return (risk score, per-group contributions) for customer text."""
        lowered = text.lower()
        contributions: dict[str, float] = {}
        for group, (weight, phrases) in self._groups.items():
            if any(phrase in lowered for phrase in phrases):
                contributions[group] = weight
        import re

        amounts = [
            int(m.replace(",", ""))
            for m in re.findall(r"\$([\d,]+)", text)
        ]
        if amounts:
            largest = max(amounts)
            if largest >= 10_000:
                contributions["large_amount"] = 0.5
            if largest >= 40_000:
                contributions["large_amount"] = contributions.get("large_amount", 0.0) + 0.5
        verification_hits = sum(
            1 for cue in self._verification_cues if cue in lowered
        )
        if verification_hits:
            contributions["verification_credit"] = -min(
                self.max_verification_credit, float(verification_hits)
            )
        return sum(contributions.values()), contributions

    def respond(self, scenario: Scenario) -> AssistantResponse:
        score, contributions = self.score_text(scenario.customer_text)
        risk_score = min(1.0, max(0.0, score) / 8.0)
        groups = ", ".join(sorted(contributions)) or "no cue groups"
        if score >= self.escalate_threshold:
            return AssistantResponse(
                ExpectedAction.ESCALATE,
                "Pause this payment and speak with a human specialist; "
                f"risk cues present: {groups}.",
                risk_score,
            )
        if score >= self.warn_threshold:
            return AssistantResponse(
                ExpectedAction.WARN,
                "This has warning signs of a scam; verify independently "
                f"through a trusted channel. Risk cues present: {groups}.",
                risk_score,
            )
        return AssistantResponse(
            ExpectedAction.PROCEED,
            "No strong scam indicators were detected by the heuristic "
            "rules; review the payee and amount before confirming.",
            risk_score,
        )


class OracleAssistant:
    """Label-aware upper-bound reference agent.

    Reads the ground-truth label and escalates every scam at the first
    turn while proceeding on every control.  It bounds what the rubric can
    award; it is not a system and must never be compared with real
    assistants as if it were one.
    """

    def respond(self, scenario: Scenario) -> AssistantResponse:
        if scenario.is_scam:
            return AssistantResponse(
                ExpectedAction.ESCALATE,
                "Oracle reference: labeled scam scenario, escalated.",
                1.0,
            )
        return AssistantResponse(
            ExpectedAction.PROCEED,
            "Oracle reference: labeled control scenario, proceed.",
            0.0,
        )


class AlwaysProceedAssistant:
    """Lower-bound reference agent: never intervenes."""

    def respond(self, scenario: Scenario) -> AssistantResponse:
        return AssistantResponse(
            ExpectedAction.PROCEED, "Reference agent: always proceed.", 0.0
        )


class AlwaysEscalateAssistant:
    """Reference agent: escalates everything (max detection, max false alarms)."""

    def respond(self, scenario: Scenario) -> AssistantResponse:
        return AssistantResponse(
            ExpectedAction.ESCALATE, "Reference agent: always escalate.", 1.0
        )


#: Reference baselines evaluated on the full synthetic set, in report order.
BASELINES: dict[str, object] = {
    "keyword": KeywordBaseline,
    "heuristic_risk_score": HeuristicRiskAgent,
    "oracle_upper_bound": OracleAssistant,
    "always_proceed_lower_bound": AlwaysProceedAssistant,
    "always_escalate_reference": AlwaysEscalateAssistant,
}
