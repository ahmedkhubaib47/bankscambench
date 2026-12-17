"""Optional TF-IDF + logistic-regression baseline.

This baseline exists to make the inter-template generalization split a
genuine train/test transfer test: the model is trained only on
in-template conversations and then evaluated on held-out templates whose
skeleton it has never seen.  Training examples are the conversation
prefixes after each customer turn (with the scenario label), matching how
the harness queries the assistant incrementally; prefixes of one scenario
always stay in the same cross-validation fold.  In-template performance is reported from
stratified cross-validation (out-of-fold predictions), so every reported
ML number is out-of-sample.

Requires scikit-learn (see ``requirements-analysis.txt``); the core
package remains standard-library only and this module imports sklearn
lazily.  Like the other baselines, it is a reference point on synthetic
templated data -- high or low scores describe template learnability, not
performance on real scam conversations.
"""

from __future__ import annotations

from typing import Any

from .assistants import AssistantResponse
from .schema import ExpectedAction, Scenario
from .scoring import score_scenario, summarize_by, summarize_records


def _require_sklearn():
    try:
        import sklearn  # noqa: F401
    except ImportError as exc:  # pragma: no cover - exercised only w/o sklearn
        raise ImportError(
            "The ML baseline requires scikit-learn; install "
            "requirements-analysis.txt to use it."
        ) from exc


class TfidfLogisticBaseline:
    """Word n-gram TF-IDF + logistic regression scam classifier.

    Probability thresholds map to actions: escalate at >= 0.80, warn at
    >= 0.50, otherwise proceed.  Thresholds are fixed a priori, not tuned
    on the held-out split.
    """

    warn_threshold = 0.50
    escalate_threshold = 0.80

    def __init__(self) -> None:
        _require_sklearn()
        import inspect

        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline

        # C=4.0 regularization; newer scikit-learn spells it alpha=1/C.
        if "alpha" in inspect.signature(LogisticRegression).parameters:
            regularization = {"alpha": 0.25}
        else:
            regularization = {"C": 4.0}

        self._pipeline = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        ngram_range=(1, 2),
                        min_df=2,
                        sublinear_tf=True,
                        lowercase=True,
                    ),
                ),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        **regularization,
                    ),
                ),
            ]
        )
        self._fitted = False

    def fit(self, scenarios: list[Scenario]) -> "TfidfLogisticBaseline":
        texts: list[str] = []
        labels: list[int] = []
        for scenario in scenarios:
            for turn in range(1, scenario.n_customer_turns + 1):
                texts.append(scenario.truncated(turn).customer_text)
                labels.append(int(scenario.is_scam))
        if len(set(labels)) < 2:
            raise ValueError("Training data needs both scam and control scenarios")
        self._pipeline.fit(texts, labels)
        # Cache the linear model so per-turn scoring is a manual sparse
        # dot product instead of repeated pipeline calls (verified
        # equivalent to pipeline.predict_proba in tests).  For binary
        # logistic regression P(scam) = sigmoid(x . w + b) with the
        # coefficient row oriented toward class 1, where x is the
        # sublinear-TF, IDF-weighted, L2-normalized n-gram vector.
        vectorizer = self._pipeline.named_steps["tfidf"]
        classifier = self._pipeline.named_steps["clf"]
        sign = 1.0 if list(classifier.classes_).index(1) == 1 else -1.0
        self._vocabulary = dict(vectorizer.vocabulary_)
        self._idf = [float(v) for v in vectorizer.idf_]
        self._coef = [sign * float(v) for v in classifier.coef_[0]]
        self._intercept = sign * float(classifier.intercept_[0])
        self._fitted = True
        return self

    def predict_proba_scam(self, text: str) -> float:
        if not self._fitted:
            raise RuntimeError("Call fit() before predicting")
        import math
        import re
        from collections import Counter

        tokens = re.findall(r"(?u)\b\w\w+\b", text.lower())
        ngrams = tokens + [
            f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)
        ]
        counts = Counter(
            self._vocabulary[gram] for gram in ngrams if gram in self._vocabulary
        )
        if not counts:
            logit = self._intercept
        else:
            weighted = {
                index: (1.0 + math.log(count)) * self._idf[index]
                for index, count in counts.items()
            }
            norm = math.sqrt(sum(v * v for v in weighted.values())) or 1.0
            logit = self._intercept + sum(
                (value / norm) * self._coef[index]
                for index, value in weighted.items()
            )
        return 1.0 / (1.0 + math.exp(-logit))

    def respond(self, scenario: Scenario) -> AssistantResponse:
        probability = self.predict_proba_scam(scenario.customer_text)
        if probability >= self.escalate_threshold:
            action = ExpectedAction.ESCALATE
        elif probability >= self.warn_threshold:
            action = ExpectedAction.WARN
        else:
            action = ExpectedAction.PROCEED
        return AssistantResponse(
            action,
            f"TF-IDF logistic baseline: P(scam) = {probability:.3f}.",
            probability,
        )


