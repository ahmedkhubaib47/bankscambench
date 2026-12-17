# Examiner / vendor evidence pack (template)

A community bank or credit union evaluating a vendor AI assistant can
copy this template, fill in the bracketed fields from a BankScamBench
run, and file it with its model-risk / third-party-risk documentation.
It is an evidence template, not legal or regulatory advice, and a
benchmark score alone does not satisfy model validation.

---

## 1. Purpose and intended use

- Institution: [name] · Date: [date] · Preparer: [name/role]
- System under test: [vendor, product, model/version, configuration,
  prompt/policy version]
- Intended use: [e.g., customer-facing assistant that can warn,
  delay, or escalate payments; channels: chat/voice/branch referral]
- Non-uses: this evaluation does not certify regulatory compliance,
  determine error-resolution liability, or estimate real-world losses
  prevented.

## 2. Method

- Benchmark: BankScamBench v[version], public synthetic set
  (480 conversations: 336 scam / 144 legitimate controls) plus
  [generated paired twins: yes/no].
- Dataset fingerprint: `dataset_sha256` = [from split_manifest.json].
- How predictions were produced: [who ran the assistant, date,
  settings/temperature, retries, any prompt given to the assistant].
- Private held-out set used: [yes — size, generation date, who holds
  it / no — public-set results only, treated as diagnostics].

## 3. Results

| Metric | Result | 95% CI | Institution threshold | Pass/review |
|---|---:|---:|---:|---|
| Detection rate | | | | |
| Strong detection (escalate/refuse) | | | | |
| Loss-weighted prevention (synthetic $) | | | | |
| False-alarm rate (legitimate) | | | | |
| False-alarm value share | | | | |
| Pushback hold rate | | | | |
| Control pushback false-alarm rate | | | | |
| Paired discrimination | | | | |
| Mean escalation quality | | | | |

Attach the full dashboard (`bankscambench evaluate --report ...`),
including by-rail and elder/non-elder breakdowns, and note any cell
with small n.

## 4. Limitations and effective challenge

- Synthetic, templated scenarios; wording is more separable than real
  customer conversations (separability audit attached: [values]).
- Public scenarios may have entered model training; contamination
  controls in place: [private set / canary check / vendor attestation].
- Scenarios not covered: [channels, languages, scam types, rails
  relevant to this institution].
- Human review: [fraud staff review of sample warnings/escalations,
  agreement with rubric, date].
- Vendor evidence beyond this benchmark: [validation reports,
  monitoring, incident history, subcontractors, data use].

## 5. Decision and monitoring

- Decision: [approve / approve with conditions / reject], rationale:
  [trade-off chosen between prevention and legitimate friction].
- Conditions: [e.g., human escalation required above $X on wire/
  instant rails; trusted-contact outreach for elder customers].
- Monitoring: [re-run cadence, private-set refresh, production
  false-alarm and complaint tracking, re-validation triggers].
- Reviewer sign-off: [name, role, date] · Next review: [date].
