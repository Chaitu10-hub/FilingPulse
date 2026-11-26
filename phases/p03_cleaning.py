"""PHASE 3: CLEANING AND SECTIONING.

HTML -> plain text -> sections (Item 1A, Item 7, Item 2.02 ...).
Each section is saved as data/sections/{accession}_{item}.txt. The website shows these exact
files later (click-to-source), so what you save here is what gets chunked.

Run to clean everything already in data/raw:
    python -m phases.p03_cleaning
"""
import json
import re

from bs4 import BeautifulSoup

import config
import warnings
from bs4 import XMLParsedAsHTMLWarning
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
# Sections worth keeping, per form. Everything else is skipped.
KEEP = {
    "10-K": {"1", "1A", "7", "7A", "8"},
    "10-Q": {"1", "1A", "2", "3"},
    "8-K": None,  # keep every item (the item number is a free label for Sprint 7)
}

ITEM = re.compile(r"^\s*item\s+(\d+(?:\.\d+)?[a-c]?)\.?\s*(.*)$", re.I | re.M)


def html_to_text(html: bytes) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "head"]):
        tag.decompose()
    text = soup.get_text("\n").replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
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
