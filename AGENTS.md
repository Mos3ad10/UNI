# Codex instructions for this repository

1. Read `SPEC.md`, `STATUS.md`, and `DECISIONS.md` first. Inspect the repository before changing anything.
2. Implement **only the phase the user explicitly names**. Do not start later phases automatically.
3. Treat phase prerequisites, invariant constraints, expected artifacts, acceptance tests, and fallback rules in `SPEC.md` as the contract.
4. Before doing work, compare `STATUS.md` claims against actual files, configuration and prior test results. If they disagree, investigate and mark BLOCKED where appropriate.
5. Do not invent metrics, data, models, checkpoints, or completed functionality. Do not switch to Ollama or cloud LLM services.
6. Keep model/dataset weights and raw datasets out of Git. Store pinned revision/provenance. Never silently alter model or dataset choices.
7. At the end of the phase, run relevant tests and update `STATUS.md`, `DECISIONS.md` when decisions changed, and `reports/phase_N_evidence.md` with commands, results, and blockers. Stop and provide a concise handoff.
8. If the user asks to resume or take over, preserve passed work and continue from repository evidence rather than the prior conversation.
