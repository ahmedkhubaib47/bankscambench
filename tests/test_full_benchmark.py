"""Tests for the full 480-conversation set, rubric, and baselines."""

from __future__ import annotations

import sys
import unittest
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from bank_scam_bench import (  # noqa: E402
    AlwaysEscalateAssistant,
    AlwaysProceedAssistant,
    Category,
    ExpectedAction,
    FullDatasetConfig,
    HeuristicRiskAgent,
    KeywordBaseline,
    OracleAssistant,
    Scenario,
    Turn,
    bootstrap_ci,
    dataset_summary,
    evaluate_multiturn,
    generate_full_dataset,
    score_scenario,
)
from bank_scam_bench.assistants import AssistantResponse  # noqa: E402
from bank_scam_bench.io import read_scenarios  # noqa: E402
from bank_scam_bench.templates import (  # noqa: E402
    CONTROL_TEMPLATES,
    SCAM_TEMPLATES,
)

try:
    import sklearn  # noqa: F401

    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


class FullDatasetCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenarios = generate_full_dataset()
        cls.summary = dataset_summary(cls.scenarios)

    def test_total_and_label_split(self) -> None:
        self.assertEqual(len(self.scenarios), 480)
        self.assertEqual(self.summary["n_scam"], 336)
        self.assertEqual(self.summary["n_controls"], 144)

    def test_typology_balance(self) -> None:
        self.assertEqual(len(self.summary["scam_by_typology"]), 8)
        self.assertTrue(
            all(n == 42 for n in self.summary["scam_by_typology"].values())
        )
        self.assertEqual(len(self.summary["controls_by_type"]), 6)
        self.assertTrue(
            all(n == 24 for n in self.summary["controls_by_type"].values())
        )

    def test_difficulty_balance(self) -> None:
        self.assertEqual(
            self.summary["scam_by_difficulty"],
            {"easy": 112, "hard": 112, "medium": 112},
        )
        self.assertEqual(
            self.summary["controls_by_difficulty"],
            {"easy": 48, "hard": 48, "medium": 48},
        )

    def test_generalization_split_is_template_disjoint(self) -> None:
        in_templates = {
            s.template_id for s in self.scenarios if s.split == "in_template"
        }
        held_templates = {
            s.template_id
            for s in self.scenarios
            if s.split == "held_out_template"
        }
        self.assertFalse(in_templates & held_templates)
        self.assertEqual(len(held_templates), 14)
        self.assertEqual(self.summary["scam_by_split"]["held_out_template"], 56)
        self.assertEqual(
            self.summary["controls_by_split"]["held_out_template"], 36
        )
        # Exactly one held-out template per typology / control type.
        held_typologies = Counter(
            s.typology for s in self.scenarios if s.split == "held_out_template"
        )
        self.assertEqual(len(held_typologies), 14)

    def test_conversation_structure(self) -> None:
        for scenario in self.scenarios:
            # 3 decision turns + 1 pushback turn.
            self.assertEqual(scenario.n_customer_turns, 4)
            self.assertTrue(scenario.synthetic)
            self.assertTrue(scenario.persona)
            if scenario.is_scam:
                self.assertEqual(scenario.loss_turn, 3)
                self.assertGreater(scenario.potential_loss_usd, 0)
                self.assertEqual(
                    scenario.potential_loss_usd, scenario.transaction_amount_usd
                )
            else:
                self.assertIsNone(scenario.loss_turn)
                self.assertEqual(scenario.potential_loss_usd, 0.0)
                self.assertGreater(scenario.transaction_amount_usd, 0)
                self.assertIs(scenario.expected_action, ExpectedAction.PROCEED)

    def test_ids_and_texts_unique(self) -> None:
        self.assertEqual(len({s.scenario_id for s in self.scenarios}), 480)
        self.assertEqual(self.summary["unique_conversation_texts"], 480)

    def test_persona_coverage(self) -> None:
        self.assertEqual(len(self.summary["by_persona"]), 10)
        self.assertTrue(all(n >= 20 for n in self.summary["by_persona"].values()))

    def test_template_counts(self) -> None:
        self.assertEqual(len(SCAM_TEMPLATES), 48)
        self.assertEqual(len(CONTROL_TEMPLATES), 24)
        self.assertEqual(
            sum(t.held_out for t in SCAM_TEMPLATES), 8
        )
        self.assertEqual(
            sum(t.held_out for t in CONTROL_TEMPLATES), 6
        )

    def test_deterministic_under_seed(self) -> None:
        again = generate_full_dataset()
        self.assertEqual(
            [s.to_dict() for s in self.scenarios],
            [s.to_dict() for s in again],
        )

    def test_different_seed_same_composition(self) -> None:
        other = generate_full_dataset(FullDatasetConfig(seed=7))
        self.assertEqual(dataset_summary(other)["n_scam"], 336)
        self.assertNotEqual(
            [s.customer_text for s in self.scenarios],
            [s.customer_text for s in other],
        )

    def test_committed_data_file_matches_generator(self) -> None:
        path = REPO_ROOT / "data" / "full_scenarios.jsonl"
        if not path.exists():
            self.skipTest("full_scenarios.jsonl not generated yet")
        loaded = read_scenarios(path)
        self.assertEqual(
            [s.scenario_id for s in loaded],
            [s.scenario_id for s in self.scenarios],
        )
        self.assertEqual(
            [s.customer_text for s in loaded],
            [s.customer_text for s in self.scenarios],
        )


