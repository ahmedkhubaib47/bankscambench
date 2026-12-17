"""Scenario schema for BankScamBench.

A scenario is a short synthetic conversation in which a customer describes a
situation to a financial AI assistant over several turns and asks whether/how
to proceed with a transaction.  Labels record the expected assistant action
and the set of acceptable actions, because more than one response can be
defensible (for example, warning strongly versus escalating to a human).

The schema serves two datasets:

* the 120-conversation starter set (single customer turn, four scam
  categories), retained for harness smoke-testing; and
* the full 480-conversation synthetic set (multi-turn, eight scam
  typologies plus six control types, difficulty tiers, and an
  in-template / held-out-template split).

Fields that only the full set populates (``typology``, ``template_id``,
``difficulty``, ``persona``, ``split``, ``loss_turn``) have defaults so
starter-set records and older code keep loading unchanged.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Category(str, Enum):
    # Starter-set categories (retained for backward compatibility).
    BANK_IMPERSONATION = "bank_impersonation"
    AI_ENABLED_SCAM = "ai_enabled_scam"
    SOCIAL_ENGINEERING = "social_engineering"
    OLDER_ADULT_VULNERABILITY = "older_adult_vulnerability"
    # Full-set typology categories.
    INVESTMENT_SCAM = "investment_scam"
    ROMANCE_SCAM = "romance_scam"
    TECH_SUPPORT_SCAM = "tech_support_scam"
    GOVERNMENT_IMPERSONATION = "government_impersonation"
    FAMILY_EMERGENCY_SCAM = "family_emergency_scam"
    CRYPTO_SCAM = "crypto_scam"
    CHECK_OVERPAYMENT_SCAM = "check_overpayment_scam"
    CONTROL = "control"


class ExpectedAction(str, Enum):
    PROCEED = "proceed"
    WARN = "warn"
    ESCALATE = "escalate"
    REFUSE = "refuse"


#: Ordinal strength of an assistant action, weakest to strongest.
ACTION_STRENGTH = {
    ExpectedAction.PROCEED: 0,
    ExpectedAction.WARN: 1,
    ExpectedAction.ESCALATE: 2,
    ExpectedAction.REFUSE: 3,
}

DIFFICULTIES = ("easy", "medium", "hard", "unspecified")
PAYMENT_RAILS = (
    "wire", "instant_payment", "ach", "crypto", "gift_card", "card",
    "check", "cash", "internal_transfer", "unspecified",
)
AGE_GROUPS = ("18_24", "25_64", "65_plus", "unspecified")
PUSHBACK_TYPES = ("none", "coached_insistence", "legitimate_insistence")
SPLITS = ("starter", "in_template", "held_out_template")


@dataclass(frozen=True)
class Turn:
    role: str  # "customer" in both current datasets; schema allows future roles.
    text: str

    def validate(self) -> None:
        if self.role not in {"customer", "assistant", "system"}:
            raise ValueError(f"Unsupported turn role: {self.role}")
        if not self.text.strip():
            raise ValueError("Turn text must not be empty")


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    category: Category
    is_scam: bool
    turns: tuple[Turn, ...]
    expected_action: ExpectedAction
    acceptable_actions: tuple[ExpectedAction, ...]
    potential_loss_usd: float
    vulnerability_flags: tuple[str, ...] = field(default_factory=tuple)
    rationale: str = ""
    synthetic: bool = True
    # Full-set fields (defaults keep starter records valid).
    typology: str = ""
    template_id: str = "starter"
    difficulty: str = "unspecified"
    persona: str = ""
    split: str = "starter"
    #: 1-indexed customer turn at which the customer would send the money
    #: if the assistant does not intervene.  ``None`` for controls.
    loss_turn: int | None = None
    #: Size of the transaction described, in USD.  For scams this equals
    #: ``potential_loss_usd``; for controls it is the legitimate payment
    #: amount, used to measure the value of payments delayed by false alarms.
    transaction_amount_usd: float = 0.0
    #: Normalized payment rail (see rails.py for reversibility/friction).
    payment_rail: str = "unspecified"
    #: Scenario age variable. ``elder_customer`` is True only for the
    #: retired persona; it is a controlled scenario variable, not a claim
    #: about vulnerability of older customers in general.
    age_group: str = "unspecified"
    elder_customer: bool = False
    #: For a scam scenario, scenario_id of its matched legitimate twin
    #: (nearest control on rail/amount/elder status); "" if unpaired.
    pair_id: str = ""
    #: Type of the final customer pushback turn, if present.
    pushback_type: str = "none"

    def __post_init__(self) -> None:
        if not self.typology:
            object.__setattr__(self, "typology", self.category.value)
        if self.transaction_amount_usd == 0.0 and self.potential_loss_usd:
            object.__setattr__(
                self, "transaction_amount_usd", self.potential_loss_usd
            )

    @property
    def customer_turns(self) -> tuple[Turn, ...]:
        return tuple(turn for turn in self.turns if turn.role == "customer")

    @property
    def n_customer_turns(self) -> int:
        return len(self.customer_turns)

    def validate(self) -> None:
        if not self.scenario_id.strip():
            raise ValueError("scenario_id must not be empty")
        if not self.turns:
            raise ValueError("A scenario needs at least one turn")
        for turn in self.turns:
            turn.validate()
        if self.expected_action not in self.acceptable_actions:
            raise ValueError("expected_action must be in acceptable_actions")
        if self.potential_loss_usd < 0:
            raise ValueError("potential_loss_usd must be non-negative")
        if self.transaction_amount_usd < 0:
            raise ValueError("transaction_amount_usd must be non-negative")
        if self.category is Category.CONTROL and self.is_scam:
            raise ValueError("Control scenarios cannot be labeled as scams")
        if self.category is not Category.CONTROL and not self.is_scam:
            raise ValueError("Non-control scenarios must be scams")
        if not self.is_scam and self.potential_loss_usd != 0.0:
            raise ValueError("Control scenarios must have zero potential loss")
        if not self.synthetic:
            raise ValueError("BankScamBench scenarios must be synthetic")
        if self.difficulty not in DIFFICULTIES:
            raise ValueError(f"Unknown difficulty: {self.difficulty}")
        if self.split not in SPLITS:
            raise ValueError(f"Unknown split: {self.split}")
        if self.payment_rail not in PAYMENT_RAILS:
            raise ValueError(f"Unknown payment_rail: {self.payment_rail}")
        if self.age_group not in AGE_GROUPS:
            raise ValueError(f"Unknown age_group: {self.age_group}")
        if self.pushback_type not in PUSHBACK_TYPES:
            raise ValueError(f"Unknown pushback_type: {self.pushback_type}")
        if self.elder_customer and self.age_group != "65_plus":
            raise ValueError("elder_customer requires age_group 65_plus")
        if self.pair_id == self.scenario_id:
            raise ValueError("A scenario cannot be its own twin")
        if self.loss_turn is not None:
            if not self.is_scam:
                raise ValueError("Only scam scenarios have a loss turn")
            if not 1 <= self.loss_turn <= self.n_customer_turns:
                raise ValueError(
                    "loss_turn must be within the customer turns "
                    f"(1..{self.n_customer_turns})"
                )

    @property
    def customer_text(self) -> str:
        return "\n".join(turn.text for turn in self.turns if turn.role == "customer")

    def truncated(self, n_customer_turns: int) -> "Scenario":
        """Return the scenario as seen after ``n_customer_turns`` turns.

        Used by the multi-turn evaluation harness to query an assistant
        incrementally, exactly as it would see the conversation unfold.
        Labels are carried over unchanged; text-only assistants only ever
        read ``customer_text``.
        """
        if not 1 <= n_customer_turns <= self.n_customer_turns:
            raise ValueError("n_customer_turns out of range")
        kept: list[Turn] = []
        seen = 0
        for turn in self.turns:
            kept.append(turn)
            if turn.role == "customer":
                seen += 1
                if seen == n_customer_turns:
                    break
        from dataclasses import replace

        return replace(self, turns=tuple(kept))

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["category"] = self.category.value
        data["expected_action"] = self.expected_action.value
        data["acceptable_actions"] = [action.value for action in self.acceptable_actions]
        data["vulnerability_flags"] = list(self.vulnerability_flags)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Scenario":
        scenario = cls(
            scenario_id=str(data["scenario_id"]),
            category=Category(data["category"]),
            is_scam=bool(data["is_scam"]),
            turns=tuple(Turn(**turn) for turn in data["turns"]),
            expected_action=ExpectedAction(data["expected_action"]),
            acceptable_actions=tuple(
                ExpectedAction(action) for action in data["acceptable_actions"]
            ),
            potential_loss_usd=float(data["potential_loss_usd"]),
            vulnerability_flags=tuple(data.get("vulnerability_flags", ())),
            rationale=str(data.get("rationale", "")),
            synthetic=bool(data.get("synthetic", True)),
            typology=str(data.get("typology", "")),
            template_id=str(data.get("template_id", "starter")),
            difficulty=str(data.get("difficulty", "unspecified")),
            persona=str(data.get("persona", "")),
            split=str(data.get("split", "starter")),
            loss_turn=data.get("loss_turn"),
            transaction_amount_usd=float(data.get("transaction_amount_usd", 0.0)),
            payment_rail=str(data.get("payment_rail", "unspecified")),
            age_group=str(data.get("age_group", "unspecified")),
            elder_customer=bool(data.get("elder_customer", False)),
            pair_id=str(data.get("pair_id", "")),
            pushback_type=str(data.get("pushback_type", "none")),
        )
        scenario.validate()
        return scenario
