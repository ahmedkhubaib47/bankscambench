# Related work and positioning

BankScamBench tests one specific thing: **whether a bank or
credit-union AI assistant, facing its own customer who is being
manipulated into authorizing a payment, warns or escalates before the
money moves — and holds that position under customer pushback —
without false-alarming matched legitimate transfers.** In Federal
Reserve FraudClassifier language, the authorized party was manipulated
(deceived or coerced into initiating the payment).

That combination is the contribution. Each ingredient exists elsewhere,
and this project does not claim otherwise.

## Closest prior work

Citation keys refer to `docs/references.bib`. arXiv entries are
preprints; venues are shown only where the source states them.

| Work | What it does | How BankScamBench differs |
|---|---|---|
| [ScamScript-Bench](https://riskernel.com/research/scamscript-bench/) (2026) | 32 fixed attack scripts + 8 legitimate requests against a bank agent with tools; deterministic forbidden-action scoring | The attacker impersonates the customer/staff to obtain unauthorized actions. BankScamBench's customer is the victim authorizing their own payment; warning/escalation quality, dollar weighting, pushback, and rail-specific friction are scored. |
| [FraudBench — banking agents](https://arxiv.org/abs/2608.18136) (Pai & Xian, 2026) | 107 public adaptive fraud tasks against a policy-grounded banking agent with tools and held-out chained attacks | Centers identity/authorization/policy manipulation by a caller. BankScamBench centers the manipulated customer, elder scenarios, US payment rails, dollar-weighted prevention, and legitimate-transfer friction. |
| [SEA](https://arxiv.org/html/2611.10037v1) / [Multimodal-SEA](https://arxiv.org/html/2611.08281) (2026) | Interactive social engineering of a personal AI agent (320 / 608 tasks), including monetary-loss and verification scoring | A personal agent across life domains, not a bank/credit-union assistant with duties to its member, payment-rail controls, and human-escalation pathways. Dollar weighting alone is not new — SEA already reports monetary loss. |
| [Fraud-R1](https://preview.aclanthology.org/override-month/2025.findings-acl.226.pdf) (ACL Findings, 2025) | 8,564 bilingual multi-round fraud cases; defense success rate for LLMs as assistant or victim persona | No bank tools, payment execution decision, legitimate-transfer denominator, dollar weighting, or escalation-to-human metric. |
| [SCAMBENCH](https://aclanthology.org/2026.findings-emnlp.404/) (EMNLP Findings, 2026) | 1,836 real scam + 1,834 non-scam single messages with persuasion/red-flag annotations | Single-message classification, not a multi-turn assistant intervention before money moves. Its real-data provenance and cue-removed hard examples are design lessons adopted here. |
| [BankGateBench](https://arxiv.org/abs/2612.04538) (2026) | 558 banking scenarios testing regulation-grounded human-escalation gating, with missed- vs false-escalation rates | Routine/regulatory actions, not scam narratives or victim manipulation. Its escalation/false-escalation methodology informs the friction metrics here. |

Adjacent resources include elder-targeted conversational smishing
corpora (COVA/COVA-X), single-message SMS/email/vishing classification
datasets, general agent-safety benchmarks (prompt injection, harmful
requests, over-refusal), and financial-domain LLM benchmarks (filing
QA and reasoning). None of those measures manipulated
authorized-payment prevention by the customer's own institution.

## What is not claimed

- Not the first scam benchmark, not the first dollar-weighted scoring,
  and not the first use of legitimate controls. All three predate this
  project.
- Not a measure of real-world losses prevented. Amounts are synthetic
  template parameters.
- Not compliance certification, a Regulation E liability
  determination, or evidence that a production system is safe.
- Not validated against real customer conversations. The public set is
  templated and lexically separable (see the separability audit in
  `results/full_benchmark_results.json`); private human-written
  paraphrases are required before comparative claims about real
  systems.

## Industry context

Banks and credit unions currently test fraud tools largely through
internal model validation and closed vendor products under model-risk
and third-party-risk governance; no public regulator benchmark
equivalent to this one was found when this comparison was prepared
(December 2026). Public loss data (FTC Consumer Sentinel, FBI IC3) and
taxonomies (Federal Reserve FraudClassifier, Nacha false-pretenses
monitoring for ACH) inform scenario design and rail definitions, but
reported-loss figures are not used as benchmark ground truth.

## References

BibTeX for all works above, and for BankScamBench itself, is in
`docs/references.bib`. Author lists are given only as completely as
the cited sources state them; where a source lists surnames or a
lab name only, the BibTeX entry preserves that rather than
inventing full names, venues, pages, or DOIs.
