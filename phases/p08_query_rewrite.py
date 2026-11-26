"""PHASE 8 (OPTIONAL): QUERY REWRITE AND PARSING.

The LLM turns the user's message into a standalone search query plus filters
(company, form, section). If anything fails, we fall back to the raw question, no filters.
Keep this phase ONLY if Recall@5 improves on your evaluation set (Phase 18).
Turn it on with USE_QUERY_REWRITE = True in config.py.

    python -m phases.p08_query_rewrite
"""
from typing import Optional

from pydantic import BaseModel, Field

import phases.config as config


class SearchPlan(BaseModel):
    query: str = Field(min_length=3)
    company: Optional[str] = None  # name as the user wrote it
    form: Optional[str] = None     # "10-K", "10-Q" or "8-K"
    section: Optional[str] = None  # for example "1A" or "7"


PLAN_SYSTEM = (
    "Rewrite the last user message as a standalone search query for SEC filings. "
    "Use the history to resolve words like 'it' or 'the year before'. "
    "Fill company, form or section only if the user stated them."
)


def plan_search(question: str, history: str = "") -> SearchPlan:
    from ollama import chat
    msg = f"History:\n{history}\n\nMessage: {question}"
    try:
        r = chat(model=config.LLM_MODEL,
                 messages=[{"role": "system", "content": PLAN_SYSTEM},
                           {"role": "user", "content": msg}],
                 format=SearchPlan.model_json_schema(),
                 options={"temperature": 0, "num_ctx": 4096})
        return SearchPlan.model_validate_json(r.message.content)
    except Exception:
        return SearchPlan(query=question)


def plan_to_where(plan: SearchPlan):
    """Turn the plan into a Chroma metadata filter (or None)."""
    conds = []
    if plan.form in config.FORMS:
        conds.append({"form": plan.form})
    if plan.section:
        conds.append({"section": plan.section.upper()})
    name = (plan.company or "").lower()
    for key, cik in config.WATCHLIST.items():
        if key in name:
            conds.append({"cik": cik})  # cik is stored as a number in the metadata
            break
    if not conds:
        return None
    return conds[0] if len(conds) == 1 else {"$and": conds}


if __name__ == "__main__":
    p = plan_search("and the year before?", history="User asked about Apple's risk factors.")
    print(p, plan_to_where(p))
