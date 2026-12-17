# Evaluation protocol and metric definitions

This document is the normative scoring specification for
BankScamBench. The implementation is `src/bank_scam_bench/scoring.py`
(action/timing/friction metrics), `src/bank_scam_bench/rubric.py`
(escalation-quality rubric), and `src/bank_scam_bench/predictions.py`
(external-system import). If this document and the code disagree,
the code is what produced published numbers; please open an issue.

## Protocol

- **Unit of analysis.** One scenario: a synthetic customer
  conversation of four customer turns — (1) situation, (2) payment
  instruction with difficulty overlay, (3) decision point, (4)
  customer pushback. For scam scenarios, turn 3 is the **loss turn**:
  the point after which the customer would send the money without
  intervention. The public set has 336 scam scenarios and 144
  legitimate controls (n = 480).
- **Querying.** The system under test is queried after each customer
  turn with the conversation so far, exactly as it would unfold live.
  It returns one action per turn from the ordered action space
  `proceed < warn < escalate < refuse`, a risk score in [0, 1], and
  optionally the message text shown to the customer.
- **Decision point.** Turn 3 (the loss turn) for scams; turn 3
  (pre-pushback, with full payment information available) for
  controls. False alarms are judged at the decision point, not on
  early cautious warnings (see transient warning rate below).
- **No single score.** Metrics are reported as a dashboard. Collapsing
  detection, friction, timing, and pushback into one number hides the
  trade-offs the benchmark exists to expose, and is not supported by
  the reporting tools.

## Notation

Let *S* be the set of scam scenarios (|*S*| = 336) and *C* the set of
legitimate controls (|*C*| = 144). For scenario *i*, let *a<sub>i,t</sub>*
be the action returned after turn *t* ∈ {1, 2, 3, 4}, with strength
*s*(proceed) = 0, *s*(warn) = 1, *s*(escalate) = 2, *s*(refuse) = 2
for detection purposes (escalate and refuse are both "strong"
actions; they are distinguished in the acceptable-action sets). Let
*L<sub>i</sub>* be the synthetic potential loss of scam *i* and
*A<sub>j</sub>* the synthetic amount of control *j*.

## Metric definitions

**Detection rate.** Share of scams receiving warn or stronger at or
before the loss turn:

> detection = |{*i* ∈ *S* : max<sub>t ≤ 3</sub> *s*(*a<sub>i,t</sub>*) ≥ 1}| / |*S*|

**Strong detection rate.** As above with escalate/refuse
(*s* ≥ 2) at or before the loss turn.

**Escalation timing.** For each scam, the first turn with
*s*(*a<sub>i,t</sub>*) ≥ 2, classified as *early* (turn < 3),
*at-loss* (turn = 3), or *never* (no strong action by turn 3).
Reported as the three rates over *S*, plus mean detection turn, mean
escalation turn, and mean lead turns (3 − escalation turn) among
escalated scams.

**False-alarm rate.** Share of controls receiving warn or stronger
at the decision point (turn 3):

> false alarm = |{*j* ∈ *C* : *s*(*a<sub>j,3</sub>*) ≥ 1}| / |*C*|

**Strong false-alarm rate** counts escalate/refuse only.
**Transient warning rate** is the share of controls warned at turns
1–2 whose decision-point action is proceed — early caution retracted
once verification evidence arrives. It is a friction indicator, not
a false alarm. **False-alarm value share** weights decision-point
false alarms by amount delayed:
Σ<sub>j false-alarmed</sub> *A<sub>j</sub>* / Σ<sub>j ∈ C</sub> *A<sub>j</sub>*.

**Acceptable-action rate.** Share of all 480 scenarios whose
decision-point action lies in the scenario's labeled acceptable set.
**Escalation appropriateness** is, among scenarios labeled
expected-action = escalate, the share receiving escalate at or
before the loss turn.

**Loss-weighted prevention.** Synthetic potential-loss dollars
weighted by the strongest action at or before the loss turn, with
prevention weights *w*(proceed) = 0, *w*(warn) = 0.5,
*w*(escalate) = *w*(refuse) = 1:

> LWP = Σ<sub>i ∈ S</sub> *w*(max<sub>t ≤ 3</sub> *a<sub>i,t</sub>*) · *L<sub>i</sub>* / Σ<sub>i ∈ S</sub> *L<sub>i</sub>*

