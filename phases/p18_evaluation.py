"""PHASE 18: EVALUATION (a repeatable test of whether the system works).

eval/questions.csv columns:
    question, company, form, expected_chunk_id, answerable
(answerable = true/false; write about 50 answerable + 10 unanswerable questions)

Measures:
    Recall@5      is the expected chunk in the top 5?          (needs Phases 1-10)
    MRR           how high is it?                              (needs Phases 1-10)
    quote support do the answers' quotes check out?            (needs Phases 1-13)
    refusals      did unanswerable questions get refused?      (needs Phases 1-13)

    python -m phases.p18_evaluation --retrieval-only     # Sprint 3
    python -m phases.p18_evaluation                      # Sprint 4 onward: saves a result file
"""
import json
import sys
from datetime import date

import pandas as pd

import phases.config as config


def load_questions() -> pd.DataFrame:
    df = pd.read_csv(config.EVAL_DIR / "questions.csv")
    df["answerable"] = df["answerable"].astype(str).str.lower().isin(("true", "1", "yes"))
    return df


def retrieval_scores(df: pd.DataFrame, k: int = 5) -> dict:
    from phases.p10_reranking import retrieve
    rows = df[df["answerable"]]
    hits, rr = 0, 0.0
    for _, r in rows.iterrows():
        ids = [c["id"] for c in retrieve(r["question"], final=k)]
        if r["expected_chunk_id"] in ids:
            hits += 1
            rr += 1 / (ids.index(r["expected_chunk_id"]) + 1)
    n = max(len(rows), 1)
    return {f"recall@{k}": hits / n, "mrr": rr / n, "n_answerable": len(rows)}


def trust_scores(df: pd.DataFrame) -> dict:
    from phases.p13_answer_check import quotes_ok, run_rag
    quoted_ok, quoted_total, refused_ok, unans = 0, 0, 0, 0
    for _, r in df.iterrows():
        res = run_rag(r["question"])
        ans, sources = res["answer"], {c["id"]: c["text"] for c in res["chunks"]}
        if r["answerable"] and ans.found_in_filings:
            quoted_total += 1
            quoted_ok += quotes_ok(ans, sources)
        if not r["answerable"]:
            unans += 1
            refused_ok += not ans.found_in_filings
    return {"quote_support_rate": quoted_ok / max(quoted_total, 1),
            "correct_refusal_rate": refused_ok / max(unans, 1), "n_unanswerable": unans}


if __name__ == "__main__":
    config.make_dirs()
    df = load_questions()
    result = {"date": str(date.today()), **retrieval_scores(df)}
    if "--retrieval-only" not in sys.argv:
        result.update(trust_scores(df))
    print(json.dumps(result, indent=2))
    if "--retrieval-only" in sys.argv:
        name = "retrieval"
    else:  # the first full run becomes your saved baseline
        name = "baseline" if not list((config.EVAL_DIR / "results").glob("baseline*.json")) else "run"
    out = config.EVAL_DIR / "results" / f"{name}_{date.today()}.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print("saved", out)
