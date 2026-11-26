"""PHASE 13: PYDANTIC ANSWER + CITATION CHECK (this is what keeps the bot honest).

The model must reply as {answer, citations[{chunk_id, quote}], found_in_filings}.
Pydantic validates the shape; then code checks every quote appears word for word inside the
CITED chunk. If a check fails: retry once with the error, then refuse.

run_rag() at the bottom is the full text-question flow (Phases 8, 10, 11, 12, 13 together).

    python -m phases.p13_answer_check "What are Apple's main risk factors?"
"""
import re
import sys

from pydantic import BaseModel, Field, ValidationError

import phases.config as config
from phases.p12_llm import SYSTEM_ANSWER, call_llm

NOT_FOUND = "Not found in the filings."


class Citation(BaseModel):
    chunk_id: str
    quote: str = Field(min_length=10)


class Answer(BaseModel):
    answer: str
    citations: list[Citation]
    found_in_filings: bool


def _norm(s: str) -> str:
    """Collapse whitespace so line breaks do not fail an otherwise word-for-word quote."""
    return re.sub(r"\s+", " ", s).strip()


def quotes_ok(ans: Answer, sources: dict[str, str]) -> bool:
    """Every quote must appear word for word inside the chunk it cites."""
    return all(_norm(c.quote) in _norm(sources.get(c.chunk_id, "")) for c in ans.citations)


def refusal() -> Answer:
    return Answer(answer=NOT_FOUND, citations=[], found_in_filings=False)


def ask(question: str, context: str, sources: dict[str, str], retries: int = 1) -> Answer:
    """sources maps chunk_id -> chunk text (the only places a quote may come from)."""
    msgs = [{"role": "system", "content": SYSTEM_ANSWER},
            {"role": "user", "content": f"Excerpts:\n{context}\n\nQuestion: {question}"}]
    for _ in range(retries + 1):
        try:
            raw = call_llm(msgs, schema=Answer.model_json_schema())
            ans = Answer.model_validate_json(raw)
            if not ans.found_in_filings:
                return refusal()
            if ans.citations and quotes_ok(ans, sources):
                return ans
            err = "Every quote must appear word for word in the chunk you cite, with its chunk_id."
        except ValidationError as e:
            err = str(e)
        msgs.append({"role": "user", "content": "Fix this and answer again: " + err})
    return refusal()


def run_rag(question: str, history: str = "") -> dict:
    """Full flow for a text question. Returns {"answer": Answer, "chunks": [...]}."""
    from phases.p10_reranking import retrieve
    from phases.p11_context import build_context

    query, where = question, None
    if config.USE_QUERY_REWRITE:
        from phases.p08_query_rewrite import plan_search, plan_to_where
        plan = plan_search(question, history)
        query, where = plan.query, plan_to_where(plan)

    chunks = retrieve(query, where=where)
    if not chunks:
        return {"answer": refusal(), "chunks": []}
    ans = ask(question, build_context(chunks), {c["id"]: c["text"] for c in chunks})
    return {"answer": ans, "chunks": chunks}


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "What are the main risk factors?"
    res = run_rag(q)
    print(res["answer"].model_dump_json(indent=2))