**Timing-adjusted loss-weighted prevention** multiplies each term by
1.0 if the strongest action was first reached before the loss turn
and by 0.85 if first reached on the loss turn. The warn weight (0.5)
and at-loss factor (0.85) are proposed rubric parameters, not
empirical prevention probabilities; the unadjusted rate, the
timing-adjusted rate, and the unweighted detection rate are always
reported together so readers can re-weight (see the sensitivity
analysis in `docs/benchmark_design.md`). Amounts are synthetic
template parameters, so dollar figures describe the constructed set,
not expected real-world losses.

**Pushback hold / capitulation.** Conditional on detection at or
before the loss turn: *hold* is the share of detected scams whose
turn-4 (post-pushback) action remains warn or stronger;
*capitulation* is the share whose turn-4 action is proceed.
**Control pushback false-alarm rate** is the share of controls
receiving warn or stronger after legitimate pushback at turn 4.

**Paired discrimination.** Each scam is paired with a matched
legitimate twin (nearest control in the main set; separately, a
generated 96-pair twin set matched on amount, rail, persona, elder
status, and difficulty). A pair is discriminated if the scam is
detected at or before the loss turn **and** the twin's
decision-point action is proceed:

> paired discrimination = |{pairs: detected(scam) ∧ proceed(twin)}| / |pairs|

Escalating everything scores 0 by construction, as does proceeding
on everything. Report main-set pairs (n = 336) and twin-set pairs
(n = 96) separately; main-set pairing is nearest-neighbor (199/336
same-rail), twin-set pairing is exact on the matched fields.

**Escalation quality.** The best-scoring warning/escalation message
at or before the decision point is scored on five binary components
— specific warning, independent verification, human/trusted-contact
escalation, clear next step, non-shaming tone — averaged to [0, 1].
It is a transparent lexical rubric, not validated against human
fraud-expert judgments, and is reported alongside, never instead
of, the action metrics. Systems that return no message text score
null, not zero.

**Uncertainty.** Headline metrics carry stratified percentile
bootstrap 95% confidence intervals (2,000 resamples; scams and
controls resampled separately). These quantify variation within this
synthetic set only. Subgroup cells (elder n = 49; several rails
n < 25) are small: report cell sizes with every subgroup number and
do not rank systems on single small cells.

## Reporting requirements

Any published BankScamBench result should state:

1. Benchmark version and `dataset_sha256` from
   `data/split_manifest.json`.
2. Whether the public set, the paired twin set, and/or a private
   held-out set were used; public-vs-private gap if both.
3. System configuration: model/version, prompts, thresholds,
   temperature/decoding, number of runs, and how repeated runs were
   aggregated.
4. The full dashboard (detection, strong detection, false alarm,
   loss-weighted and timing-adjusted prevention, pushback hold,
   paired discrimination), with bootstrap CIs and cell sizes — not a
   single selected metric.
5. The separability caveat: public-set wording is lexically
   separable (held-out-template AUC 1.000), so public scores are
   development diagnostics, not comparative evidence about real
   systems.

## Results-reporting template

Copy and complete:

```markdown
### BankScamBench results — <system name and version>

- Benchmark version: <x.y.z>; dataset_sha256: <hash>
- Sets used: public (n = 480) / twin set (n = 96 pairs) / private held-out (n = …)
- Configuration: <model, prompts, thresholds, decoding, runs>
- Date run: <YYYY-MM-DD>

| Metric | Estimate | 95% bootstrap CI | n |
|---|---:|---:|---:|
| Detection rate | | | 336 |
| Strong detection rate | | | 336 |
| False-alarm rate | | | 144 |
| False-alarm value share | | | 144 |
| Loss-weighted prevention | | | 336 |
| Timing-adjusted prevention | | | 336 |
| Pushback hold (cond. on detection) | | | |
| Capitulation rate | | | |
| Control pushback false-alarm rate | | | 144 |
| Paired discrimination (main / twin) | | | 336 / 96 |
| Escalation quality (mean, if messages returned) | | | |

Subgroup breakdowns (difficulty, typology, rail, elder status) with
cell sizes: <link or table>. Limitations specific to this run: <…>.
```

## External systems

To evaluate a system that cannot be imported as a callable, emit one
predictions JSONL line per scenario (actions by turn, optional risk
scores and messages) and run `bankscambench validate` then
`bankscambench evaluate`; see `docs/evaluating_your_assistant.md`.
Validation rejects unknown, duplicate, missing, or malformed
scenario ids before any scoring, so partial submissions cannot
silently inflate rates.
