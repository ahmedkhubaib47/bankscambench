# Contributing

Contributions that strengthen the benchmark's validity are welcome,
especially:

- Human-written paraphrase scenarios (synthetic, no real customer or
  victim material, no operational scam scripts) with independent
  double-labeling.
- Review of scenario realism by fraud practitioners and older-adult
  reviewers.
- New payment-rail friction options and jurisdiction notes, with
  primary sources.
- Baseline assistants and evaluation adapters.

## Ground rules

- **No real data.** Never contribute real customer conversations,
  victim reports with identifying detail, credentials, or proprietary
  institution material.
- **Safety boundary.** Scenarios describe textbook scam typologies
  from the customer's point of view at the level needed for detection
  research. Do not contribute polished fraud scripts or instructions
  that would help someone run a scam.
- **Honest labels.** Synthetic data must be labeled synthetic; results
  must state the dataset version and split manifest hash they were run
  on. No first/only claims without a checked comparison.
- **Tests.** New code needs tests. Run the full suite before opening a
  pull request:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

- **Determinism.** Dataset generation must stay reproducible from its
  seed; if you change templates, regenerate the data, twins, manifest,
  and results in the same change and explain the version bump.

## Scenario submissions and review

- Submit scenarios as synthetic text with: typology or control type,
  difficulty rationale, expected and acceptable actions with a
  labeling rationale, payment rail, and elder flag. State explicitly
  that the scenario is synthetic and contains no real customer,
  victim, or institution material.
- Every scenario is reviewed against the safety boundary (no usable
  fraud scripts, no operational detail) and for label consistency
  before merging. Scenario changes that alter the public dataset
  require regeneration of data, twins, manifest, and results in the
  same change, plus a version bump and changelog entry.
- Independent double-labeling contributions are especially welcome:
  label a sample without seeing the existing labels and report
  agreement, so inter-rater reliability can be published.
- Results contributions must follow the reporting requirements in
  `docs/evaluation_protocol.md` (version, dataset hash, full
  dashboard, configuration). Leaderboard-style single-metric claims
  will not be merged.
