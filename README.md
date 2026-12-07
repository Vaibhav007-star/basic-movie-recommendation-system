# Basic Movie Recommendation System

> Roadmap #10 (Beginner, Priority 3/5) — Item-Item Cosine Similarity Collaborative Filtering over **100,836 real MovieLens user ratings** (`shubhammehta21/movie-lens-small-latest-dataset`) with a **Three.js 3D Co-Rating Space**.

## Quickstart
```bash
pip install -r requirements.txt
python scripts/fetch_data.py
python -m src.item_cf
uvicorn app:app --host 127.0.0.1 --port 8017
```

## Run Tests
```bash
python -m pytest -v
```
