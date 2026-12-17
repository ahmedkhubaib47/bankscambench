# Examples

- `heuristic_predictions.jsonl` — complete predictions file for the
  480 public scenarios, produced by the transparent heuristic
  reference baseline. Use it to test the evaluation pipeline:

  ```bash
  bankscambench validate --predictions examples/heuristic_predictions.jsonl
  bankscambench evaluate --predictions examples/heuristic_predictions.jsonl \
    --name example_heuristic --report /tmp/report.md
  ```

- `callable_assistant.py` — minimal in-process evaluation of a Python
  callable assistant.
