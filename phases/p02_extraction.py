"""PHASE 2: EXTRACTION (download filings from EDGAR).

Three functions: get(), recent_filings(), doc_url(). Plus download_filing() which saves the
HTML and a small .meta.json file next to it (later phases read that meta file).

Run to download the latest filings of the first watchlist company:
    python -m phases.p02_extraction
"""
import json
import time

import requests

import phases.config as config
from phases.p01_data_source import archive_url, headers, submissions_url


def get(url: str, cache_name: str | None = None) -> bytes:
    """Download a URL politely: User-Agent, a pause between calls, and a disk cache."""
    path = config.RAW / cache_name if cache_name else None
    if path and path.exists():
        return path.read_bytes()  # never download the same file twice
    time.sleep(config.SEC_SLEEP)
    r = requests.get(url, headers=headers(), timeout=30)
    r.raise_for_status()
    if path:
        config.RAW.mkdir(parents=True, exist_ok=True)
        path.write_bytes(r.content)
    return r.content


def recent_filings(cik: int, forms=config.FORMS):
    """Yield the company's recent filings (newest first) of the wanted form types."""
    data = json.loads(get(submissions_url(cik)))  # not cached: we want NEW filings each run
    rec = data["filings"]["recent"]
    for i, form in enumerate(rec["form"]):
        if form in forms:
            yield {
                "cik": cik,
                "company": data["name"],
                "form": form,
                "filed": rec["filingDate"][i],
                "accession": rec["accessionNumber"][i],
                "doc": rec["primaryDocument"][i],
            }


def doc_url(f: dict) -> str:
    return archive_url(f["cik"], f["accession"], f["doc"])


def download_filing(f: dict) -> None:
    """Save {accession}.htm and {accession}.meta.json into data/raw."""
    f = {**f, "url": doc_url(f)}
    get(f["url"], f"{f['accession']}.htm")
    (config.RAW / f"{f['accession']}.meta.json").write_text(json.dumps(f), encoding="utf-8")


def pick_filings(cik: int):
    """Apply MAX_PER_FORM from config: newest N of each form type."""
    taken: dict[str, int] = {}
    for f in recent_filings(cik):
        if taken.get(f["form"], 0) < config.MAX_PER_FORM.get(f["form"], 1):
            taken[f["form"]] = taken.get(f["form"], 0) + 1
            yield f


if __name__ == "__main__":
    config.make_dirs()
    name, cik = next(iter(config.WATCHLIST.items()))
    for f in pick_filings(cik):
        print("downloading", f["company"], f["form"], f["filed"], f["accession"])
        download_filing(f)
    print("Done. Look inside data/raw.")
