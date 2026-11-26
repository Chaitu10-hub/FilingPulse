"""PHASE 5: EMBEDDING (text -> vector) with BAAI/bge-small-en-v1.5, run locally.

Vectors are normalized, so similarity = cosine. Passages need no prefix. For queries the
prefix is optional: test both on your evaluation set (Phase 18).

Run for a quick sanity check:
    python -m phases.p05_embedding
"""
from functools import lru_cache

import phases.config as config

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def get_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.EMBED_MODEL)


def embed(texts: list[str]):
    return get_model().encode(texts, batch_size=32, normalize_embeddings=True)


def embed_query(q: str, use_prefix: bool = False):
    return get_model().encode([(QUERY_PREFIX if use_prefix else "") + q],
                              normalize_embeddings=True)[0]


if __name__ == "__main__":
    v = embed(["Revenue grew 5% on strong iPhone sales.",
               "Sales increased because of iPhone demand.",
               "The CEO enjoys hiking in the mountains."])
    print("shape:", v.shape)
    print("similar sentences  :", float(v[0] @ v[1]))
    print("unrelated sentences:", float(v[0] @ v[2]))
