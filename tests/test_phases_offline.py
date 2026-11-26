"""Offline tests: no SEC, no models, no Ollama. Run with: pytest"""
from phases.p03_cleaning import html_to_text, keep_section, split_sections
from phases.p09_hybrid_search import rrf, words
from phases.p13_answer_check import Answer, Citation, quotes_ok
from phases.p14_router_charts import (ChartPayload, Point, Series, annual_series,
                                      chart_context, chart_to_csv)

HTML = b"""<html><head><title>x</title></head><body>
<p>Table of contents</p><p>Item 1A. Risk Factors</p><p>Item 7. MD&amp;A</p>
<p>Item 1A. Risk Factors</p><p>We depend on suppliers. Supply shortages could hurt sales a lot.</p>
<p>Item 7. MD&amp;A</p><p>Net sales rose because of strong demand for products.</p>
</body></html>"""


def test_html_to_text_strips_tags():
    t = html_to_text(HTML)
    assert "<p>" not in t and "Risk Factors" in t


def test_split_keeps_longest_block_per_item():
    s = split_sections(html_to_text(HTML))
    assert set(s) == {"1A", "7"}
    assert "suppliers" in s["1A"]          # the real section, not the table-of-contents line
    assert "Net sales" in s["7"]


def test_cross_reference_links_do_not_cut_a_section():
    filler = "Risk sentence about suppliers and demand. " * 30
    html = ("<html><body>"
            "<p>Item 1A. Risk Factors</p>"
            f"<p>{filler} For more, see <a href='#x'>Item 7</a> of this report. "
            f"<a href='#y'>Item 1B</a> is not relevant. {filler}</p>"
            "<table><tr><td>Item 1B.</td><td>Unresolved Staff Comments</td></tr></table>"
            "<p>None.</p>"
            "<p>Item 7. MD&amp;A</p><p>Sales grew.</p></body></html>").encode()
    s = split_sections(html_to_text(html))
    assert "Item 7 of this report" in s["1A"]       # the cross-reference stayed inside Item 1A
    assert s["1A"].count("Risk sentence") == 60     # nothing was cut off
    assert "Unresolved Staff Comments" in s["1B"]   # table cells joined into one heading line


def test_keep_section_rules():
    assert keep_section("10-K", "1A") and not keep_section("10-K", "5")
    assert keep_section("8-K", "2.02")


def test_rrf_rewards_agreement():
    assert rrf([["a", "b", "c"], ["b", "a", "d"]])[:2] in (["a", "b"], ["b", "a"])
    assert rrf([["x", "y"], ["z"]])[0] == "x"


def test_words():
    assert words("Going-Concern, Item 1A!") == ["going", "concern", "item", "1a"]


def test_quote_check_is_per_chunk_and_ignores_line_breaks():
    sources = {"c1": "Supply shortages could\nhurt sales a lot.", "c2": "Something else entirely here."}
    good = Answer(answer="x", found_in_filings=True,
                  citations=[Citation(chunk_id="c1", quote="Supply shortages could hurt sales")])
    wrong_chunk = Answer(answer="x", found_in_filings=True,
                         citations=[Citation(chunk_id="c2", quote="Supply shortages could hurt sales")])
    invented = Answer(answer="x", found_in_filings=True,
                      citations=[Citation(chunk_id="c1", quote="Revenue tripled overnight")])
    assert quotes_ok(good, sources)
    assert not quotes_ok(wrong_chunk, sources)
    assert not quotes_ok(invented, sources)


FACTS = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
    {"start": "2022-10-01", "end": "2023-09-30", "val": 100, "form": "10-K", "fp": "FY", "accn": "A-23", "filed": "2023-11-01"},
    {"start": "2023-10-01", "end": "2024-09-28", "val": 120, "form": "10-K", "fp": "FY", "accn": "A-24", "filed": "2024-11-01"},
    {"start": "2024-04-01", "end": "2024-06-29", "val": 30, "form": "10-Q", "fp": "Q3", "accn": "Q-24", "filed": "2024-08-01"},
]}}}}}


def test_annual_series_picks_yearly_10k_values_only():
    pts = annual_series(FACTS, ["Revenues"], 2)
    assert [p["value"] for p in pts] == [100, 120]
    assert pts[-1]["filing"] == "A-24"
    assert annual_series(FACTS, ["Nope"], 2) == []


def test_chart_csv_and_context_carry_the_filing():
    chart = ChartPayload(title="t", chart="bar", cik=1,
                         series=[Series(metric="revenue", points=[Point(period="2024-09-28", value=120, filing="A-24")])])
    csv_text = chart_to_csv(chart)
    assert csv_text.splitlines()[0] == "metric,period,value,unit,filing"
    assert "A-24" in csv_text and "A-24" in chart_context(chart)