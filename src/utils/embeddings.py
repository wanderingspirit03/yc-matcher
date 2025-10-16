"""Deterministic hashed embeddings used for local retrieval demos."""

from __future__ import annotations

import hashlib
import math
import os
import random
from typing import List


DIM = int(os.getenv("EMBED_DIM", "32"))


def _normalize_token(token: str) -> str:
    return "".join(ch.lower() for ch in token if ch.isalnum() or ch.isspace()).strip()


def _text_to_seed(text: str) -> int:
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def hashed_embedding(text: str, dim: int = DIM) -> List[float]:
    """Generate a deterministic embedding using a hashing trick."""

    tokens = [_normalize_token(tok) for tok in text.split() if tok.strip()]
    if not tokens:
        return [0.0] * dim

    vector = [0.0] * dim
    for token in tokens:
        seed = _text_to_seed(token)
        rng = random.Random(seed)
        for idx in range(dim):
            vector[idx] += rng.uniform(-1.0, 1.0)

    norm = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [round(v / norm, 6) for v in vector]

