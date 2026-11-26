"""PHASE 15: BACKEND (FastAPI). Connects every phase to the website.

Run from the project folder:
    uvicorn phases.p15_backend:app --reload
Then open http://127.0.0.1:8000/docs to try each endpoint.

Sprint 5 uses: /health, /filings, /chat (text answers), /source/{chunk_id}
Sprint 6 adds : charts inside /chat, /chart/ask, /export/csv
"""
import pathlib

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import phases.config as config
from phases.p06_vector_store import get_collection
from phases.p13_answer_check import run_rag

app = FastAPI(title="FilingPulse")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["*"], allow_headers=["*"])


class ChatIn(BaseModel):
    message: str
    history: str = ""


@app.get("/health")
def health():
    return {"ok": True, "chunks": get_collection().count()}


@app.get("/filings")
def filings():
    """One row per indexed filing (read from chunk metadata)."""
    got = get_collection().get(include=["metadatas"])
    seen: dict[str, dict] = {}
    for m in got["metadatas"]:
        seen.setdefault(m["accession"], {k: m[k] for k in ("accession", "company", "form", "filed", "url")})
    return sorted(seen.values(), key=lambda r: r["filed"], reverse=True)


@app.post("/chat")
def chat(q: ChatIn):
    # Sprint 6: send numeric questions to the numbers tool, everything else to RAG.
    from phases.p14_router_charts import ask_router, run_compare
    route = ask_router(q.message)
    if route.intent == "compare" and route.compare:
        return {"type": "chart", "data": run_compare(route.compare)}
    res = run_rag(q.message, q.history)
    return {"type": "answer", "data": res["answer"]}


@app.get("/source/{chunk_id}")
def source(chunk_id: str, quote: str = ""):
    """Click-to-source: the whole section text plus the span to highlight."""
    col = get_collection()
    got = col.get(ids=[chunk_id])
    if not got["ids"]:
        raise HTTPException(404, "chunk not found")
    m = got["metadatas"][0]
    path = pathlib.Path(config.SECTIONS) / f"{m['accession']}_{m['section']}.txt"
    if not path.exists():
        raise HTTPException(404, "section file not found")
    text = path.read_text(encoding="utf-8")
    idx = text.find(quote) if quote else -1
    if idx >= 0:
        start, end = idx, idx + len(quote)
    else:  # quote not found verbatim: fall back to the stored chunk position
        start, end = m["char_start"], m["char_end"]
    return {"meta": m, "text": text, "start": start, "end": end}


# ---- Sprint 6 --------------------------------------------------------------------------------
from phases.p14_router_charts import ChartPayload, ask_about_chart, chart_to_csv  # noqa: E402


class ChartQuestion(BaseModel):
    question: str
    chart: ChartPayload


@app.post("/chart/ask")
def chart_ask(q: ChartQuestion):
    return ask_about_chart(q.question, q.chart)


@app.post("/export/csv")
def export_csv(chart: ChartPayload):
    return StreamingResponse(iter([chart_to_csv(chart)]), media_type="text/csv",
                             headers={"Content-Disposition": "attachment; filename=comparison.csv"})
