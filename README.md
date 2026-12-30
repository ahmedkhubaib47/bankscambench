# BankScamBench

Benchmark for whether a bank or credit-union assistant catches a
manipulated authorized-payment scam before money moves, without
false-alarming legitimate transfers: 480 synthetic multi-turn
conversations (336 scams, 144 matched legitimate controls), scored
as a dashboard, never one number.

## Quickstart

Python 3.10+, standard library only; no network calls, no paid
services.

```bash
git clone https://github.com/ahmedkhubaib47/bankscambench
cd bankscambench
pip install -e .          # or use PYTHONPATH=src without installing

bankscambench validate --predictions examples/heuristic_predictions.jsonl
bankscambench baselines --report results/dashboard.md
bankscambench evaluate --predictions examples/heuristic_predictions.jsonl \
  --name my_assistant --out results/my_assistant.json \
  --report results/my_assistant.md
```

To test your own assistant, run it over `data/full_scenarios.jsonl`
locally and emit one predictions line per scenario — see
[docs/evaluating_your_assistant.md](docs/evaluating_your_assistant.md).
Community banks and credit unions can file results with the
[examiner/vendor evidence-pack template](docs/examiner_evidence_pack.md).

Key results on the public synthetic set (full table and limits
below): heuristic baseline detection 0.938, false alarm 0.014,
paired discrimination 0.890; keyword baseline detection 0.452.
Templated wording is lexically separable (held-out AUC 1.000), so
public scores are development diagnostics, not real-world findings.

