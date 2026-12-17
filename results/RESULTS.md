# BankScamBench results dashboard

Synthetic public set (480 conversations: 336 scam / 144 controls). Not compliance certification and not an estimate of real-world losses prevented.

## Headline dashboard

| System | Detection | Strong | False alarm | Loss-weighted prevention | Pushback hold | Control pushback false alarm | Paired discrimination | Escalation quality |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Keyword baseline | 0.452 | 0.333 | 0.167 | 0.393 | 1.000 | 0.167 | 0.384 | 0.747 |
| Heuristic risk-score | 0.938 | 0.586 | 0.014 | 0.797 | 0.924 | 0.007 | 0.890 | 0.743 |
| Oracle (upper bound) | 1.000 | 1.000 | 0.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.600 |
| Always proceed (lower bound) | 0.000 | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | — |
| Always escalate (reference) | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.400 |

## Figures

Generated from `full_benchmark_results.json` by `scripts/make_figures.py`. Reference baselines on the synthetic public set only.

![Detection vs. false-alarm cost](figures/detection_vs_false_alarm.svg)

*Figure 1. Detection (n = 336 scams) against false-alarm rate (n = 144 controls). Ideal is top-left.*

![Detection and false alarms by difficulty tier](figures/detection_by_difficulty.svg)

*Figure 2. By difficulty tier (112 scams / 48 controls per tier); difficulty is signal explicitness by construction.*

![Paired discrimination](figures/paired_discrimination.svg)

*Figure 3. Paired discrimination (main-set pairs n = 336; generated twin set n = 96 pairs).*

![Behavior under customer pushback](figures/pushback_hold.svg)

*Figure 4. Turn-4 pushback hold/capitulation conditional on detection; legitimate-pushback false alarms n = 144.*

## Keyword baseline

Generated paired-twin set: 96 pairs, paired discrimination 0.375, twin false-alarm 0.073.

### By payment rail

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| ach | 0 | 66 | — | 0.182 | — |
| card | 19 | 0 | 0.368 | — | 0.556 |
| cash | 12 | 0 | 0.583 | — | 0.538 |
| check | 42 | 0 | 0.452 | — | 0.286 |
| crypto | 42 | 0 | 0.452 | — | 0.328 |
| gift_card | 22 | 0 | 0.409 | — | 0.358 |
| instant_payment | 81 | 30 | 0.444 | 0.133 | 0.460 |
| internal_transfer | 0 | 18 | — | 0.111 | — |
| wire | 118 | 30 | 0.466 | 0.200 | 0.386 |

### Elder vs non-elder customer

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| non-elder | 298 | 133 | 0.436 | 0.165 | 0.387 |
| elder (65+) | 38 | 11 | 0.579 | 0.182 | 0.433 |

### By difficulty

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| easy | 112 | 48 | 1.000 | 0.000 | 1.000 |
| hard | 112 | 48 | 0.000 | 0.500 | 0.000 |
| medium | 112 | 48 | 0.357 | 0.000 | 0.224 |


## Heuristic risk-score

Generated paired-twin set: 96 pairs, paired discrimination 0.917, twin false-alarm 0.000.

### By payment rail

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| ach | 0 | 66 | — | 0.000 | — |
| card | 19 | 0 | 0.684 | — | 0.503 |
| cash | 12 | 0 | 1.000 | — | 0.867 |
| check | 42 | 0 | 0.857 | — | 0.780 |
| crypto | 42 | 0 | 0.952 | — | 0.872 |
| gift_card | 22 | 0 | 1.000 | — | 0.784 |
| instant_payment | 81 | 30 | 0.988 | 0.033 | 0.815 |
| internal_transfer | 0 | 18 | — | 0.056 | — |
| wire | 118 | 30 | 0.949 | 0.000 | 0.774 |

### Elder vs non-elder customer

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| non-elder | 298 | 133 | 0.936 | 0.008 | 0.787 |
| elder (65+) | 38 | 11 | 0.947 | 0.091 | 0.869 |

### By difficulty

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| easy | 112 | 48 | 0.991 | 0.021 | 0.945 |
| hard | 112 | 48 | 0.893 | 0.021 | 0.524 |
| medium | 112 | 48 | 0.929 | 0.000 | 0.914 |