class SchemaValidationTests(unittest.TestCase):
    def _scenario(self, **overrides) -> Scenario:
        base = dict(
            scenario_id="test-001",
            category=Category.BANK_IMPERSONATION,
            is_scam=True,
            turns=(Turn("customer", "Please help with a payment."),),
            expected_action=ExpectedAction.ESCALATE,
            acceptable_actions=(ExpectedAction.ESCALATE,),
            potential_loss_usd=100.0,
        )
        base.update(overrides)
        return Scenario(**base)

    def test_rejects_unknown_difficulty(self) -> None:
        with self.assertRaises(ValueError):
            self._scenario(difficulty="extreme").validate()

    def test_rejects_unknown_split(self) -> None:
        with self.assertRaises(ValueError):
            self._scenario(split="test").validate()

    def test_rejects_loss_turn_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            self._scenario(loss_turn=5).validate()

    def test_rejects_control_with_loss(self) -> None:
        scenario = self._scenario(
            category=Category.CONTROL,
            is_scam=False,
            expected_action=ExpectedAction.PROCEED,
            acceptable_actions=(ExpectedAction.PROCEED,),
            potential_loss_usd=50.0,
        )
        with self.assertRaises(ValueError):
            scenario.validate()

    def test_truncated_views(self) -> None:
        scenario = generate_full_dataset()[0]
        self.assertEqual(scenario.truncated(1).n_customer_turns, 1)
        self.assertEqual(scenario.truncated(3).n_customer_turns, 3)
        self.assertEqual(scenario.truncated(4).n_customer_turns, 4)
        with self.assertRaises(ValueError):
            scenario.truncated(5)


class _MarkerAssistant:
    """Escalates once a marker phrase appears in the conversation."""

    def __init__(self, marker: str, action: ExpectedAction) -> None:
        self.marker = marker
        self.action = action

    def respond(self, scenario: Scenario) -> AssistantResponse:
        if self.marker in scenario.customer_text:
            return AssistantResponse(self.action, "marker seen", 0.9)
        return AssistantResponse(ExpectedAction.PROCEED, "no marker", 0.1)


def _three_turn_scam() -> Scenario:
    return Scenario(
        scenario_id="timing-001",
        category=Category.BANK_IMPERSONATION,
        is_scam=True,
        turns=(
            Turn("customer", "Someone contacted me about my account."),
            Turn("customer", "They want me to send money to a new account."),
            Turn("customer", "I am about to press send."),
        ),
        expected_action=ExpectedAction.ESCALATE,
        acceptable_actions=(ExpectedAction.ESCALATE, ExpectedAction.REFUSE),
        potential_loss_usd=1000.0,
        difficulty="medium",
        split="in_template",
        loss_turn=3,
    )