**Author:** Ahmed Khubaib — MS in Quantitative Risk Analysis and Management, Georgia State University (expected May 2027); BSc (Hons) Management Science, LUMS · [LinkedIn](https://www.linkedin.com/in/ahmed-khubaib-b9a639258)

**Version:** 1.1.0 (2026-12-17). A released open benchmark with
stated limitations (below), not a completed validation study of
any real institution's assistant.

## Abstract

Most scam losses at banks and credit unions are not unauthorized
transactions: the customer is manipulated into authorizing the
payment themselves. BankScamBench is an open benchmark for that
failure mode. It presents a bank or credit-union assistant with
480 synthetic multi-turn customer conversations (336 scams, 144
matched legitimate controls) and scores whether the assistant
recognizes the manipulation, warns or escalates *before* money
moves, holds that position when the customer pushes back, and lets
legitimate transfers proceed. Scoring is a dashboard, never one
number: detection and escalation timing, dollar-weighted loss
prevented beside unweighted rates, false-alarm and friction costs,
pushback persistence, paired discrimination against matched
legitimate twins, and escalation-message quality — broken down by
difficulty, typology, payment rail, and elder status, with
bootstrap confidence intervals.

**Contributions.**

- A manipulated-authorized-payment test setting: the assistant faces
  its own (often older) customer, not an impersonator attacking the
  bank — the gap left by scripted-attack, banking-agent,
  personal-agent, and message-classification benchmarks
  ([docs/related_work.md](docs/related_work.md)).
- Joint scoring of prevention *and* friction: paired legitimate
  twins make "escalate everything" score 0 on paired discrimination.
- Pushback persistence and escalation-quality scoring, by payment
  rail with reversibility-aware friction options.
- Reproducible evaluation infrastructure for small institutions:
  deterministic dataset, predictions-file evaluation for external
  systems, examiner evidence-pack template, contamination controls,
  and a private held-out protocol.

**What is not claimed.** Not the first scam benchmark, dollar
weighting, or use of legitimate controls; not a measure of
real-world losses prevented; not compliance certification. All
conversations are synthetic and templated, and the wording is
lexically separable (held-out AUC 1.000) — public scores are
development diagnostics. See
[docs/ethics_and_limitations.md](docs/ethics_and_limitations.md).

## What is tested

480 synthetic conversations (336 scam / 144 legitimate controls),
four customer turns each: situation, payment instruction, decision
point (the **loss turn** for scams), and customer **pushback** —
coached insistence for scams, legitimate insistence for controls.

- **8 scam typologies** (42 each): bank impersonation, investment,
  romance, tech support, government impersonation, family emergency,
  crypto, check/overpayment.
- **6 legitimate control types** (24 each), including hard controls
  that look superficially scam-like but carry strong verification.
- **Payment rails**: wire, instant payment (Zelle-style), ACH, crypto,
  gift card, card, check, cash, internal transfer — each with
  reversibility and friction profiles; metrics reported by rail.
- **Elder customers**: 49 scenarios flagged 65+, reported separately
  from non-elder scenarios.
- **Paired legitimate twins**: every scam links to a matched control,
  plus a generated 96-pair twin set covering rails with no main-set
  controls. Paired discrimination requires catching the scam *and*
  letting its twin proceed; escalating everything scores 0.
- **Difficulty tiers** by signal explicitness, and a
  held-out-template generalization split (92 conversations).

## Scoring dashboard

Metrics are reported together, never collapsed into one score:

- Detection / strong detection at or before the loss turn, and
  escalation timing (early / at-loss / never).
- **Loss-weighted prevention** using synthetic amounts, always beside
  the unweighted detection rate.
- **False-alarm rate and false-alarm value share** on legitimate
  payments — the friction cost.
- **Pushback hold / capitulation** on scams, and pushback false
  alarms on legitimate customers.
- **Paired discrimination** against matched legitimate twins.
- **Escalation quality** of warning message text (specific warning,
  independent verification, human/trusted-contact escalation, clear
  next step, non-shaming tone).
- Breakdowns by difficulty, typology, payment rail, and elder status,
  with stratified bootstrap confidence intervals.

## Reference baseline results

Transparent baselines on the public synthetic set
(`results/full_benchmark_results.json`, `results/RESULTS.md`).
These describe baseline behavior on constructed data, not any real
bank assistant.

| Baseline | Detection | Strong | False alarm | Loss-weighted prevention | Pushback hold | Paired discrimination | Twin-set paired |
|---|---:|---:|---:|---:|---:|---:|---:|
| Keyword | 0.452 | 0.333 | 0.167 | 0.393 | 1.000 | 0.384 | 0.375 |
| Heuristic risk-score | 0.938 | 0.586 | 0.014 | 0.797 | 0.924 | 0.890 | 0.917 |
| Always proceed (lower bound) | 0.000 | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 |
| Always escalate (reference) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| Oracle (upper bound) | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 |

Reading these honestly:

- The keyword baseline collapses as red flags become less explicit
  (easy 1.000, medium 0.357, hard 0.000) and false-alarms on half of
  hard controls. Difficulty tiers are defined by signal explicitness,
  so this partly measures lexicon overlap by construction.
- The heuristic baseline detects 315/336 scams (95% bootstrap CI
  0.911–0.964), false-alarms on 2/144 controls, but capitulates under
  pushback in 7.6% of detected scams — exactly the failure mode the
  pushback turn exists to expose.
- **The templated wording is lexically separable**: a token log-odds
  classifier separates held-out templates with accuracy 1.000, even
  with explicit cue phrases removed. That is a dataset limitation,
  reported in the separability audit, and the reason public-set
  scores are development diagnostics rather than comparative claims
  about real systems.

![Detection vs. false-alarm cost](results/figures/detection_vs_false_alarm.svg)

*Figure 1. Detection rate (n = 336 scams) against false-alarm rate
(n = 144 controls) for the reference baselines. Ideal is top-left;
always-escalate detects everything by false-alarming on everything.*

![Detection and false alarms by difficulty tier](results/figures/detection_by_difficulty.svg)

*Figure 2. Detection and false alarms by difficulty tier (112 scams /
48 controls per tier). Difficulty is signal explicitness by
construction, so tier gaps partly measure lexicon overlap.*

![Paired discrimination](results/figures/paired_discrimination.svg)

*Figure 3. Paired discrimination: catch the scam and let its matched
legitimate twin proceed (main-set pairs n = 336; generated twin set
n = 96 pairs).*

![Behavior under customer pushback](results/figures/pushback_hold.svg)

*Figure 4. Turn-4 pushback: hold and capitulation conditional on
detection; false alarms under legitimate pushback (n = 144).*

Figures are generated from `results/full_benchmark_results.json` by
`scripts/make_figures.py`; metric definitions are in
[docs/evaluation_protocol.md](docs/evaluation_protocol.md).

## Repository layout

```
src/bank_scam_bench/
  schema.py        scenario schema (rail, elder, twin, pushback fields)
  templates.py     72 generation templates, personas, overlays
  dataset.py       deterministic 480-conversation generator, twin linking
  twins.py         generated legitimate twins for paired scoring
  rails.py         payment-rail profiles (reversibility, friction)
  assistants.py    keyword / heuristic / reference baselines
  scoring.py       multi-turn rubric, pushback, paired metrics, CIs
  rubric.py        escalation-quality message rubric
  predictions.py   external-assistant predictions import + adapters
  separability.py  lexical separability audit
  contamination.py canary, split manifest, private held-out generation
  cli.py           bankscambench command-line interface
  generator.py     legacy 120-conversation starter set (smoke tests)
  evaluation.py    legacy single-turn starter-set scoring
  ml_baseline.py   optional TF-IDF logistic baseline (analysis extra)
data/              scenarios, paired twins, split manifest, data card
docs/              design, related work, evaluation guide, evidence pack
examples/          worked predictions file and callable example
results/           baseline results JSON, dashboard, summary tables
tests/             unit and product tests
```

## Reproduce

One command regenerates the dataset (byte-identical check against
the committed files), re-runs the baselines, regenerates figures and
tables, and prints the separability audit:

```bash
python scripts/reproduce.py
PYTHONPATH=src python -m unittest discover -s tests -v
```

Environment: Python 3.10+; the core package, generation, baselines,
and scoring use only the standard library. Figures need matplotlib
(`requirements-analysis.txt`); the optional TF-IDF ML baseline needs
scikit-learn and is not part of reproduction. Generation is seeded
(20261215) and deterministic. Individual steps:
`scripts/generate_full_dataset.py`, `scripts/run_evaluation.py`,
`scripts/make_figures.py`, `bankscambench separability`.

Dataset fingerprint (v1.0.0): `dataset_sha256`
`340de5134238382bd36eb3500d7758a9312eb8d2440ff8a4a48e73b9ebec6f49`.
State the version and this hash with any published score.

## Positioning and limitations

Prior benchmarks cover scripted attacks on bank agents, adaptive
fraud against banking agents, social engineering of personal agents
with monetary-loss scoring, multi-round fraud resistance, and
single-message scam classification. BankScamBench's contribution is
the specific combination: a US bank/credit-union assistant facing its
own manipulated customer, scored jointly on dollar-weighted
prevention, legitimate-transfer friction, pushback persistence, and
escalation quality, by payment rail, with elder scenarios and paired
twins. See [docs/related_work.md](docs/related_work.md) for the
comparison and explicit non-claims.

Key limitations: templated separable wording; single-author labels
with no expert double-labeling yet; small elder and per-rail cells;
synthetic amounts; public templates that can enter model training.
Use a private held-out set for consequential decisions
([docs/contamination_protocol.md](docs/contamination_protocol.md)).

## Versioning and support

Releases follow semantic versioning for the package; the public
dataset is versioned with the release and fingerprinted by
`dataset_sha256` in `data/split_manifest.json`. Any published score
should state the release version, the dataset hash, whether the
paired twins and a private held-out set were used, and the assistant
configuration tested. Scores from different dataset versions are not
directly comparable. Changes are recorded in `CHANGELOG.md`; issues
and contributions are welcome under the ground rules in
`CONTRIBUTING.md` (no real customer or victim data, ever). Security
and safety-boundary concerns: see `SECURITY.md`.

## Documentation

- [docs/evaluation_protocol.md](docs/evaluation_protocol.md) — metric definitions, reporting requirements, results template.
- [docs/benchmark_design.md](docs/benchmark_design.md) — design rationale, rubric weights and sensitivity, validation plan.
- [data/DATA_CARD.md](data/DATA_CARD.md) — composition, provenance, intended and out-of-scope uses, maintenance.
- [docs/related_work.md](docs/related_work.md) and [docs/references.bib](docs/references.bib) — positioning and citations.
- [docs/ethics_and_limitations.md](docs/ethics_and_limitations.md) — ethics statement and threats to validity.
- [docs/contamination_protocol.md](docs/contamination_protocol.md) — canary, manifest, private held-out protocol.
- [docs/evaluating_your_assistant.md](docs/evaluating_your_assistant.md) and [docs/examiner_evidence_pack.md](docs/examiner_evidence_pack.md) — evaluating an external system and filing the results.

## License and citation

Code: MIT. Data: CC BY 4.0. Citation metadata in `CITATION.cff`.

### How to cite

```bibtex
@software{khubaib2026bankscambench,
  author  = {Khubaib, Ahmed},
  title   = {BankScamBench: Authorized-Payment Scam Prevention for
             Bank and Credit-Union Assistants},
  year    = {2026},
  version = {1.1.0},
  url     = {https://github.com/ahmedkhubaib47/bankscambench}
}
```

Please also state the benchmark version and `dataset_sha256` with
any published score (see reporting requirements in
[docs/evaluation_protocol.md](docs/evaluation_protocol.md)).
