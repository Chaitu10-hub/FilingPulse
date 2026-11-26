"""Shared settings. Every phase file imports from here, so you change a value in ONE place.

Secrets (your name + email for the SEC) live in a file called .env that is NOT sent to GitHub.
Copy .env.example to .env and fill it in.
"""
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent


def _load_env(path: pathlib.Path) -> None:
    """Tiny .env reader (no extra package needed): KEY=value lines."""
    if not path.exists():
        return
    raw = path.read_bytes()
    # Windows editors may save with a BOM or as UTF-16; handle all of them.
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    for line in raw.decode(enc, errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env(ROOT / ".env")

# ---- Phase 1/2: SEC access ----------------------------------------------------------------
SEC_USER_AGENT = os.environ.get("SEC_USER_AGENT", "")  # "Your Name your.email@example.com"
SEC_SLEEP = 0.12  # seconds between requests -> about 8 per second (limit is 10)

# Watchlist: name you type -> CIK (the SEC's company number). Start with 3, grow to 20-50.
# Check each CIK on https://www.sec.gov/search-filings before relying on it.
WATCHLIST = {
    "apple": 320193,
    "microsoft": 789019,
    "nvidia": 1045810,
}
FORMS = ("10-K", "10-Q", "8-K")
# How many of each form to index per company (keeps the first run small and fast).
MAX_PER_FORM = {"10-K": 1, "10-Q": 2, "8-K": 5}

# ---- Folders (all inside data/, which is NOT sent to GitHub) ------------------------------
DATA = ROOT / "data"
RAW = DATA / "raw"            # downloaded filing HTML + a .meta.json next to each one
SECTIONS = DATA / "sections"  # cleaned section text: {accession}_{item}.txt
CHROMA = DATA / "chroma"      # vector database
LOG_FILE = DATA / "pipeline.log"
EVAL_DIR = ROOT / "eval"

# ---- Phase 4/5: chunking and embedding ----------------------------------------------------
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
CHUNK_TOKENS = 350
CHUNK_OVERLAP = 50

# ---- Phase 9/10/11: search ----------------------------------------------------------------
POOL = 20           # candidates after hybrid search
FINAL = 5           # chunks kept after reranking
RERANK_MODEL = "BAAI/bge-reranker-base"
CONTEXT_BUDGET = 2500  # tokens of retrieved text sent to the LLM

# ---- Phase 8/12: LLM ----------------------------------------------------------------------
LLM_MODEL = "qwen3:1.7b"   # step up to qwen3:4b if you have the RAM
LLM_NUM_CTX = 8192
USE_QUERY_REWRITE = False  # Phase 8 is optional: turn on only if Recall@5 improves

# ---- Phase 7: automation ------------------------------------------------------------------
PIPELINE_EVERY_MINUTES = 30


def make_dirs() -> None:
    for p in (RAW, SECTIONS, CHROMA, EVAL_DIR, EVAL_DIR / "results"):
        p.mkdir(parents=True, exist_ok=True)
