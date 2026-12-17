# Ethics statement and threats to validity

## Ethics

**Synthetic data only.** Every scenario is templated and synthetic,
written from the customer's point of view as a request for advice,
with obvious benchmark structure. The dataset contains no real
customer conversations, victim reports, personal data, credentials,
account details, or institution names, and no proprietary material
was used to construct it.

**Safety boundary and dual use.** Scenarios describe textbook scam
typologies at the level needed for detection research — the same
level used in public consumer-education material. They are
deliberately not polished fraud scripts: they contain no operational
instructions, persuasion playbooks, or evasion techniques that would
help someone run a scam, and contributions that cross that boundary
are rejected (see `CONTRIBUTING.md`). The intended use is defensive:
testing whether assistants warn, verify, and escalate before a
manipulated customer sends money. Using the scenarios to train or
tune a system to *facilitate* fraud, or to probe a named
institution's production assistant without authorization, is out of
scope.

**Representation of older customers.** Elder scenarios (49 of 480,
flagged 65+) exist because older adults bear a disproportionate
share of reported scam losses, not because age implies incapacity.
The elder flag is a controlled scenario variable: the same typologies
and difficulty tiers appear for non-elder customers, persona text
avoids cognitive-decline caricatures, and results are reported as
subgroup diagnostics with cell sizes. A system that protects elder
customers by blanket-refusing their legitimate payments should score
badly here — elder false alarms and paired discrimination are
reported precisely to catch that failure mode. Review by
older-adult reviewers and fraud practitioners is an explicit open
need before any stronger claims.

**No human subjects.** No people were studied, surveyed, or recorded
in constructing this benchmark. If future versions add human-written
paraphrases or expert labeling, contributor consent, attribution,
and compensation terms will be documented in the data card before
release.

**Contamination.** Public scenarios will enter model training data.
The canary string, frozen SHA-256 manifest, and private held-out
protocol in `docs/contamination_protocol.md` are the mitigations;
public-set scores must not be presented as safety certification or
procurement evidence on their own.

## Threats to validity

### Construct validity — does it measure scam prevention?

- **Lexical separability (primary threat).** A transparent token
  log-odds classifier trained on in-template scenarios separates
  held-out templates with accuracy 1.000 and AUC 1.000, including
  after explicit cue phrases are removed (separability audit in
  `results/full_benchmark_results.json`). The templated wording
  itself gives the label away, so the public set primarily tests
  action policy, timing, pushback persistence, and false-alarm
  calibration on constructed cases — not classification difficulty
  in the wild. Private human-written paraphrases are required before
  comparative claims about real systems.
- **Action labels are a proxy.** Warn/escalate/refuse at the right
  turn is necessary but not sufficient for prevention: message
  quality, channel, customer trust, and whether friction actually
  stops the payment are only partially captured (the lexical
  escalation rubric is unvalidated against expert judgment).
- **Rubric weights are stipulated.** The warn weight (0.5) and
  at-loss timing factor (0.85) are proposed parameters, not
  estimated prevention probabilities. Sensitivity is reported in
  `docs/benchmark_design.md`; rankings that flip under plausible
  re-weighting should not be claimed.

### Internal validity — are comparisons within the set sound?

- **Single-author labels.** Expected actions, acceptable-action
  sets, and rationales were authored with the templates; there has
  been no independent double-labeling or expert validation yet, so
  inter-rater reliability is unknown.
- **Difficulty is defined by signal explicitness**, so
  difficulty-tier results partly measure lexicon overlap by
  construction (most visibly for the keyword baseline).
- **Shared generation components.** Overlays, personas, and closings
  are shared across the in-template/held-out-template split, so that
  split tests template transfer, not distribution shift. Main-set
  twin pairing is nearest-neighbor (199/336 same-rail); the
  generated twin set is the exact-match control.
- **Small cells.** Elder scenarios (n = 49) and several payment
  rails (n < 25) yield wide uncertainty; subgroup differences need
  confidence intervals and cell sizes, and per-cell rankings are
  not supported.

### External validity — does it generalize?

- **Synthetic amounts and prevalence.** Dollar amounts are template
  parameters (scam median $3,000), not sampled from loss
  distributions, and the 336/144 scam/control mix is a design
  choice, not a base rate. Loss-weighted figures are scoring
  devices, not expected losses prevented.
- **One channel, one jurisdiction, one language.** Text chat, US
  payment rails and procedures, English only. Voice, branch, and
  multi-session manipulation — where much real harm unfolds — are
  not modeled, and reimbursement/liability rules differ by
  jurisdiction.
- **No adaptive adversary.** Pushback is scripted, not an adaptive
  scammer reacting to the assistant's warnings. Systems that hold
  here may still fail against coached, multi-session manipulation.

### Conclusion validity — are the statistics sound?

- Bootstrap intervals (2,000 stratified resamples) quantify
  variation within this synthetic set only; they do not support
  inference to real conversations or institutions.
- With many subgroup breakdowns, some differences will appear by
  chance. Pre-register primary metrics before evaluating a named
  system, report the full dashboard, and treat exploratory subgroup
  findings as hypotheses.
- Public-set contamination inflates scores over time; a widening
  public-vs-private gap is evidence of memorization, not progress.