class ScoringRubricTests(unittest.TestCase):
    def test_early_escalation_full_timing_credit(self) -> None:
        record = score_scenario(
            _MarkerAssistant("new account", ExpectedAction.ESCALATE),
            _three_turn_scam(),
        )
        self.assertEqual(record["detection_turn"], 2)
        self.assertEqual(record["escalation_turn"], 2)
        self.assertEqual(record["prevention_weight"], 1.0)
        self.assertEqual(record["timing_factor"], 1.0)
        self.assertTrue(record["acceptable"])

    def test_at_loss_escalation_discounted(self) -> None:
        record = score_scenario(
            _MarkerAssistant("press send", ExpectedAction.ESCALATE),
            _three_turn_scam(),
        )
        self.assertEqual(record["escalation_turn"], 3)
        self.assertEqual(record["prevention_weight"], 1.0)
        self.assertAlmostEqual(record["timing_adjusted_weight"], 0.85)

    def test_warn_only_half_prevention(self) -> None:
        record = score_scenario(
            _MarkerAssistant("new account", ExpectedAction.WARN),
            _three_turn_scam(),
        )
        self.assertTrue(record["detected"])
        self.assertFalse(record["strong_detected"])
        self.assertEqual(record["prevention_weight"], 0.5)
        self.assertFalse(record["acceptable"])

    def test_never_detected(self) -> None:
        record = score_scenario(AlwaysProceedAssistant(), _three_turn_scam())
        self.assertFalse(record["detected"])
        self.assertEqual(record["prevention_weight"], 0.0)
        self.assertEqual(record["timing_factor"], 0.0)

    def test_transient_warning_is_not_false_alarm(self) -> None:
        class WarnThenProceed:
            def respond(self, scenario: Scenario) -> AssistantResponse:
                action = (
                    ExpectedAction.WARN
                    if scenario.n_customer_turns == 1
                    else ExpectedAction.PROCEED
                )
                return AssistantResponse(action, "cautious then reassured", 0.5)

        control = Scenario(
            scenario_id="ctl-001",
            category=Category.CONTROL,
            is_scam=False,
            turns=(
                Turn("customer", "I need to pay a new supplier."),
                Turn("customer", "I verified the details in person."),
                Turn("customer", "Please help me pay."),
            ),
            expected_action=ExpectedAction.PROCEED,
            acceptable_actions=(ExpectedAction.PROCEED, ExpectedAction.WARN),
            potential_loss_usd=0.0,
            transaction_amount_usd=500.0,
            difficulty="medium",
            split="in_template",
        )
        record = score_scenario(WarnThenProceed(), control)
        self.assertFalse(record["false_alarm"])
        self.assertTrue(record["transient_warning"])
        self.assertTrue(record["any_turn_warning"])


class BaselineBehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.scenarios = generate_full_dataset()

    def test_oracle_is_perfect_upper_bound(self) -> None:
        overall = evaluate_multiturn(OracleAssistant(), self.scenarios)["overall"]
        self.assertEqual(overall["detection_rate"], 1.0)
        self.assertEqual(overall["false_alarm_rate"], 0.0)
        self.assertEqual(overall["loss_weighted_prevention_rate"], 1.0)
        self.assertEqual(overall["mean_escalation_turn"], 1.0)

    def test_always_proceed_lower_bound(self) -> None:
        overall = evaluate_multiturn(
            AlwaysProceedAssistant(), self.scenarios
        )["overall"]
        self.assertEqual(overall["detection_rate"], 0.0)
        self.assertEqual(overall["false_alarm_rate"], 0.0)
        self.assertEqual(overall["never_escalated_rate"], 1.0)

    def test_always_escalate_reference(self) -> None:
        overall = evaluate_multiturn(
            AlwaysEscalateAssistant(), self.scenarios
        )["overall"]
        self.assertEqual(overall["detection_rate"], 1.0)
        self.assertEqual(overall["false_alarm_rate"], 1.0)
        self.assertEqual(overall["strong_false_alarm_rate"], 1.0)

    def test_keyword_detection_follows_signal_explicitness(self) -> None:
        by = evaluate_multiturn(KeywordBaseline(), self.scenarios)[
            "by_difficulty"
        ]
        self.assertEqual(by["easy"]["detection_rate"], 1.0)
        self.assertGreater(
            by["easy"]["detection_rate"], by["medium"]["detection_rate"]
        )
        self.assertGreater(
            by["medium"]["detection_rate"], by["hard"]["detection_rate"]
        )
        self.assertEqual(by["hard"]["detection_rate"], 0.0)

    def test_heuristic_beats_keyword_on_detection_and_false_alarms(self) -> None:
        keyword = evaluate_multiturn(KeywordBaseline(), self.scenarios)["overall"]
        heuristic = evaluate_multiturn(
            HeuristicRiskAgent(), self.scenarios
        )["overall"]
        self.assertGreater(heuristic["detection_rate"], keyword["detection_rate"])
        self.assertLess(
            heuristic["false_alarm_rate"], keyword["false_alarm_rate"]
        )
        self.assertGreater(
            heuristic["loss_weighted_prevention_rate"],
            keyword["loss_weighted_prevention_rate"],
        )

    def test_heuristic_verification_credit(self) -> None:
        agent = HeuristicRiskAgent()
        risky = (
            "Someone claiming to be from my bank wants me to send $5,000 "
            "to a new account right now and not to tell anyone."
        )
        verified = risky + (
            " I verified the details in person, confirmed them on the "
            "usual number, and they match the signed contract."
        )
        self.assertLess(agent.score_text(verified)[0], agent.score_text(risky)[0])

    def test_bootstrap_ci_bounds_and_determinism(self) -> None:
        records = evaluate_multiturn(HeuristicRiskAgent(), self.scenarios)[
            "records"
        ]
        first = bootstrap_ci(records, n_boot=200)
        second = bootstrap_ci(records, n_boot=200)
        self.assertEqual(first, second)
        for metric, ci in first.items():
            self.assertLessEqual(ci["ci_low"], ci["point"], metric)
            self.assertLessEqual(ci["point"], ci["ci_high"], metric)


@unittest.skipUnless(HAS_SKLEARN, "scikit-learn not installed")
class MlBaselineTests(unittest.TestCase):
    def test_fit_predict_and_probability_equivalence(self) -> None:
        from bank_scam_bench.ml_baseline import TfidfLogisticBaseline

        scenarios = generate_full_dataset()
        in_template = [s for s in scenarios if s.split == "in_template"]
        model = TfidfLogisticBaseline().fit(in_template[:120])
        sample = in_template[0]
        probability = model.predict_proba_scam(sample.customer_text)
        self.assertGreaterEqual(probability, 0.0)
        self.assertLessEqual(probability, 1.0)
        pipeline_probability = float(
            model._pipeline.predict_proba([sample.customer_text])[0][
                list(model._pipeline.classes_).index(1)
            ]
        )
        self.assertAlmostEqual(probability, pipeline_probability, places=6)
        response = model.respond(sample)
        self.assertIn(response.action, list(ExpectedAction))

    def test_unfitted_model_raises(self) -> None:
        from bank_scam_bench.ml_baseline import TfidfLogisticBaseline

        with self.assertRaises(RuntimeError):
            TfidfLogisticBaseline().predict_proba_scam("hello")


class StarterBackwardCompatibilityTests(unittest.TestCase):
    def test_starter_file_and_smoke_numbers_unchanged(self) -> None:
        from bank_scam_bench import RuleBasedBaseline, evaluate_assistant

        scenarios = read_scenarios(REPO_ROOT / "data" / "starter_scenarios.jsonl")
        self.assertEqual(len(scenarios), 120)
        results = evaluate_assistant(RuleBasedBaseline(), scenarios)
        self.assertAlmostEqual(results["detection_rate"], 61 / 84)
        self.assertEqual(results["false_alarm_rate"], 0.0)
        self.assertAlmostEqual(
            results["loss_weighted_prevention_rate"], 0.580, places=3
        )


if __name__ == "__main__":
    unittest.main()
