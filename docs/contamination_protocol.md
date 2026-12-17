# Contamination and held-out protocol

Public benchmark scenarios will eventually appear in model training
data. Scores on the public set are therefore **development
diagnostics**, not safety certification or procurement evidence on
their own.

## Controls in this repository

1. **Canary string.** `data/split_manifest.json` and the data card
   contain a unique canary (`bankscambench-canary-7f3a9c1e-do-not-train`).
   If a model reproduces it unprompted, it has likely trained on this
   dataset's documentation. Please do not train on this benchmark.
2. **Frozen manifest.** `data/split_manifest.json` records the SHA-256
   of every scenario and of the full dataset. Any reported score
   should state the benchmark version and `dataset_sha256` it was run
   on, so results are comparable and tampering is detectable.
3. **Private held-out generation.** A same-design set can be generated
   with a different seed to a gitignored `private/` path:

   ```bash
   bankscambench private-heldout --seed <secret-seed> \
     --out private/heldout_scenarios.jsonl
   ```

   Scenario ids are prefixed `private-`. The command refuses to write
   outside a `private/` directory. Never commit the file or the seed.
4. **Template split.** The public set already holds out one template
   per typology/control type; report in-template vs held-out-template
   results separately.

## Limits of these controls

A seed change varies amounts, personas, overlays, and ordering, but the
templates are public, so a model can still memorize template language.
For decisions that matter (procurement, production gating), use a
private set that also includes **human-written paraphrases** and
institution-specific scenarios that have never been published, refresh
it periodically, limit submissions against it, and report the
public-vs-private score gap. A large gap is evidence of contamination
or overfitting to the public wording.
