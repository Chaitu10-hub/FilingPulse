"""PHASE 10: RERANKING with a cross-encoder (BAAI/bge-reranker-base).

The cross-encoder reads the question and ONE chunk together and outputs a relevance score.
Slower than comparing vectors, so it only runs on the top POOL candidates; the best FINAL
go to the LLM. The score is NOT a probability: use it only to order chunks.

retrieve() is the whole search chain: hybrid search (Phase 9) + rerank (this phase).

    python -m phases.p10_reranking "what could hurt iPhone sales"
"""
import sys
from functools import lru_cache

import phases.config as config
from phases.p09_hybrid_search import hybrid_search


@lru_cache(maxsize=1)
def get_reranker():
    from FlagEmbedding import FlagReranker
    return FlagReranker(config.RERANK_MODEL, use_fp16=False)


def rerank(query: str, candidates: list[dict], final: int = config.FINAL) -> list[dict]:
    if not candidates:
        return []
    scores = get_reranker().compute_score([[query, c["text"]] for c in candidates])
    if isinstance(scores, (int, float)):  # a single pair returns one number
        scores = [scores]
    best = sorted(range(len(candidates)), key=lambda j: -scores[j])[:final]
    return [{**candidates[j], "score": float(scores[j])} for j in best]


def retrieve(query: str, where=None, pool: int = config.POOL, final: int = config.FINAL) -> list[dict]:
    return rerank(query, hybrid_search(query, where=where, pool=pool), final=final)


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "what could hurt sales"
    for c in retrieve(q):
        print(round(c["score"], 3), c["id"], "|", c["text"][:100].replace("\n", " "))
