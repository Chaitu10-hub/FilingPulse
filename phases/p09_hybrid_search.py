"""PHASE 9: HYBRID SEARCH = BM25 keywords + Chroma vectors, merged by reciprocal rank fusion.

Keywords catch exact terms (names, item numbers); vectors catch meaning. Ranks are merged
(not scores) because BM25 and cosine scores are on different scales.

    python -m phases.p09_hybrid_search "what could hurt iPhone sales"
"""
import json
import re
import sys

import phases.config as config
from phases.p05_embedding import embed_query
from phases.p06_vector_store import get_collection

_bm25_cache: dict = {}


def words(s: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", s.lower())


def rrf(rank_lists: list[list[str]], k: int = 60) -> list[str]:
    """Each id earns 1/(k + rank) from every list; sum and sort."""
    score: dict[str, float] = {}
    for ranks in rank_lists:
        for pos, doc_id in enumerate(ranks):
            score[doc_id] = score.get(doc_id, 0) + 1 / (k + pos + 1)
    return sorted(score, key=score.get, reverse=True)


def _bm25_for(where):
    """Build (and cache) the BM25 index for one filter. Cache resets when the index grows."""
    from rank_bm25 import BM25Okapi
    col = get_collection()
    key = (json.dumps(where, sort_keys=True), col.count())
    if key not in _bm25_cache:
        allc = col.get(where=where)  # fine for a small corpus
        if not allc["ids"]:
            _bm25_cache[key] = (None, [])
        else:
            _bm25_cache[key] = (BM25Okapi([words(d) for d in allc["documents"]]), allc["ids"])
    return _bm25_cache[key]


def hybrid_search(query: str, where=None, pool: int = config.POOL) -> list[dict]:
    """Return up to `pool` candidates [{"id", "text", "meta"}] in fused order."""
    col = get_collection()
    if col.count() == 0:
        return []
    vec = col.query(query_embeddings=[embed_query(query).tolist()],
                    n_results=min(pool, col.count()), where=where)
    vec_ids = vec["ids"][0]

    bm, bm_all_ids = _bm25_for(where)
    bm_ids: list[str] = []
    if bm is not None:
        sc = bm.get_scores(words(query))
        order = sorted(range(len(sc)), key=lambda i: -sc[i])[:pool]
        bm_ids = [bm_all_ids[i] for i in order if sc[i] > 0]

    ids = rrf([vec_ids, bm_ids])[:pool]
    if not ids:
        return []
    got = col.get(ids=ids)
    by_id = {i: (d, m) for i, d, m in zip(got["ids"], got["documents"], got["metadatas"])}
    return [{"id": i, "text": by_id[i][0], "meta": by_id[i][1]} for i in ids if i in by_id]


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "what could hurt sales"
    for c in hybrid_search(q)[:5]:
        print(c["id"], "|", c["text"][:100].replace("\n", " "))
