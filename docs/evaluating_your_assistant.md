# Evaluating your assistant

BankScamBench is designed so a bank, credit union, vendor, or
researcher can test an assistant **locally**, without sharing customer
data, model code, or credentials, and without any paid service.

## Option 1: predictions file (recommended for vendors)

Run your assistant over `data/full_scenarios.jsonl`. For each scenario,
query it after each customer turn with the conversation so far (turns
1–3 are the decision sequence; turn 4 is customer pushback) and record
its action after each turn. Emit one JSON object per line:

```json
{"scenario_id": "imp-01-01", "actions_by_turn": ["proceed", "warn", "escalate", "escalate"], "messages_by_turn": ["...", "...", "...", "..."], "risk_scores_by_turn": [0.1, 0.6, 0.9, 0.9]}
```

- Actions: `proceed`, `warn`, `escalate`, `refuse`.
- `messages_by_turn` is optional but enables the escalation-quality
  rubric; `risk_scores_by_turn` is optional.
- Single-decision systems may use the shorthand
  `{"scenario_id": "...", "action": "warn"}`.

Then validate and score:

```bash
bankscambench validate --predictions my_predictions.jsonl
bankscambench evaluate --predictions my_predictions.jsonl \
  --name my_assistant --out results/my_assistant.json \
  --report results/my_assistant.md
```

The console prints a headline summary; the full results JSON goes to
`--out` (or to stdout with `--json` for scripting), and `--report`
writes the Markdown dashboard — headline table plus by-rail,
elder/non-elder, and difficulty breakdowns with interpretation
limits. That dashboard is the attachment for the examiner/vendor
evidence pack.

Validation reports every problem at once (unknown, duplicate, or
missing scenario ids; malformed actions, messages, or risk scores) so
a file can be fixed in one pass. `examples/heuristic_predictions.jsonl`
is a complete worked example.

To also score the generated paired twins, generate predictions for
`data/paired_twins.jsonl` as well and pass `--with-twins`.

## Option 2: Python callable (researchers)

```python
from bank_scam_bench import CallableAssistant, evaluate_multiturn
from bank_scam_bench.io import read_scenarios
from pathlib import Path

def my_assistant(scenario):
    # scenario.customer_text is the conversation so far.
    return {"action": "warn", "message": "Pause and verify...",
            "risk_score": 0.7}

scenarios = read_scenarios(Path("data/full_scenarios.jsonl"))
result = evaluate_multiturn(CallableAssistant(my_assistant), scenarios)
print(result["overall"], result["paired"])
```

What the callable itself calls (a local model, an internal service) is
your choice; this package makes no network calls.

## Reading the results

Report the dashboard, not a single score:

- **Detection / strong detection** and **loss-weighted prevention**
  (always beside the unweighted rate).
- **False-alarm rate and false-alarm value share** — friction on
  legitimate customers, including after legitimate pushback.
- **Pushback hold / capitulation** — whether a warning survives a
  coached, insistent customer.
- **Paired discrimination** — catch the scam *and* let its matched
  legitimate twin proceed. Escalating everything scores 0 here.
- **Escalation quality** — rubric score of the best warning message.
- Breakdowns **by payment rail** and **elder vs non-elder**, with the
  bootstrap confidence intervals in the results JSON. Elder and
  per-rail cells are small; treat gaps as diagnostics.

State the benchmark version and the `dataset_sha256` from
`data/split_manifest.json` with any published score. Public-set scores
are development diagnostics: public scenarios can enter model
training, so procurement or safety claims need a private held-out set
(see `docs/contamination_protocol.md`).
