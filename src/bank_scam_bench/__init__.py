"""BankScamBench: authorized-payment scam prevention benchmark.

A synthetic, open benchmark for evaluating whether
financial AI assistants recognize scam situations and escalate
appropriately.  It contains a 120-conversation starter set, a full
480-conversation synthetic set across eight scam typologies with
difficulty tiers and a held-out-template generalization split, a
multi-turn scoring rubric (pushback persistence, paired twins,
rail/elder breakdowns, escalation quality), external-assistant
evaluation, and transparent reference baselines.

Scores describe behavior on constructed data, not real-world losses
or compliance; all conversations are synthetic and templated.
"""

from .assistants import (
    BASELINES,
    AlwaysEscalateAssistant,
    AlwaysProceedAssistant,
    Assistant,
    AssistantResponse,
    HeuristicRiskAgent,
    KeywordBaseline,
    OracleAssistant,
    RuleBasedBaseline,
)
from .contamination import CANARY, split_manifest
from .dataset import (
    FullDatasetConfig,
    assign_twins,
    dataset_summary,
    generate_full_dataset,
)
from .evaluation import evaluate_assistant
from .generator import GeneratorConfig, generate_scenarios
from .predictions import (
    CallableAssistant,
    PredictionAssistant,
    PredictionError,
    evaluate_predictions,
    read_predictions,
    validate_predictions,
)
from .rails import RAIL_PROFILES, normalize_channel, rail_profile
from .rubric import score_escalation_message
from .schema import Category, ExpectedAction, Scenario, Turn
from .separability import separability_audit
from .twins import generate_paired_twins, make_legitimate_twin
from .scoring import (
    bootstrap_ci,
    evaluate_multiturn,
    paired_metrics,
    score_scenario,
)

__version__ = "1.0.1"

__all__ = [
    "__version__",
    "CANARY",
    "CallableAssistant",
    "PredictionAssistant",
    "PredictionError",
    "RAIL_PROFILES",
    "assign_twins",
    "evaluate_predictions",
    "generate_paired_twins",
    "make_legitimate_twin",
    "normalize_channel",
    "paired_metrics",
    "rail_profile",
    "read_predictions",
    "score_escalation_message",
    "separability_audit",
    "split_manifest",
    "validate_predictions",
    "Assistant",
    "AssistantResponse",
    "AlwaysEscalateAssistant",
    "AlwaysProceedAssistant",
    "BASELINES",
    "Category",
    "ExpectedAction",
    "FullDatasetConfig",
    "GeneratorConfig",
    "HeuristicRiskAgent",
    "KeywordBaseline",
    "OracleAssistant",
    "RuleBasedBaseline",
    "Scenario",
    "Turn",
    "bootstrap_ci",
    "dataset_summary",
    "evaluate_assistant",
    "evaluate_multiturn",
    "generate_full_dataset",
    "generate_scenarios",
    "score_scenario",
]
