# Movie recommender — source code

This repository contains the current movie chat app, tests, configuration,
and project reports. The public GitHub copy excludes the catalog, ratings,
trained LightGBM weight, and pinned local Qwen3-8B model. Those files are in
the separately shared full local bundle; a GitHub clone alone cannot run the
app. Old ALS, FAISS, embedding, training, and experiment weights were left
out of that bundle. No cloud LLM or Ollama is used.

For a runnable copy, extract the full bundle and open its folder in VS Code.
Follow [START_HERE.md](START_HERE.md) there for setup and launch steps. The
first chat request loads Qwen and can take longer. Company search, verified
actor credits, and posters need a personal TMDb API Read Access Token in a
private `.env` file.

The four serving Parquet files, selected ranker weight, and Qwen snapshot are
checked against pinned SHA-256 hashes before use. The project can be moved to
another path on a Windows PC; code paths are relative to this folder.

The separate catalog contains data derived from MovieLens and IMDb. Keep its
transfer private and review the [MovieLens 32M terms](https://files.grouplens.org/datasets/movielens/ml-32m-README.html)
and [IMDb non-commercial terms](https://help.imdb.com/article/imdb/general-information/can-i-use-imdb-data-in-my-software/G5JTRESSHJBBHTGX)
before sharing or publishing it.
