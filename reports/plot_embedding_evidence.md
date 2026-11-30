# Phase A: plot-embedding content signal — blocked

Date: 30 November 2026 (Africa/Cairo). Work was performed in the active
GitHub-connected checkout `C:\Users\MOS3AD\Documents\MovieRecommender_Friend`;
the pasted request's `E:\coding\UNI` path does not exist on this PC. The
historical `D:\UNI PROJECT` folder supplied only the ignored training and
validation caches, whose hashes match the committed preparation receipt.

## Step 0: baseline reproduction

The new `scripts/plot_embedding_baseline_gate.py` installs the project's
process-local network guard before importing model libraries, verifies both
cache SHA-256 values, the selected model SHA-256, LightGBM 4.6.0 and the
`FEATURES` tuple from `src/recommenders/all_ratings_features.py`. It evaluates
only the selected-content candidate pool and never opens the test cache.
`--retrain` also fits a fresh 320-tree LambdaRank from the frozen training
cache using the selected learning rate 0.1, 31 leaves, minimum 80 leaf rows,
L2 regularization 5, seed 42 and label gains 0/1/3.

```powershell
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m scripts.plot_embedding_baseline_gate --retrain
```

Observed SHA-256: training cache
`2220d750610e4bdb21b1095484f9e7cd40c08edb946670a8f1076a6531c8d86a`;
validation cache
`f9234dc620fadf2fc33a25062744a5f15fdd2f113cb5ed2825729e128d9ad26f`.
The network self-test denied TCP and DNS.

| Check | Observed | Frozen receipt |
| --- | ---: | ---: |
| Training queries | 4,563 | 4,563 |
| Training candidate rows | 927,117 | 927,117 |
| Training positive rows | 31,669 | 31,669 |
| Training explicit negative rows | Not independently recoverable from cache | 3,648 |
| Validation queries | 1,936 | 1,936 |
| Validation candidate rows | 393,299 | 393,299 |
| Validation Recall@10, pinned and retrained | 0.09729694463507223 | 0.0972969446350723 |
| Validation Hit Rate@10, pinned and retrained | 0.34710743801652894 | 0.34710743801652894 |
| Validation NDCG@10, pinned and retrained | 0.09052593212140486 | 0.09052593212140501 |

The cache labels both unobserved and explicitly disliked candidate films as
0. Its SHA-256 matches the original receipt, but the 3,648 explicit negatives
cannot be counted independently without rebuilding per-query labels from the
chronological source histories. The original full split remains in the old
local folder, not in the shareable checkout.

## Terms check and blocker

The [official TMDb API Terms of Use](https://www.themoviedb.org/api-terms-of-use),
Section 1.C.x, prohibit using TMDb API content in connection with an ML or AI
application, including training. Section 1.C.iii also limits caching to six
months, and Section 3 requires logo and notice attribution. Phase A explicitly
requires collecting TMDb overviews, embedding them, and training a LightGBM
ranker on those embeddings. The current personal-use token does not establish
permission for that use. Existing IMDb republishing permission does not cover
TMDb. The present app's poster UI was previously changed at the viewer's
request to omit TMDb credits; that is a separate attribution issue for future
deployment and was not changed in this phase.

No TMDb overview API call was made. No overview cache, encoder weights,
embedding matrix, challenger ranker, validation selection, test audit or
serving change exists. No quality gain or latency number is claimed. The
selected `configs/all_ratings_ranker.yaml` and current ranker weight remain
the fallback. Phase B was not started.

To resume, obtain written TMDb permission that expressly covers the proposed
ML use, or choose a plot-text source whose license permits embedding, training,
local inference, caching, and sharing with a friend. This is a provider/license
prerequisite rather than a model-quality result.

## Follow-up: proposed descriptions already in the dataset

The viewer then asked to use the dataset's short description instead of TMDb
overviews. Schema and row checks of the selected `movie_catalog.parquet` found
no `description`, `plot`, `overview`, `synopsis` or `summary` field. The only
text column is `metadataText`, populated for all 87,585 rows. For example,
*Toy Story (1995)* contains title, year, genres, runtime, director and cast;
*Ratatouille (2007)* has the same kind of list. There is no story or tone
sentence. A full schema scan of retained processed Parquet files found no
other plot-description field. Some catalog metadata was recovered through
TMDb, so using the entire field for ML without checking row provenance would
also reintroduce the terms problem. A metadata-only embedding experiment is
possible after identifying and excluding TMDb-derived content, but it would
not test the originally requested plot signal. The viewer was asked which
source to use. No embedding or retraining was started for this follow-up.

## Checks

From this checkout in the existing `subway_rl` environment:

```powershell
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m pytest -q
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m ruff check .
& 'C:\Users\MOS3AD\miniconda3\envs\subway_rl\python.exe' -m ruff format --check .
```

Results: **56 passed, 1 existing Starlette/httpx deprecation warning**;
Ruff lint passed; Ruff format check passed for 54 files.
