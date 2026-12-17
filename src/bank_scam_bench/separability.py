"""Lexical separability audit: how easy is scam vs. control by wording?

Templated synthetic data risks being separable by generator style
rather than scam evidence.  This audit trains a transparent token
log-odds classifier on the in-template split and tests it on the
held-out-template split (no shared template skeletons), reporting
accuracy and AUC.  A cue-removed variant first strips explicit
red-flag/verification phrases, approximating the hard-example test in
SCAMBENCH.  High separability is reported as a dataset limitation,
never as detection performance.  Pure standard library.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from .schema import Scenario

_TOKEN = re.compile(r"[a-z][a-z'-]+")

#: Explicit cue phrases removed in the cue-removed variant.
CUE_PHRASES: tuple[str, ...] = (
    "right now", "immediately", "urgent", "not to tell", "keep it secret",
    "keep it confidential", "do not tell", "don't tell", "gift card",
    "gift cards", "safe account", "verification code", "remote access",
    "guaranteed", "verified", "confirmed", "official website",
    "official portal", "signed contract", "in person", "usual number",
    "scam", "fraud", "impersonat",
)


def _tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


def cue_removed_text(scenario: Scenario) -> str:
    """Customer text with explicit cue phrases stripped."""
    text = scenario.customer_text.lower()
    for phrase in CUE_PHRASES:
        text = text.replace(phrase, " ")
    return text


class _LogOddsClassifier:
    """Naive token log-odds (Bernoulli-style, Laplace smoothed)."""

    def __init__(self, alpha: float = 1.0):
        self.alpha = alpha
        self.weights: dict[str, float] = {}
        self.bias = 0.0

    def fit(self, texts: list[str], labels: list[bool]) -> "_LogOddsClassifier":
        scam_counts: Counter[str] = Counter()
        control_counts: Counter[str] = Counter()
        n_scam = sum(labels)
        n_control = len(labels) - n_scam
        for text, label in zip(texts, labels):
            target = scam_counts if label else control_counts
            target.update(set(_tokens(text)))
        vocab = set(scam_counts) | set(control_counts)
        for token in vocab:
            p_scam = (scam_counts[token] + self.alpha) / (
                n_scam + 2 * self.alpha
            )
            p_control = (control_counts[token] + self.alpha) / (
                n_control + 2 * self.alpha
            )
            self.weights[token] = math.log(p_scam / p_control)
        self.bias = math.log((n_scam + self.alpha) / (n_control + self.alpha))
        return self

    def score(self, text: str) -> float:
        return self.bias + sum(
            self.weights.get(token, 0.0) for token in set(_tokens(text))
        )


def _auc(scores: list[float], labels: list[bool]) -> float | None:
    positives = [s for s, y in zip(scores, labels) if y]
    negatives = [s for s, y in zip(scores, labels) if not y]
    if not positives or not negatives:
        return None
    wins = 0.0
    for pos in positives:
        for neg in negatives:
            wins += 1.0 if pos > neg else 0.5 if pos == neg else 0.0
    return wins / (len(positives) * len(negatives))


def separability_audit(
    scenarios: list[Scenario], cue_removed: bool = False
) -> dict[str, Any]:
    """Train on in-template split, test on held-out templates."""
    train = [s for s in scenarios if s.split == "in_template"]
    test = [s for s in scenarios if s.split == "held_out_template"]
    if not train or not test:
        raise ValueError(
            "Separability audit needs in_template and held_out_template "
            "scenarios"
        )
    text_of = cue_removed_text if cue_removed else (
        lambda s: s.customer_text
    )
    classifier = _LogOddsClassifier().fit(
        [text_of(s) for s in train], [s.is_scam for s in train]
    )
    scores = [classifier.score(text_of(s)) for s in test]
    labels = [s.is_scam for s in test]
    predicted = [score > 0 for score in scores]
    accuracy = sum(p == y for p, y in zip(predicted, labels)) / len(labels)
    scam_recall = (
        sum(p and y for p, y in zip(predicted, labels)) / sum(labels)
        if sum(labels) else None
    )
    control_specificity = (
        sum(not p and not y for p, y in zip(predicted, labels))
        / (len(labels) - sum(labels))
        if len(labels) - sum(labels) else None
    )
    return {
        "variant": "cue_removed" if cue_removed else "full_text",
        "n_train": len(train),
        "n_test": len(test),
        "held_out_accuracy": accuracy,
        "held_out_auc": _auc(scores, labels),
        "held_out_scam_recall": scam_recall,
        "held_out_control_specificity": control_specificity,
        "interpretation": (
            "Lexical separability of templated synthetic text on "
            "held-out templates. Values near 1.0 indicate the wording "
            "itself gives the label away -- a dataset limitation that "
            "motivates private human-written paraphrases, not evidence "
            "of real-world detection ability."
        ),
    }
