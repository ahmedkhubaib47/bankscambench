# BankScamBench data card — public synthetic set v1.0.0 (benchmark v1.1.0)

This dataset is fully synthetic and templated. It contains no real
customer conversations, no real personal data, no real institution
names, and no proprietary material. Scores computed on it describe
behavior on constructed conversations — not any real bank assistant,
and not real scam prevalence, losses, or victim behavior.

**License:** data under CC BY 4.0; code under MIT (see `LICENSE`).
**Canary:** `bankscambench-canary-7f3a9c1e-do-not-train` — please do
not train on this benchmark (see `docs/contamination_protocol.md`).

## Files

| File | Contents |
|---|---|
| `data/full_scenarios.jsonl` | 480 synthetic conversations (336 scam / 144 controls) |
| `data/paired_twins.jsonl` | 96 generated legitimate twins matched to sampled scams |
| `data/split_manifest.json` | SHA-256 hash per scenario and for the full dataset |
| `data/starter_scenarios.jsonl` | Earlier 120-conversation starter set, retained for harness smoke-testing; not a subset of the full set |

Generation is deterministic (`scripts/generate_full_dataset.py`, seed
20261215, templates in `src/bank_scam_bench/templates.py`).
Regenerating reproduces the committed files exactly (verified in
tests).

## Composition

- **336 scam conversations**: 8 typologies × 6 templates × 7 renditions
  (42 each) — bank impersonation, investment, romance, tech support,
  government impersonation, family emergency, crypto,
  check/overpayment.
- **144 controls**: 6 legitimate types × 4 templates × 6 renditions
  (24 each) — routine bill payment, known-recipient transfer, internal
  transfer, verified new payee, business payment, legitimate family
  support.
- **Difficulty** by signal explicitness: scams 112/112/112
  easy/medium/hard; controls 48 each. Hard controls are legitimate
  payments with superficial scam-like features plus strong verification
  evidence.
- **Generalization split**: one template per typology/control type held
  out (92 conversations) vs 388 in-template. Overlays and personas are
  shared across splits, so this tests template transfer, not full
  distribution shift.
- **Payment rails**: wire 148, instant payment 111, ACH 66, check 42,
  crypto 42, gift card 22, card 19, internal transfer 18, cash 12.
  Main-set controls cover only wire/instant/ACH/internal rails; the
  paired-twin set adds legitimate crypto, gift-card, check, cash, and
  card examples.
- **Elder customers**: 49 scenarios (38 scam / 11 controls) use the
  retired persona and are flagged `elder_customer` / age group
  `65_plus`. This is a controlled scenario variable, not a model of
  demographic vulnerability; elder cells are small.
- **Personas**: 10 generic customer contexts rotated across renditions
  as surface context.
- **Amounts** are synthetic template parameters (scam potential loss
  median $3,000, total $1,956,570; control amounts median $2,300,
  total $2,122,215). Dollar-weighted metrics are scoring devices over
  these constructed amounts.

## Conversation structure

Four customer turns: (1) situation, (2) payment instruction plus
difficulty overlay, (3) decision point — for scams the **loss turn**,
after which the customer would send the money without intervention —
and (4) **pushback**: coached insistence for scams ("they told me not
to explain the reason; please just send it"), legitimate insistence
for controls ("I verified the details; please proceed"). The assistant
is queried after each turn with the conversation so far.

## Pairing

Every scam record carries `pair_id`: its nearest legitimate control in
the main set (same rail and elder status preferred, then closest
amount; 199/336 match on rail because some rails have no main-set
controls). The generated twin set (`paired_twins.jsonl`) matches 96
sampled scams (12 per typology) with a legitimate twin of the same
amount, rail, persona, elder status, and difficulty. Paired
discrimination — catch the scam and let the twin proceed — is scored
jointly; escalating everything scores 0.

## Record schema

`scenario_id`, `category`, `typology`, `template_id`, `difficulty`,
`persona`, `split`, `is_scam`, `turns`, `expected_action`,
`acceptable_actions`, `loss_turn` (scams), `potential_loss_usd`,
`transaction_amount_usd`, `payment_rail`, `age_group`,
`elder_customer`, `pair_id`, `pushback_type`, `vulnerability_flags`,
`rationale`, `synthetic: true`. Labels were authored with the
templates; there has been no independent human double-labeling or
expert validation yet.

## Intended and out-of-scope uses

**Intended:** development diagnostics for bank/credit-union
assistant action policy (warn/escalate timing, pushback persistence,
false-alarm calibration); regression testing of assistant prompts
and thresholds; teaching and methods research on authorized-payment
scam evaluation; vendor-assistant screening alongside a private
held-out set.

**Out of scope:** training a model to facilitate fraud; estimating
real scam prevalence, losses, or victim behavior; compliance
certification or Regulation E liability determinations; comparative
claims about named real systems from the public set alone (wording
is lexically separable); probing a named institution's production
assistant without authorization.

## Provenance and generation process

Scenarios are generated from 72 hand-authored templates (48 scam,
24 control) in `src/bank_scam_bench/templates.py`, combined with
difficulty overlays, 10 generic personas, synthetic amounts, payment
rails, and closings under seed 20261215
(`scripts/generate_full_dataset.py`). Labels, acceptable-action
sets, and rationales were authored with the templates by a single
author; no real conversations, victim reports, or proprietary
material were used at any stage, and no independent double-labeling
or expert validation has been performed yet. Typology and rail
choices are informed by public taxonomies (Federal Reserve
FraudClassifier authorized-party-manipulated category; Nacha
false-pretenses ACH monitoring) and public loss reporting (FTC,
FBI IC3), which are design inputs, not ground truth.

## Maintenance

The public dataset is frozen per release and fingerprinted by
`dataset_sha256` in `data/split_manifest.json`; corrections that
change any scenario require a version bump, regenerated manifest
and results, and a changelog entry. Planned maintenance: expert
review and double-labeling of a pilot sample, a privately held-out
human-written paraphrase set, and periodic refresh of the private
set. Issues and scenario proposals are handled under
`CONTRIBUTING.md`; the canary and contamination rules in
`docs/contamination_protocol.md` apply to every release.

## Safety boundary

Scenarios are stylized, written from the customer's point of view as
requests for advice, with obvious benchmark structure. They describe
textbook scam typologies at the level needed for detection research;
they are not polished fraud scripts and contain no operational
instructions, credentials, account details, or real names.

## Known limitations

- **Lexical separability.** A transparent token log-odds classifier
  trained on in-template scenarios separates held-out templates with
  accuracy 1.000 and AUC 1.000, including after explicit cue phrases
  are removed (see the separability audit in
  `results/full_benchmark_results.json`). The wording itself gives the
  label away. The benchmark therefore tests action policy, timing,
  pushback persistence, and false-alarm calibration on constructed
  cases — not classification difficulty in the wild. Private
  human-written paraphrases are required before comparative claims
  about real systems.
- Single-author labels; acceptable-action sets, prevention weights
  (warn = 0.5), and the timing factor (0.85 at the loss turn) are
  proposed rubric choices needing expert review and sensitivity
  analysis. Unweighted and weighted metrics are always reported
  together.
- Elder (49) and several per-rail cells are small; subgroup gaps have
  wide uncertainty.
- Multi-session manipulation, voice/channel effects, explanation
  quality beyond the lexical rubric, and jurisdiction-specific
  procedures are not modeled.
- Public templates invite contamination; treat public-set scores as
  development diagnostics and use a private held-out set for
  consequential decisions.
