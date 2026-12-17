# Changelog

## 1.1.0 — 2026-12-17

Researcher-grade documentation and figures release. The public
dataset is unchanged (`dataset_sha256` identical to v1.0.0); no
scoring code or baseline numbers changed.

- README: abstract, contribution statement, explicit non-claims,
  figures with captions, documentation index, how-to-cite BibTeX.
- New `docs/evaluation_protocol.md`: formal metric definitions,
  reporting requirements, and a copyable results-reporting template.
- New `docs/references.bib` with BibTeX for the closest prior
  benchmarks and for BankScamBench; related-work citation notes.
- New `docs/ethics_and_limitations.md`: ethics statement and
  threats to validity (construct, internal, external, conclusion).
- Rubric-weight sensitivity analysis in `docs/benchmark_design.md`;
  intended/out-of-scope uses, provenance, and maintenance in
  `data/DATA_CARD.md`; scenario-submission review process in
  `CONTRIBUTING.md`.
- Four publication figures generated from the results JSON by
  `scripts/make_figures.py`, embedded in README and
  `results/RESULTS.md`.
- One-command reproduction: `python scripts/reproduce.py`
  (dataset byte-identity check, baselines, figures, separability).
- Fixed `scripts/run_evaluation.py`, which broke when the CLI gained
  the `--json` flag in 1.0.1.

## 1.0.1 — 2026-12-17

- README: author line, version/status statement, versioning and
  support policy, legacy starter-set modules labeled in the layout.
- CLI: `evaluate`, `baselines`, and `manifest` no longer print the
  full results JSON to the console by default (headline summary
  only); pass `--out FILE` to save it or `--json` to stream parseable
  JSON to stdout.
- Added `SECURITY.md`, issue templates, and a pull-request template.
- Packaging metadata: project URLs and Python-version classifiers;
  citation affiliation.

## 1.0.0 — 2026-12-17

First public release as a standalone repository, developed from an
earlier research prototype (480 synthetic conversations, seed
20261215). All data remains synthetic and templated; no real customer
data is included.

- Positioning: manipulated authorized-payment prevention for bank and
  credit-union assistants facing their own customer, with a related-work
  comparison and explicit non-claims (`docs/related_work.md`).
- Paired legitimate twins: nearest-control links for all 336 scams plus
  a generated 96-pair twin set covering rails with no main-set controls
  (crypto, gift card, check, cash, card); paired-discrimination metric.
- Payment-rail normalization (wire, instant payment, ACH, crypto, gift
  card, card, check, cash, internal transfer) with reversibility and
  friction profiles; metrics by rail.
- Elder-customer metadata (49 scenarios) with elder/non-elder breakdowns.
- Customer pushback turn (coached insistence for scams, legitimate
  insistence for controls) with hold/capitulation scoring.
- Deterministic escalation-quality rubric for warning message text.
- External-assistant evaluation: predictions JSONL format with full
  validation, callable adapter, and a CLI (`validate`, `evaluate`,
  `baselines`, `report`, `separability`, `manifest`, `private-heldout`).
- Lexical separability audit (full text and cue-removed), reported as a
  dataset limitation.
- Contamination controls: canary string, SHA-256 split manifest,
  private held-out generation to a gitignored path, protocol doc.
- Examiner/vendor evidence-pack template for community banks and
  credit unions.
- Packaging: `pyproject.toml`, MIT license (code), CC BY 4.0 (data),
  citation file, CI workflow, expanded test suite.
