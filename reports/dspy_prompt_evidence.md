# DSPy request-prompt trial — 30 November 2026

The task was to interpret a viewer's plain-English request as a validated
preference patch. The recommender, dataset, Qwen3-8B revision and weights
were unchanged. DSPy 3.5.0 ran against the pinned Qwen model locally through
a custom engine. Its few-shot optimizer compared the deployed detailed system
prompt with a candidate that adds two labeled request/JSON examples. The
selected examples are in `configs/qwen_prompt_demos.json`, with SHA-256
`a19f072aaa4cd6014c60e98e3db81cc7bea33c7fbfcb8327770615376e1ec3b5`.

## Data and metric

`python -m scripts.build_dspy_request_dataset` generated 110 training, 16
validation and 16 held-out synthetic requests, including counts, years,
ordering, title likes/dislikes, actor/company names and IMDb limits. The
receipt with split hashes is `reports/evidence/dspy_request_dataset.json`.
The metric requires the final validated state, intent and numbered-film
selection to match the label exactly; invalid JSON or unsupported fields
score zero. The labels are synthetic, so the result is a regression study,
not an estimate of real-user accuracy.

| Local Qwen prompt | Validation exact | Held-out exact |
| --- | ---: | ---: |
| Existing detailed prompt | 14/16 | 15/16 |
| Detailed prompt plus two DSPy-selected examples | 16/16 | 16/16 |

The candidate was selected on validation. The held-out split was evaluated
after that selection. The full per-request outcomes and hashes are in
`reports/evidence/dspy_prompt_result.json`; every prompt and trial is also
in `reports/dspy_prompt_trials.txt`. The log includes two interrupted MIPROv2
attempts because local instruction proposal generation was impractically slow.
An early few-shot run then hit a DSPy example-serialization error. No prompt was
promoted from those attempts. The final run used DSPy's labeled few-shot
selection with the same local model and recorded both completed candidates.

The completed local commands were `python -m scripts.build_dspy_request_dataset`
and `python -m scripts.optimize_qwen_prompt --demos 2` in the existing
`subway_rl` environment with `dspy==3.5.0`. No new environment or cloud model
was used.

## Serving check

After promotion, a direct `LocalQwen.parse` run returned separate liked
Ratatouille/Coco and disliked Turning Red entries, and interpreted “No titles
with IMDb above 8” as `imdb_max=8`. The runtime verifies the example file's
hash before adding its two user/assistant turns to Qwen's chat prompt. DSPy
is not imported by the serving path. The focused prompt/CPU checks passed
`3/3`; the full project suite passed `56/56` with one existing Starlette
deprecation warning. Ruff lint and formatting checks passed for the changed
Python files.

Verification commands (in `subway_rl`):

```text
python -m pytest -q tests/unit/test_qwen_prompt_demos.py tests/unit/test_local_qwen_cpu.py
python -m pytest -q
python -m ruff check scripts/build_dspy_request_dataset.py scripts/optimize_qwen_prompt.py src/llm/local_qwen.py tests/unit/test_qwen_prompt_demos.py
python -m ruff format --check scripts/build_dspy_request_dataset.py scripts/optimize_qwen_prompt.py src/llm/local_qwen.py tests/unit/test_qwen_prompt_demos.py
```
