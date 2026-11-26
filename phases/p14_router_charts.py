"""PHASE 14: ROUTER, NUMBERS TOOL AND CHARTS.

"Compare revenue for the last 2 years" -> a chart built from REAL numbers (SEC XBRL company
facts). The LLM only fills a small validated form; it never writes a number.

Also here: ask-about-chart (numbers from the chart + explanation from the MD&A text) and CSV export.
SEC field and tag names are from memory: check them against one real response before relying on them.

    python -m phases.p14_router_charts "compare revenue and net income for Apple for 2 years"
"""
import csv
import io
import json
import sys
from datetime import date
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field

import phases.config as config
from phases.p01_data_source import TICKERS_URL, facts_url
from phases.p02_extraction import get

# ---- 1. Forms the model fills in ------------------------------------------------------------
METRICS = {  # our name -> SEC tag names to try, in order
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax"],
    "net_income": ["NetIncomeLoss"],
    "total_assets": ["Assets"],
}


class CompareRequest(BaseModel):
    company: str
    metrics: list[Literal["revenue", "net_income", "total_assets"]]
    years: int = Field(default=2, ge=1, le=5)


class Route(BaseModel):
    intent: Literal["compare", "question"]
    compare: CompareRequest | None = None


# ---- 2. Router ------------------------------------------------------------------------------
ROUTER_PROMPT = (
    "Decide if the user wants a numeric comparison over time (intent compare) or a question "
    "about filing text (intent question). For compare, fill in the compare fields."
)
COMPARE_WORDS = ("compare", "trend", "over the past", "last 2 years", "last two years", "chart", "graph")


def ask_router(message: str) -> Route:
    from phases.p12_llm import call_llm
    try:
        raw = call_llm([{"role": "system", "content": ROUTER_PROMPT},
                        {"role": "user", "content": message}],
                       schema=Route.model_json_schema(), num_ctx=4096)
        return Route.model_validate_json(raw)
    except Exception:
        return Route(intent="question")  # fall back to text answers


def looks_like_compare(message: str) -> bool:
    """Keyword backup if the model-based router is unreliable."""
    m = message.lower()
    return any(w in m for w in COMPARE_WORDS)


# ---- 3. Numbers from SEC structured data ----------------------------------------------------
@lru_cache(maxsize=1)
def _tickers() -> list[dict]:
    raw = json.loads(get(TICKERS_URL, "company_tickers.json"))
    return list(raw.values())  # each: {"cik_str", "ticker", "title"}


def find_cik(name: str) -> int | None:
    n = name.lower().strip()
    for key, cik in config.WATCHLIST.items():  # your own watchlist wins
        if key in n or n in key:
            return cik
    rows = _tickers()
    for r in rows:
        if r["ticker"].lower() == n:
            return int(r["cik_str"])
    for r in rows:
        if r["title"].lower().startswith(n):
            return int(r["cik_str"])
    for r in rows:
        if n in r["title"].lower():
            return int(r["cik_str"])
    return None


def company_facts(cik: int) -> dict:
    return json.loads(get(facts_url(cik), f"facts_{cik}_{date.today()}.json"))


def annual_series(facts: dict, tags: list[str], years: int) -> list[dict]:
    """Yearly values from 10-K filings: [{"period", "value", "filing"}], oldest first."""
    usgaap = facts["facts"]["us-gaap"]
    for tag in tags:
        rows = usgaap.get(tag, {}).get("units", {}).get("USD", [])
        best: dict[str, dict] = {}
        for u in rows:
            if u.get("form") != "10-K" or u.get("fp") != "FY":
                continue
            if "start" in u:  # flow items (revenue, income): about one year long
                days = (date.fromisoformat(u["end"]) - date.fromisoformat(u["start"])).days
                if not 350 <= days <= 380:
                    continue
            if u["end"] not in best or u["filed"] > best[u["end"]]["filed"]:
                best[u["end"]] = u
        if best:
            ends = sorted(best)[-years:]
            return [{"period": e, "value": best[e]["val"], "filing": best[e]["accn"]} for e in ends]
    return []


# ---- 4. Chart payload -----------------------------------------------------------------------
class Point(BaseModel):
    period: str
    value: float
    filing: str  # accession number: links to the source filing


class Series(BaseModel):
    metric: str
    unit: str = "USD"
    points: list[Point]


class ChartPayload(BaseModel):
    title: str
    chart: Literal["line", "bar"]
    cik: int | None = None
    series: list[Series]
    missing: list[str] = []  # shown as "not available"


def run_compare(req: CompareRequest) -> ChartPayload:
    cik = find_cik(req.company)
    facts = company_facts(cik) if cik else None
    series, missing = [], []
    for m in req.metrics:
        pts = annual_series(facts, METRICS[m], req.years) if facts else []
        if pts:
            series.append(Series(metric=m, points=[Point(**p) for p in pts]))
        else:
            missing.append(m)
    return ChartPayload(title=f"{req.company}: {', '.join(req.metrics)}", chart="bar",
                        cik=cik, series=series, missing=missing)


# ---- 5. Ask about this chart ----------------------------------------------------------------
def chart_context(chart: ChartPayload) -> str:
    lines = ["[chart] Chart: " + chart.title]
    for s in chart.series:
        for p in s.points:
            lines.append(f"{s.metric} {p.period}: {p.value:,.0f} {s.unit} (filing {p.filing})")
    return "\n".join(lines)


def ask_about_chart(question: str, chart: ChartPayload):
    from phases.p10_reranking import retrieve
    from phases.p11_context import build_context
    from phases.p13_answer_check import ask

    where = {"$and": [{"cik": chart.cik}, {"section": {"$in": ["7", "2"]}}]} if chart.cik else None
    chunks = retrieve(question, where=where)
    chart_text = chart_context(chart)
    context = chart_text + "\n\n" + build_context(chunks)
    sources = {c["id"]: c["text"] for c in chunks}
    sources["chart"] = chart_text  # numbers may be quoted from the chart as chunk_id "chart"
    return ask(question, context, sources)


# ---- 6. CSV export (PNG export happens in the browser) --------------------------------------
def chart_to_csv(chart: ChartPayload) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["metric", "period", "value", "unit", "filing"])
    for s in chart.series:
        for p in s.points:
            w.writerow([s.metric, p.period, p.value, s.unit, p.filing])
    return buf.getvalue()


if __name__ == "__main__":
    msg = " ".join(sys.argv[1:]) or "compare revenue and net income for Apple for 2 years"
    route = ask_router(msg)
    print(route)
    if route.intent == "compare" and route.compare:
        print(run_compare(route.compare).model_dump_json(indent=2))
