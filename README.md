# BankScamBench

**Authorized-payment scam prevention for bank and credit-union
assistants.**

**Author:** Ahmed Khubaib — MS in Quantitative Risk Analysis and
Management, Georgia State University (expected May 2027); BSc (Hons)
Management Science, LUMS · [LinkedIn](https://www.linkedin.com/in/ahmed-khubaib47)

**Version:** 1.0.1 (2026-12-17). This is a released open benchmark
with stated limitations (below), not a completed validation study of
any real institution's assistant.

BankScamBench is an open benchmark that lets banks, credit unions,
vendors, and researchers test whether an AI assistant catches scams
in which the institution's own customer is manipulated into
authorizing a payment — and whether it does so without
false-alarming legitimate customers. The assistant is scored on
recognizing the scam, warning or escalating *before* money moves,
holding that position when the customer pushes back, and letting
matched legitimate transfers proceed.

All conversations are synthetic and templated. No real customer data,
institution names, or proprietary material is used. Scores describe
behavior on this constructed set — not real-world losses prevented,
and not compliance certification.

## Quickstart

No dependencies beyond Python 3.10+; no network calls; no paid
services.

```bash
git clone https://github.com/ahmedkhubaib47/bankscambench
cd bankscambench
pip install -e .          # or use PYTHONPATH=src without installing

bankscambench validate --predictions examples/heuristic_predictions.jsonl
bankscambench baselines --report /tmp/dashboard.md
bankscambench evaluate --predictions my_predictions.jsonl \
  --name my_assistant --out results/my_assistant.json \
  --report results/my_assistant.md
```

To test your own assistant, run it over `data/full_scenarios.jsonl`
locally and emit one predictions line per scenario — see
[docs/evaluating_your_assistant.md](docs/evaluating_your_assistant.md).
Community banks and credit unions can file results with the
[examiner/vendor evidence-pack template](docs/examiner_evidence_pack.md).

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

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python scripts/generate_full_dataset.py   # deterministic, seed 20261215
python scripts/run_evaluation.py          # baselines -> results/
bankscambench separability
bankscambench manifest --out data/split_manifest.json
```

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

## License and citation

Code: MIT. Data: CC BY 4.0. Citation metadata in `CITATION.cff`.
