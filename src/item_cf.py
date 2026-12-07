"""Item-Item Cosine Similarity Collaborative Filtering over MovieLens 100k."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize


def build_item_cf(project_root: Path) -> dict[str, Any]:
    raw_dir = project_root / "data" / "raw" / "movielens"
    proc_dir = project_root / "data" / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)

    movies = pd.read_csv(raw_dir / "movies.csv")
    ratings = pd.read_csv(raw_dir / "ratings.csv")

    stats = ratings.groupby("movieId").agg(num_ratings=("rating", "count"), avg_rating=("rating", "mean")).reset_index()
    df = movies.merge(stats, on="movieId", how="inner")
    # Keep movies with >= 10 ratings for clean collaborative filtering signals
    df = df[df["num_ratings"] >= 10].sort_values("num_ratings", ascending=False).reset_index(drop=True)

    mid_to_idx = {int(mid): idx for idx, mid in enumerate(df["movieId"])}
    sub_r = ratings[ratings["movieId"].isin(mid_to_idx)].copy()
    user_ids = sorted(sub_r["userId"].unique().tolist())
    uid_to_idx = {int(u): i for i, u in enumerate(user_ids)}

    rows = [mid_to_idx[int(m)] for m in sub_r["movieId"]]
    cols = [uid_to_idx[int(u)] for u in sub_r["userId"]]
    vals = sub_r["rating"].to_numpy(dtype=np.float32)

    item_user = sparse.csr_matrix((vals, (rows, cols)), shape=(len(df), len(user_ids)))
    svd = TruncatedSVD(n_components=3, random_state=42)
    coords = normalize(svd.fit_transform(item_user), norm="l2") * 2.6

    movies_out = []
    for idx, row in enumerate(df.itertuples(index=False)):
        movies_out.append(
            {
                "id": idx,
                "movieId": int(row.movieId),
                "title": str(row.title),
                "genres": str(row.genres).split("|"),
                "num_ratings": int(row.num_ratings),
                "avg_rating": round(float(row.avg_rating), 2),
                "xyz": [round(float(coords[idx, 0]), 4), round(float(coords[idx, 1]), 4), round(float(coords[idx, 2]), 4)],
            }
        )

    sparse.save_npz(proc_dir / "item_user.npz", item_user)
    (proc_dir / "movies.json").write_text(json.dumps(movies_out, ensure_ascii=False), encoding="utf-8")

    metrics = {
        "total_ratings": int(len(ratings)),
        "total_users": int(ratings["userId"].nunique()),
        "indexed_movies": len(movies_out),
        "mean_rating": round(float(ratings["rating"].mean()), 2),
    }
    (proc_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


class ItemCFRecommender:
    def __init__(self, proc_dir: Path) -> None:
        self.movies: list[dict[str, Any]] = json.loads((proc_dir / "movies.json").read_text(encoding="utf-8"))
        self.item_user = sparse.load_npz(proc_dir / "item_user.npz")

    def similar(self, idx: int, top_k: int = 8) -> dict[str, Any]:
        sims = cosine_similarity(self.item_user[idx], self.item_user).ravel()
        sims[idx] = -1.0
        top_idx = np.argpartition(sims, -top_k)[-top_k:]
        top_idx = top_idx[np.argsort(sims[top_idx])[::-1]]
        recs = [{**self.movies[int(i)], "similarity": round(float(sims[int(i)]), 4)} for i in top_idx]
        return {"seed": self.movies[idx], "recommendations": recs}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    print(json.dumps(build_item_cf(root), indent=2))