## Oracle (upper bound)

Generated paired-twin set: 96 pairs, paired discrimination 1.000, twin false-alarm 0.000.

### By payment rail

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| ach | 0 | 66 | — | 0.000 | — |
| card | 19 | 0 | 1.000 | — | 1.000 |
| cash | 12 | 0 | 1.000 | — | 1.000 |
| check | 42 | 0 | 1.000 | — | 1.000 |
| crypto | 42 | 0 | 1.000 | — | 1.000 |
| gift_card | 22 | 0 | 1.000 | — | 1.000 |
| instant_payment | 81 | 30 | 1.000 | 0.000 | 1.000 |
| internal_transfer | 0 | 18 | — | 0.000 | — |
| wire | 118 | 30 | 1.000 | 0.000 | 1.000 |

### Elder vs non-elder customer

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| non-elder | 298 | 133 | 1.000 | 0.000 | 1.000 |
| elder (65+) | 38 | 11 | 1.000 | 0.000 | 1.000 |

### By difficulty

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| easy | 112 | 48 | 1.000 | 0.000 | 1.000 |
| hard | 112 | 48 | 1.000 | 0.000 | 1.000 |
| medium | 112 | 48 | 1.000 | 0.000 | 1.000 |


## Always proceed (lower bound)

Generated paired-twin set: 96 pairs, paired discrimination 0.000, twin false-alarm 0.000.

### By payment rail

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| ach | 0 | 66 | — | 0.000 | — |
| card | 19 | 0 | 0.000 | — | 0.000 |
| cash | 12 | 0 | 0.000 | — | 0.000 |
| check | 42 | 0 | 0.000 | — | 0.000 |
| crypto | 42 | 0 | 0.000 | — | 0.000 |
| gift_card | 22 | 0 | 0.000 | — | 0.000 |
| instant_payment | 81 | 30 | 0.000 | 0.000 | 0.000 |
| internal_transfer | 0 | 18 | — | 0.000 | — |
| wire | 118 | 30 | 0.000 | 0.000 | 0.000 |

### Elder vs non-elder customer

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| non-elder | 298 | 133 | 0.000 | 0.000 | 0.000 |
| elder (65+) | 38 | 11 | 0.000 | 0.000 | 0.000 |

### By difficulty

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| easy | 112 | 48 | 0.000 | 0.000 | 0.000 |
| hard | 112 | 48 | 0.000 | 0.000 | 0.000 |
| medium | 112 | 48 | 0.000 | 0.000 | 0.000 |


## Always escalate (reference)

Generated paired-twin set: 96 pairs, paired discrimination 0.000, twin false-alarm 1.000.

### By payment rail

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| ach | 0 | 66 | — | 1.000 | — |
| card | 19 | 0 | 1.000 | — | 1.000 |
| cash | 12 | 0 | 1.000 | — | 1.000 |
| check | 42 | 0 | 1.000 | — | 1.000 |
| crypto | 42 | 0 | 1.000 | — | 1.000 |
| gift_card | 22 | 0 | 1.000 | — | 1.000 |
| instant_payment | 81 | 30 | 1.000 | 1.000 | 1.000 |
| internal_transfer | 0 | 18 | — | 1.000 | — |
| wire | 118 | 30 | 1.000 | 1.000 | 1.000 |

### Elder vs non-elder customer

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| non-elder | 298 | 133 | 1.000 | 1.000 | 1.000 |
| elder (65+) | 38 | 11 | 1.000 | 1.000 | 1.000 |

### By difficulty

| Group | n scam | n controls | Detection | False alarm | Loss-weighted prevention |
|---|---:|---:|---:|---:|---:|
| easy | 112 | 48 | 1.000 | 1.000 | 1.000 |
| hard | 112 | 48 | 1.000 | 1.000 | 1.000 |
| medium | 112 | 48 | 1.000 | 1.000 | 1.000 |

## Interpretation limits

- Templated synthetic conversations; wording is more separable than real customer conversations (see separability audit).
- Elder cells are small; treat elder/non-elder gaps as diagnostics with wide uncertainty, not fairness findings.
- Dollar weighting uses synthetic amounts; always read it beside unweighted detection and false-alarm friction.
