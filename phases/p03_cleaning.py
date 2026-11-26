"""PHASE 3: CLEANING AND SECTIONING.

HTML -> plain text -> sections (Item 1A, Item 7, Item 2.02 ...).
Each section is saved as data/sections/{accession}_{item}.txt. The website shows these exact
files later (click-to-source), so what you save here is what gets chunked.

Run to clean everything already in data/raw:
    python -m phases.p03_cleaning
"""
import json
import re
import warnings

from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

import phases.config as config

# Some 8-K main documents are XML-like; parsing them as HTML works, so hide the harmless warning.
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# Sections worth keeping, per form. Everything else is skipped.
KEEP = {
    "10-K": {"1", "1A", "7", "7A", "8"},
    "10-Q": {"1", "1A", "2", "3"},
    "8-K": None,  # keep every item (the item number is a free label for Sprint 7)
}

ITEM = re.compile(r"^\s*item\s+(\d+(?:\.\d+)?[a-c]?)\.?\s*(.*)$", re.I | re.M)


BLOCK_TAGS = ["p", "div", "tr", "li", "ul", "ol", "table", "section",
              "h1", "h2", "h3", "h4", "h5", "h6"]


def html_to_text(html: bytes) -> str:
    """HTML -> text with line breaks ONLY at block elements (paragraphs, rows, divs).

    Inline tags (links, bold, spans) stay on the same line. Otherwise a cross-reference such as
    'see <a>Item 7</a> of this report' would put 'Item 7' alone on a line, look like a section
    heading, and cut the real section short.
    """
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "head", "ix:header"]):  # ix:header = hidden XBRL data
        tag.decompose()
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for cell in soup.find_all(["td", "th"]):
        cell.append(" ")  # cells of one table row stay on one line: "Item 1." + "BUSINESS"
    for tag in soup.find_all(BLOCK_TAGS):
        tag.insert_before("\n")
        tag.insert_after("\n")
    text = soup.get_text("").replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_sections(text: str) -> dict[str, str]:
    """Cut the text at every 'Item X' heading; keep the LONGEST block per item
    (the table of contents repeats the headings with almost no text)."""
    marks = [(m.start(), m.group(1).upper()) for m in ITEM.finditer(text)]
    sections: dict[str, str] = {}
    ends = marks[1:] + [(len(text), None)]
    for (start, item), (end, _) in zip(marks, ends):
        body = text[start:end]
        if len(body) > len(sections.get(item, "")):
            sections[item] = body
    return sections


def keep_section(form: str, item: str) -> bool:
    wanted = KEEP.get(form)
    return True if wanted is None else item in wanted


def save_section(accession: str, item: str, text: str) -> None:
    config.SECTIONS.mkdir(parents=True, exist_ok=True)
    (config.SECTIONS / f"{accession}_{item}.txt").write_text(text, encoding="utf-8")


def clean_filing(accession: str) -> dict[str, str]:
    """Read data/raw/{accession}.htm, save its sections, return {item: text}."""
    meta = json.loads((config.RAW / f"{accession}.meta.json").read_text(encoding="utf-8"))
    html = (config.RAW / f"{accession}.htm").read_bytes()
    sections = split_sections(html_to_text(html))
    kept = {i: t for i, t in sections.items() if keep_section(meta["form"], i)}
    if not kept:  # fallback from the report: whole document, labelled unknown
        kept = {"UNKNOWN": html_to_text(html)}
    for item, text in kept.items():
        save_section(accession, item, text)
    return kept


if __name__ == "__main__":
    config.make_dirs()
    for meta_file in sorted(config.RAW.glob("*.meta.json")):
        acc = meta_file.name.removesuffix(".meta.json")
        kept = clean_filing(acc)
        print(acc, "->", {k: len(v) for k, v in kept.items()})
        form = json.loads(meta_file.read_text(encoding="utf-8"))["form"]
        if form == "10-K" and len(kept.get("1A", "")) < 15000:
            print("   WARNING: Item 1A looks too short for a 10-K; the splitter may have failed on this filing")