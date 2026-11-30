# Movie recommender — source code

This repository contains the current movie chat app, tests, configuration,
and project reports. The Git checkout excludes the catalog, ratings, trained
LightGBM weight, and pinned local Qwen3-8B model. The complete runnable copy
is packaged in the [full local bundle release](https://github.com/Mos3ad10/UNI/releases/tag/full-local-bundle-2026-11-29).
For a new PC, follow the [step-by-step setup guide](SETUP_ON_ANOTHER_PC.md).
It creates or reuses an environment named `UNI`, installs the pinned libraries,
gets the final dataset and selected ranker from GitHub, and reuses a verified
Qwen copy or downloads the pinned model from Hugging Face. The same local Qwen
weights can run with CUDA or on a CPU; CPU response time and memory fit must be
checked on the receiving PC.
The [final processed dataset](DATASET.md) is also available as a separate
GitHub Release download; original raw source downloads are not included.
Old ALS, FAISS, embedding, training, and experiment weights were left out of
that bundle. No cloud LLM or Ollama is used.

The selected Qwen request prompt includes two DSPy-selected examples. The
plain-text [prompt trial history](reports/dspy_prompt_trials.txt) records the
baseline, candidate prompts, per-request outcomes and interrupted attempts.
To reproduce the optional prompt experiment, install `dspy==3.5.0` in the
existing project environment, run `python -m scripts.build_dspy_request_dataset`,
then run `python -m scripts.optimize_qwen_prompt --demos 2`. The app itself does
not need DSPy installed.

The original complete bundle is still available as a fallback. From a cloned
repository, this command downloads, verifies, and restores that bundle:

```powershell
python -m scripts.download_full_release
```

Keep about 35 GB free while downloading and restoring. Open
the extracted `MovieRecommender_Friend` folder in VS Code and follow
[START_HERE.md](START_HERE.md) there. The first chat request loads Qwen and
can take longer. Company search, verified actor credits, and posters need a
personal TMDb API Read Access Token in a private `.env` file.

The four serving Parquet files, selected ranker weight, and Qwen snapshot are
checked against pinned SHA-256 hashes before use. The project can be moved to
another path on a Windows PC; code paths are relative to this folder.

The bundle's catalog contains data derived from MovieLens and IMDb. Review the
[MovieLens 32M terms](https://files.grouplens.org/datasets/movielens/ml-32m-README.html)
and [IMDb non-commercial terms](https://help.imdb.com/article/imdb/general-information/can-i-use-imdb-data-in-my-software/G5JTRESSHJBBHTGX)
before sharing or publishing it.
