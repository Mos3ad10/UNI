# Codex instructions for this repository

1. Read `SPEC.md`, `STATUS.md`, and `DECISIONS.md` first. Inspect the repository before changing anything.
2. Implement **only the phase the user explicitly names**. Do not start later phases automatically.
3. Treat phase prerequisites, invariant constraints, expected artifacts, acceptance tests, and fallback rules in `SPEC.md` as the contract.
4. Before doing work, compare `STATUS.md` claims against actual files, configuration and prior test results. If they disagree, investigate and mark BLOCKED where appropriate.
5. Do not invent metrics, data, models, checkpoints, or completed functionality. Do not switch to Ollama or cloud LLM services.
6. Keep model/dataset weights and raw datasets out of Git. Store pinned revision/provenance. Never silently alter model or dataset choices.
7. At the end of the phase, run relevant tests and update `STATUS.md`, `DECISIONS.md` when decisions changed, and `reports/phase_N_evidence.md` with commands, results, and blockers. Stop and provide a concise handoff.
8. If the user asks to resume or take over, preserve passed work and continue from repository evidence rather than the prior conversation.
9. For setup on another PC, read `SETUP_ON_ANOTHER_PC.md` and `DATASET.md` first. Create or reuse the environment named `UNI` there, install pinned Python/dependencies, use the final processed dataset and ranker assets from GitHub, and reuse a SHA-256-verified Qwen3-8B copy if present. Otherwise download its pinned Hugging Face revision and verify it. Use CUDA when available or the same model's 4-bit CPU path when it is not; report CPU speed and memory fit from that PC. Keep `.env` private and report results from the new PC rather than repeating this PC's test claims. The original PC's `subway_rl` environment remains unchanged.