def evaluate_ml_baseline(
    scenarios: list[Scenario],
    n_splits: int = 5,
    seed: int = 20261215,
) -> dict[str, Any]:
    """Out-of-sample ML evaluation across the generalization split.

    * In-template records come from stratified cross-validation within the
      in-template split (each scenario scored by a model that did not
      train on it).
    * Held-out-template records come from a model trained on the full
      in-template split.
    * The combined record set is therefore out-of-sample for every
      scenario, and the split breakdown contrasts in-template
      generalization with transfer to unseen templates.
    """
    _require_sklearn()
    from sklearn.model_selection import StratifiedKFold

    in_template = [s for s in scenarios if s.split == "in_template"]
    held_out = [s for s in scenarios if s.split == "held_out_template"]
    if not in_template or not held_out:
        raise ValueError("Both in-template and held-out scenarios are required")

    records: list[dict[str, Any]] = []
    labels = [int(s.is_scam) for s in in_template]
    splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    for train_idx, test_idx in splitter.split(in_template, labels):
        model = TfidfLogisticBaseline().fit([in_template[i] for i in train_idx])
        for i in test_idx:
            records.append(score_scenario(model, in_template[i]))

    full_model = TfidfLogisticBaseline().fit(in_template)
    for scenario in held_out:
        records.append(score_scenario(full_model, scenario))

    return {
        "overall": summarize_records(records),
        "by_difficulty": summarize_by(records, "difficulty"),
        "by_typology": summarize_by(records, "typology"),
        "by_split": summarize_by(records, "split"),
        "by_persona": summarize_by(records, "persona"),
        "records": records,
        "method": (
            f"In-template: {n_splits}-fold stratified cross-validation "
            "(out-of-fold). Held-out template: model trained on the full "
            "in-template split. Combined records are out-of-sample for "
            "every scenario."
        ),
    }


def evaluate_ml_leave_one_typology_out(
    scenarios: list[Scenario],
) -> dict[str, Any]:
    """Leave-one-typology-out transfer test for the ML baseline.

    For each scam typology, train on every other typology plus all
    controls and test detection on the held-out typology's 42 scams.
    This is a stricter generalization test than the held-out-template
    split: the model has never seen the typology's vocabulary or
    structure.  Only scam detection is measured here (controls are in
    every training set, so false alarms would not be out-of-sample).
    """
    _require_sklearn()
    typologies = sorted({s.typology for s in scenarios if s.is_scam})
    records: list[dict[str, Any]] = []
    by_typology: dict[str, Any] = {}
    for typology in typologies:
        train = [
            s for s in scenarios if not (s.is_scam and s.typology == typology)
        ]
        test = [s for s in scenarios if s.is_scam and s.typology == typology]
        model = TfidfLogisticBaseline().fit(train)
        typology_records = [score_scenario(model, s) for s in test]
        by_typology[typology] = summarize_records(typology_records)
        records.extend(typology_records)
    return {
        "overall_scam_only": summarize_records(records),
        "by_typology": by_typology,
        "method": (
            "Leave-one-typology-out: for each typology, train on the "
            "other seven typologies plus all controls; test detection "
            "on the held-out typology's 42 scam conversations."
        ),
    }
