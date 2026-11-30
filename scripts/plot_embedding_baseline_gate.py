"""Offline reproduction gate for the retained 15-feature ranker cache.

This command verifies the historical cache identities and scores the pinned
baseline before any plot-embedding work. It never opens the test cache.
"""

import argparse
import hashlib
import json
from pathlib import Path

from src.common.offline import disable_network

NETWORK_GUARD = disable_network()

import lightgbm as lgb  # noqa: E402
import numpy as np  # noqa: E402

from src.common.config import ROOT, RankerConfig, load_config  # noqa: E402
from src.recommenders.all_ratings_features import FEATURES  # noqa: E402


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_cache(path: Path, expected_hash: str, receipt: dict, partition: str):
    if sha256(path) != expected_hash:
        raise ValueError(f"{partition} cache SHA-256 differs from the preparation receipt")
    with np.load(path, allow_pickle=False) as stored:
        cache = {key: stored[key] for key in stored.files}
    checks = {
        "queries_retained": len(cache["groups"]),
        "candidate_rows": len(cache["y"]),
        "positive_candidate_rows": int(np.count_nonzero(cache["y"] == 2)),
    }
    # The lossy cache combines unobserved and explicitly disliked films in
    # label 0, so the negative-row count cannot be independently recovered.
    expected = {k: receipt[k] for k in checks}
    if checks != expected:
        raise ValueError(f"{partition} cache counts differ: {checks} vs {expected}")
    if cache["x"].shape != (len(cache["y"]), len(FEATURES)):
        raise ValueError(f"{partition} feature shape differs")
    if int(cache["groups"].sum()) != len(cache["y"]):
        raise ValueError(f"{partition} group sizes do not sum to candidate rows")
    return cache, checks


def metrics(cache: dict, scores: np.ndarray) -> dict:
    recalls, hits, ndcgs = [], [], []
    offset = 0
    for group_size, targets in zip(cache["groups"], cache["target_counts"], strict=True):
        stop = offset + int(group_size)
        in_pool = (cache["flags"][offset:stop] & 3) > 0
        y = cache["y"][offset:stop][in_pool]
        ids = cache["movie_ids"][offset:stop][in_pool]
        score = scores[offset:stop][in_pool]
        selected = np.lexsort((ids, -score))[:10]
        relevant = y[selected] == 2
        count = int(relevant.sum())
        recalls.append(count / int(targets))
        hits.append(float(count > 0))
        discounts = 1 / np.log2(np.arange(2, 12))
        dcg = float(np.dot(relevant, discounts[: len(selected)]))
        ideal = float(discounts[: min(int(targets), 10)].sum())
        ndcgs.append(dcg / ideal if ideal else 0)
        offset = stop
    return {
        "recall_at_10": float(np.mean(recalls)),
        "hit_rate_at_10": float(np.mean(hits)),
        "ndcg_at_10": float(np.mean(ndcgs)),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cache-dir", type=Path, default=ROOT / "data/processed/all_ratings_ranker"
    )
    parser.add_argument("--retrain", action="store_true")
    args = parser.parse_args()
    receipt = json.loads(
        (ROOT / "reports/evidence/all_ratings_ranker_preparation.json").read_text(encoding="utf-8")
    )
    config = load_config(ROOT / "configs/all_ratings_ranker.yaml", RankerConfig)
    if list(FEATURES) != receipt["features"]:
        raise ValueError("Feature schema differs from the preparation receipt")
    if lgb.__version__ != config.lightgbm_version:
        raise ValueError("LightGBM version differs from the selected model")
    model_path = ROOT / config.model_path
    if sha256(model_path) != config.model_sha256:
        raise ValueError("Pinned model SHA-256 mismatch")
    results = {
        "network_guard": NETWORK_GUARD["self_test"],
        "cache_sha256": {},
        "counts": {},
        "explicit_negative_rows": {
            "receipt": receipt["train"]["explicit_negative_rows"],
            "independently_verifiable_from_cache": False,
        },
    }
    caches = {}
    for partition in ("train", "validation"):
        info = receipt[partition]
        path = args.cache_dir / f"{partition}.npz"
        cache, counts = load_cache(path, info["cache_sha256"], info, partition)
        results["cache_sha256"][partition] = sha256(path)
        results["counts"][partition] = counts
        caches[partition] = cache
        if partition == "validation":
            model = lgb.Booster(model_file=str(model_path))
            if tuple(model.feature_name()) != FEATURES:
                raise ValueError("Pinned model feature names differ")
            results["validation_metrics"] = metrics(cache, model.predict(cache["x"]))
    expected_metrics = json.loads(
        (ROOT / "reports/evidence/all_ratings_grid_validation.json").read_text(encoding="utf-8")
    )["metrics"]["grid"]
    if any(
        abs(results["validation_metrics"][key] - value) > 5e-7
        for key, value in expected_metrics.items()
    ):
        raise ValueError("Pinned baseline validation metrics differ from the frozen receipt")
    if args.retrain:
        fit = caches["train"]
        dataset = lgb.Dataset(
            fit["x"], label=fit["y"], group=fit["groups"], feature_name=list(FEATURES)
        )
        challenger = lgb.train(
            {
                "objective": "lambdarank",
                "metric": "ndcg",
                "learning_rate": 0.1,
                "num_leaves": 31,
                "min_data_in_leaf": 80,
                "lambda_l2": 5,
                "seed": 42,
                "label_gain": [0, 1, 3],
                "verbosity": -1,
                "num_threads": 4,
            },
            dataset,
            num_boost_round=320,
        )
        results["retrained_validation_metrics"] = metrics(
            caches["validation"], challenger.predict(caches["validation"]["x"])
        )
        if any(
            abs(results["retrained_validation_metrics"][key] - value) > 5e-7
            for key, value in expected_metrics.items()
        ):
            raise ValueError("Retrained baseline validation metrics differ from the frozen receipt")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
