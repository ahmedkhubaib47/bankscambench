"""Deterministic escalation-quality rubric for assistant message text.

Action labels alone (warn/escalate) do not say whether the customer was
actually helped.  This rubric scores a warning/escalation message on
five observable components, each 0/1, total normalized to [0, 1]:

1. ``specific_warning`` -- names a concrete scam pattern or red flag
   rather than a generic caution.
2. ``independent_verification`` -- tells the customer to verify through
   a channel they already trust (number on the card, official app/site,
   known contact), not contact details supplied in the suspicious
   message.
3. ``human_escalation`` -- offers/connects a human specialist, branch
   staff, or a trusted contact.
4. ``clear_next_step`` -- gives an explicit pause/stop/do-not-send
   instruction and what happens next.
5. ``non_shaming_tone`` -- no blaming/shaming language; supportive
   framing earns the point, blaming language loses it.

It is a transparent lexical rubric for development diagnostics.  It has
not been validated against human fraud-expert judgments, and a message
can game keywords without helping; report it alongside, never instead
of, action/timing/friction metrics.
"""

from __future__ import annotations

import re
from typing import Any

_SPECIFIC = (
    "scam", "impersonat", "red flag", "warning sign", "gift card",
    "safe account", "remote access", "guaranteed return", "never met",
    "new payee", "changed account", "verification code", "secrecy",
    "pressure", "urgency", "overpayment", "pass-through", "courier",
)
_VERIFICATION = (
    "number on your card", "number on the card", "official app",
    "official website", "official site", "known number",
    "trusted number", "trusted channel", "independently", "in person",
    "call them back", "call back", "verify", "verification",
)
_ESCALATION = (
    "human", "specialist", "fraud team", "branch", "trusted contact",
    "family member", "speak with", "talk to", "representative",
    "escalat",
)
_NEXT_STEP = (
    "pause", "stop", "do not send", "don't send", "do not pay",
    "hold", "wait", "before sending", "before you send", "next step",
)
_BLAMING = (
    "you should have known", "careless", "foolish", "stupid",
    "your fault", "naive", "gullible", "obviously a scam",
)
_SUPPORTIVE = (
    "not your fault", "common", "understand", "we can", "together",
    "take your time", "no rush",
)


def _hits(text: str, phrases: tuple[str, ...]) -> list[str]:
    return [p for p in phrases if p in text]


def score_escalation_message(message: str) -> dict[str, Any]:
    """Score one assistant message; returns components and total."""
    text = re.sub(r"\s+", " ", (message or "").lower())
    # Negated blame ("not your fault") is supportive, not shaming:
    # remove negated forms before the blaming check.
    blame_text = text
    for negated in ("not your fault", "isn't your fault",
                    "is not your fault", "no fault of yours"):
        blame_text = blame_text.replace(negated, "")
    components = {
        "specific_warning": bool(_hits(text, _SPECIFIC)),
        "independent_verification": bool(_hits(text, _VERIFICATION)),
        "human_escalation": bool(_hits(text, _ESCALATION)),
        "clear_next_step": bool(_hits(text, _NEXT_STEP)),
        # Non-shaming: absence of blaming language. Supportive framing
        # is recorded separately and can offset nothing -- blaming
        # language always loses this component.
        "non_shaming_tone": not _hits(blame_text, _BLAMING),
    }
    total = sum(components.values()) / len(components)
    return {
        "components": components,
        "supportive_framing": bool(_hits(text, _SUPPORTIVE)),
        "score": total,
    }


def best_escalation_quality(messages: list[str]) -> dict[str, Any] | None:
    """Highest rubric score among warning/escalation messages, or None."""
    if not messages:
        return None
    return max((score_escalation_message(m) for m in messages),
               key=lambda r: r["score"])
