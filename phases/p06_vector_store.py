"""PHASE 6: VECTOR STORE (Chroma, saved in data/chroma).

The chunk ID is the key and writes are upserts, so running twice never creates duplicates.

Run to see how many chunks are stored:
    python -m phases.p06_vector_store
"""
from functools import lru_cache

import phases.config as config
from phases.p05_embedding import embed


@lru_cache(maxsize=1)
def get_collection():
    import chromadb
    config.CHROMA.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(config.CHROMA))
    return client.get_or_create_collection("filings")


def index_chunks(rows: list[dict], batch: int = 128) -> None:
    """rows: [{"id", "text", "meta"}]. Embeds and upserts in small batches."""
    col = get_collection()
    for i in range(0, len(rows), batch):
        part = rows[i:i + batch]
        vecs = embed([r["text"] for r in part])
        col.upsert(ids=[r["id"] for r in part],
                   documents=[r["text"] for r in part],
                   metadatas=[r["meta"] for r in part],
                   embeddings=vecs.tolist())


def count() -> int:
    return get_collection().count()


def already_indexed(accession: str) -> bool:
    """True if any chunk of this filing is already stored (Phase 7 uses this to skip)."""
    got = get_collection().get(where={"accession": accession}, limit=1)
    return len(got["ids"]) > 0


if __name__ == "__main__":
    print("chunks in the index:", count())
