"""PHASE 4: CHUNKING (+ metadata "features" for every chunk).

Cut each section into overlapping token windows using the embedding model's own tokenizer.
The ORIGINAL text is sliced by character offsets (never decoded), so quotes stay exact.

Run (needs data/sections from Phase 3, and downloads the tokenizer the first time):
    python -m phases.p04_chunking
"""
import json
from functools import lru_cache

from pydantic import BaseModel

import phases.config as config


class ChunkMeta(BaseModel):
    chunk_id: str      # f"{accession}_{section}_{n}"  stable, so re-runs never duplicate
    cik: int
    company: str
    form: str          # 10-K, 10-Q, 8-K
    filed: str         # YYYY-MM-DD
    year: int          # for filtering by year
    section: str       # e.g. "1A"
    accession: str
    url: str
    tokens: int        # size of the chunk
    char_start: int    # where the chunk starts in the saved section text
    char_end: int      # where it ends (used by click-to-source)
    digit_ratio: float  # share of digit characters (high = table-like)


@lru_cache(maxsize=1)
def get_tokenizer():
    from transformers import AutoTokenizer  # installed with sentence-transformers
    return AutoTokenizer.from_pretrained(config.EMBED_MODEL)


def chunk(text: str, size: int = config.CHUNK_TOKENS, overlap: int = config.CHUNK_OVERLAP):
    """Yield (n, chunk_text, n_tokens, char_start, char_end)."""
    tok = get_tokenizer()
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    offs = enc["offset_mapping"]
    step = size - overlap
    for n, start in enumerate(range(0, len(offs), step)):
        if start > 0 and len(offs) <= start + overlap:
            break  # this window would only repeat the tail of the previous one
        window = offs[start:start + size]
        a, b = window[0][0], window[-1][1]
        yield n, text[a:b], len(window), a, b


def make_chunks(filing: dict, section: str, text: str) -> list[dict]:
    """Return rows {"id", "text", "meta"} ready for Phase 5/6."""
    rows = []
    for n, body, ntok, a, b in chunk(text):
        digits = sum(ch.isdigit() for ch in body)
        meta = ChunkMeta(
            chunk_id=f"{filing['accession']}_{section}_{n}",
            cik=filing["cik"], company=filing["company"], form=filing["form"],
            filed=filing["filed"], year=int(filing["filed"][:4]), section=section,
            accession=filing["accession"], url=filing["url"], tokens=ntok,
            char_start=a, char_end=b, digit_ratio=round(digits / max(len(body), 1), 4),
        )
        rows.append({"id": meta.chunk_id, "text": body, "meta": meta.model_dump()})
    return rows


if __name__ == "__main__":
    for meta_file in sorted(config.RAW.glob("*.meta.json"))[:1]:
        filing = json.loads(meta_file.read_text(encoding="utf-8"))
        for f in sorted(config.SECTIONS.glob(f"{filing['accession']}_*.txt"))[:2]:
            section = f.stem.split("_", 1)[1]
            rows = make_chunks(filing, section, f.read_text(encoding="utf-8"))
            print(f.name, "->", len(rows), "chunks; biggest:", max(r["meta"]["tokens"] for r in rows), "tokens")
