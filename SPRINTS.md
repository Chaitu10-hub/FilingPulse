# FilingPulse: sprints organised by phase

One phase = one file in `phases/`. Each sprint builds a few phases, ends with something that runs,
and ends with a git tag. Dates are suggestions (the last day stays Feb 10).

| Sprint | Dates | Phases (files) | Goal |
|---|---|---|---|
| **0** Setup | Nov 26 | none (project + GitHub) | Repo on GitHub, venv, first push |
| **1** Data in | Nov 26 - 29 | P1 `p01_data_source` · P2 `p02_extraction` · P3 `p03_cleaning` | Filings downloaded and cut into clean sections |
| **2** Index + automation | Nov 30 - Dec 4 | P4 `p04_chunking` · P5 `p05_embedding` · P6 `p06_vector_store` · P7 `p07_automation` | New filings reach the index with no manual step |
| **3** Search | Dec 5 - 10 | P9 `p09_hybrid_search` · P10 `p10_reranking` · P11 `p11_context` · P8 `p08_query_rewrite` (optional) · P18 `p18_evaluation` (retrieval part) | Right passage in the top 5, measured |
| **4** Answer | Dec 11 - 16 | P12 `p12_llm` · P13 `p13_answer_check` · P18 (trust part) | Cited, checked answers; baseline scores saved |
| **5** Website | Dec 17 - 24 | P15 `p15_backend` · P16 `frontend/` | Ask in the browser, click a citation, see the passage |
| **6** Charts | Dec 25 - Jan 5 | P14 `p14_router_charts` (+ chart parts of P15 and P16) | Chart from chat, ask about chart, CSV and PNG export |
| **7** Fine-tuning | Jan 6 - 25 | P17a `p17a_encoder_finetune` · P17b `p17b_decoder_lora` | Two models, each beating a baseline |
| **8** Final | Jan 26 - Feb 10 | P18 (final run) + write-up | Reproducible numbers and a short report |

Why this order: P7 (automation) comes right after P6 so the "7 days in a row" clock starts early.
P8 is optional and comes last in Sprint 3, because you need P18 to know if it helps.

## Sprint tracker (edit the Status column)

| Sprint | Status | Notes |
|---|---|---|
| 0 Setup | Not started | |
| 1 Data in | Not started | |
| 2 Index + automation | Not started | |
| 3 Search | Not started | |
| 4 Answer | Not started | |
| 5 Website | Not started | |
| 6 Charts | Not started | |
| 7 Fine-tuning | Not started | |
| 8 Final | Not started | |

---

## Sprint 0: Setup (Nov 26)
- [ ] Python venv + `pip install -r requirements.txt`; install Ollama and `ollama pull qwen3:1.7b`
- [ ] Copy `.env.example` to `.env`, put your name + email in it
- [ ] Create the GitHub repo and do the first push (see `GIT_COMMANDS.md`)
- [ ] `pytest` passes

**Done when:** the repo is on GitHub and `python -m phases.p01_data_source` prints "OK".

## Sprint 1: Data in (P1, P2, P3)
- [ ] P1 `p01_data_source.py`: run it, confirm HTTP 200
- [ ] P2 `p02_extraction.py`: latest 10-K/10-Q/8-K saved in `data/raw` (+ `.meta.json`)
- [ ] P3 `p03_cleaning.py`: sections saved in `data/sections`; open 5 filings and check Item 1A starts and ends in the right place
- [ ] Add your own 5 test filings to `tests/` once the splitter works

**Done when:** for 5 filings, Item 1A text starts and ends where it does in the original.

## Sprint 2: Index + automation (P4, P5, P6, P7)
- [ ] P4 `p04_chunking.py`: no chunk over 512 tokens, every chunk appears word for word in its section file
- [ ] P5 `p05_embedding.py`: similar sentences score higher than unrelated ones
- [ ] P6 `p06_vector_store.py`: run indexing twice, count stays the same
- [ ] P7 `p07_automation.py`: runs on a schedule, log shows each run

**Done when:** a new filing appears in the index with no action from you, 7 days in a row.

## Sprint 3: Search (P9, P10, P11, P8, P18 retrieval)
- [ ] Write `eval/questions.csv`: about 50 answerable + 10 unanswerable questions
- [ ] P9 `p09_hybrid_search.py` then P10 `p10_reranking.py`
- [ ] P11 `p11_context.py`: never overflows the context window
- [ ] `python -m phases.p18_evaluation --retrieval-only`: save Recall@5 and MRR
- [ ] Compare hybrid vs vector-only vs keyword-only; test the query prefix (P5)
- [ ] Optional P8: set `USE_QUERY_REWRITE = True` and keep it only if Recall@5 improves

**Done when:** for your test questions the expected passage is in the top 5, and a company filter works.

## Sprint 4: Answer (P12, P13, P18 trust)
- [ ] P12 `p12_llm.py`: model answers a test question; check Qwen3 thinking text does not break JSON
- [ ] P13 `p13_answer_check.py`: cited answer for an answerable question, "Not found in the filings." for an unanswerable one
- [ ] `python -m phases.p18_evaluation`: your first full run is saved as the **baseline**

**Done when:** one command prints Recall@5, quote-support rate and refusal rate, and the baseline file is in the repo.

## Sprint 5: Website (P15, P16)
- [ ] P15 `p15_backend.py`: `uvicorn phases.p15_backend:app --reload`, try `/health`, `/filings`, `/chat`, `/source/...` at `/docs`
- [ ] P16 `frontend/`: `cd frontend`, `npm install`, `npm run dev`
- [ ] Click-to-source works; "not found" shows clearly; error state on unknown chunk
- [ ] Record a 2-minute demo video

**Done when:** you ask a question in the browser and the citation opens the exact passage.

## Sprint 6: Charts (P14 + chart parts of P15 and P16)
- [ ] P14 `p14_router_charts.py`: check SEC tag names against one real response
- [ ] `/chat` returns charts, `/chart/ask`, `/export/csv` (already wired in `p15_backend.py`)
- [ ] `ChartCard.jsx`: source links, ask-about-chart, CSV and PNG buttons
- [ ] Add 20 numeric questions to the evaluation set; compare tool vs model alone
- [ ] Optional: change detection between consecutive filings (move to Sprint 8 if late)

**Done when:** a comparison request returns a chart where every value links to a filing, the follow-up works, and it exports.

## Sprint 7: Fine-tuning (P17a, P17b)
- [ ] Raise `MAX_PER_FORM["8-K"]` in `config.py`, re-run P7 to get a few hundred 8-K sections
- [ ] P17a: baseline (TF-IDF + logistic regression), then ModernBERT; split by date; report macro F1 and confusion matrix
- [ ] P17b: prompt-only baseline, hand-correct a few hundred examples, LoRA train, compare

**Done when:** each model beats its baseline on held-out data and numbers are saved (or you report honestly that it did not).

## Sprint 8: Final
- [ ] Re-run P18 with the final system and compare with the Sprint 4 baseline
- [ ] 6 to 8 page report: problem, method, results, failures, limits
- [ ] Tests, one-command setup, clean the repo

**Done when:** a stranger can rerun your notebook and get your numbers.

*Research and learning, not financial advice. Make no trading claims.*
