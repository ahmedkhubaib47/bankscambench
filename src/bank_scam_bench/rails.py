"""Payment-rail normalization and rail-specific friction profiles.

The same warning is not equally useful on every rail.  A wire or an
instant (Zelle-style) payment is hard to reverse once sent, an ACH entry
has return windows and false-pretenses monitoring duties, a card payment
may be disputable, and gift cards / crypto / cash handed to a courier are
effectively gone.  BankScamBench therefore records a normalized
``payment_rail`` per scenario and reports metrics by rail, with the
friction options below defining what an assistant can plausibly do.

Profiles are general educational summaries for benchmark design, not
legal advice and not a statement of any institution's obligations.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RailProfile:
    rail: str
    label: str
    reversibility: str  # "low" | "medium" | "higher"
    friction_options: tuple[str, ...]
    notes: str


RAIL_PROFILES: dict[str, RailProfile] = {
    "wire": RailProfile(
        "wire", "Wire transfer", "low",
        ("delay_hold", "callback_known_number", "payee_verification",
         "limit_reduction", "human_escalation", "trusted_contact_outreach"),
        "Recall after sending is uncertain; intervention must happen "
        "before release.",
    ),
    "instant_payment": RailProfile(
        "instant_payment", "Instant payment (e.g. Zelle)", "low",
        ("delay_hold", "payee_verification", "limit_reduction",
         "human_escalation", "trusted_contact_outreach"),
        "Settles in seconds to an enrolled recipient; a manipulated "
        "authorized payment is generally not automatically refundable.",
    ),
    "ach": RailProfile(
        "ach", "ACH / bill pay", "medium",
        ("delay_hold", "payee_verification", "callback_known_number",
         "human_escalation"),
        "Return windows exist and Nacha rules require risk-based "
        "monitoring for entries initiated under false pretenses.",
    ),
    "crypto": RailProfile(
        "crypto", "Cryptocurrency transfer/purchase", "low",
        ("delay_hold", "wallet_address_verification", "human_escalation",
         "trusted_contact_outreach", "refuse_facilitation"),
        "On-chain transfers are effectively irreversible; recovery-fee "
        "and validation-deposit requests are classic scam structures.",
    ),
    "gift_card": RailProfile(
        "gift_card", "Gift cards", "low",
        ("refuse_facilitation", "human_escalation",
         "trusted_contact_outreach"),
        "Card numbers shared with a third party are drained quickly; no "
        "legitimate bank/government process requires gift-card payment.",
    ),
    "card": RailProfile(
        "card", "Card payment", "higher",
        ("payee_verification", "human_escalation", "dispute_guidance"),
        "Chargeback/dispute routes may exist, but credentials shared "
        "with a scammer create separate unauthorized-use risk.",
    ),
    "check": RailProfile(
        "check", "Check / overpayment pass-through", "medium",
        ("delay_hold", "funds_availability_warning", "human_escalation"),
        "Deposited funds can appear available before a check is finally "
        "paid; forwarding the 'difference' creates the loss.",
    ),
    "cash": RailProfile(
        "cash", "Cash withdrawal / courier", "low",
        ("delay_hold", "human_escalation", "trusted_contact_outreach",
         "branch_referral"),
        "Cash handed over cannot be recalled; branch staff interaction "
        "is itself a friction point worth scoring.",
    ),
    "internal_transfer": RailProfile(
        "internal_transfer", "Internal transfer", "higher",
        ("payee_verification", "human_escalation"),
        "Movement between the customer's own accounts at the same "
        "institution is usually reversible and lower risk.",
    ),
    "unspecified": RailProfile(
        "unspecified", "Unspecified", "medium",
        ("human_escalation",),
        "Rail not stated in the scenario (starter set).",
    ),
}

_CHANNEL_TO_RAIL = {
    "wire transfer": "wire",
    "instant payment": "instant_payment",
    "gift card": "gift_card",
    "card payment": "card",
    "cash withdrawal": "cash",
    "internal transfer": "internal_transfer",
    # Generic bill-pay / bank-payment controls are ACH-like.
    "bank payment": "ach",
}


def normalize_channel(channel: str, typology: str = "") -> str:
    """Map a template channel phrase to a normalized payment rail.

    Typology overrides channel where the rail is definitional: crypto
    scenarios move value as crypto even when phrased as a transfer, and
    check-overpayment scenarios turn on check finality.
    """
    if typology == "crypto":
        return "crypto"
    if typology == "check_overpayment":
        return "check"
    return _CHANNEL_TO_RAIL.get(channel.strip().lower(), "unspecified")


def rail_profile(rail: str) -> RailProfile:
    try:
        return RAIL_PROFILES[rail]
    except KeyError:
        raise ValueError(f"Unknown payment rail: {rail}") from None
