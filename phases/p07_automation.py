"""PHASE 7: AUTOMATION (runs Phases 2-6 on a schedule, no manual step).

Each run asks EDGAR for new filings, skips accession numbers already stored, and processes
only the new ones. Safe to repeat or interrupt (stable chunk IDs + upserts).

    python -m phases.p07_automation --once    # run one time and exit (good for testing)
    python -m phases.p07_automation           # run now, then every 30 minutes (keep it open)

It is a script, not a notebook: a notebook stops when you close it.
"""
import json
import logging
import sys
from datetime import datetime

import phases.config as config
from phases.p02_extraction import download_filing, pick_filings
from phases.p03_cleaning import clean_filing
from phases.p04_chunking import make_chunks
from phases.p06_vector_store import already_indexed, count, index_chunks

log = logging.getLogger("pipeline")


def process_filing(f: dict) -> int:
    """Download -> clean -> chunk -> embed -> store one filing. Returns chunks added."""
    download_filing(f)
    meta = json.loads((config.RAW / f"{f['accession']}.meta.json").read_text(encoding="utf-8"))
    rows = []
    for item, text in clean_filing(f["accession"]).items():
        rows += make_chunks(meta, item, text)
    index_chunks(rows)
    return len(rows)


def run_pipeline() -> None:
    config.make_dirs()
    added, failed = 0, []
    for name, cik in config.WATCHLIST.items():
        try:
            for f in pick_filings(cik):
                if already_indexed(f["accession"]):
                    continue
                try:
                    n = process_filing(f)
                    added += n
                    log.info("added %s %s %s (%d chunks)", name, f["form"], f["accession"], n)
                except Exception as e:  # one bad filing must not stop the run
                    failed.append(f["accession"])
                    log.error("FAILED %s: %s", f["accession"], e)
        except Exception as e:
            log.error("FAILED listing filings for %s: %s", name, e)
    log.info("run finished: %d chunks added, %d failed, index total %d", added, len(failed), count())


def main() -> None:
    config.make_dirs()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s",
                        handlers=[logging.FileHandler(config.LOG_FILE), logging.StreamHandler()])
    if "--once" in sys.argv:
        run_pipeline()
        return
    from apscheduler.schedulers.blocking import BlockingScheduler  # blocks: keeps the script alive
    sched = BlockingScheduler()
    sched.add_job(run_pipeline, "interval", minutes=config.PIPELINE_EVERY_MINUTES, id="edgar",
                  max_instances=1, coalesce=True, next_run_time=datetime.now())
    log.info("scheduler started; Ctrl+C to stop")
    sched.start()


if __name__ == "__main__":
    main()
