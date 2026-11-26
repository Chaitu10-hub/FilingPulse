# FilingPulse

A live, evidence-grounded SEC filing assistant, built with free tools only. Every answer quotes the
filing and says "not found" when the filings do not contain the answer.

Plan: `SPRINTS.md` (sprints by phase) · GitHub workflow: `GIT_COMMANDS.md`

## One file per phase

| Phase | File | Run it |
|---|---|---|
| 1 Data source | `phases/p01_data_source.py` | `python -m phases.p01_data_source` |
| 2 Extraction | `phases/p02_extraction.py` | `python -m phases.p02_extraction` |
| 3 Cleaning + sectioning | `phases/p03_cleaning.py` | `python -m phases.p03_cleaning` |
| 4 Chunking | `phases/p04_chunking.py` | `python -m phases.p04_chunking` |
| 5 Embedding | `phases/p05_embedding.py` | `python -m phases.p05_embedding` |
| 6 Vector store | `phases/p06_vector_store.py` | `python -m phases.p06_vector_store` |
| 7 Automation | `phases/p07_automation.py` | `python -m phases.p07_automation --once` |
| 8 Query rewrite (optional) | `phases/p08_query_rewrite.py` | `python -m phases.p08_query_rewrite` |
| 9 Hybrid search | `phases/p09_hybrid_search.py` | `python -m phases.p09_hybrid_search "question"` |
| 10 Reranking | `phases/p10_reranking.py` | `python -m phases.p10_reranking "question"` |
| 11 Context building | `phases/p11_context.py` | (used by P13) |
| 12 LLM | `phases/p12_llm.py` | `python -m phases.p12_llm` |
| 13 Answer + citation check | `phases/p13_answer_check.py` | `python -m phases.p13_answer_check "question"` |
| 14 Router, numbers, charts | `phases/p14_router_charts.py` | `python -m phases.p14_router_charts "compare revenue for Apple"` |
| 15 Backend | `phases/p15_backend.py` | `uvicorn phases.p15_backend:app --reload` |
| 16 Frontend | `frontend/` | `cd frontend && npm install && npm run dev` |
| 17 Fine-tuning | `phases/p17a_encoder_finetune.py`, `phases/p17b_decoder_lora.py` | see file headers |
| 18 Evaluation | `phases/p18_evaluation.py` | `python -m phases.p18_evaluation --retrieval-only` |

Shared settings (models, folders, chunk size, watchlist) are all in `config.py`.
Always run commands from the project folder, with the virtual environment active.

## Setup

```
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Mac/Linux: cp .env.example .env   (then put your name + email inside)
ollama pull qwen3:1.7b
pytest
```

## Folders

```
phases/      one Python file per phase
frontend/    React website (Phase 16)
tests/       offline tests (no SEC calls)
eval/        questions.csv and saved scores
data/        downloaded and processed data (NOT on GitHub; rebuilt by running the pipeline)
```

Code is a starting point: run it, read the errors, adjust. Check the SEC field names and the Chroma
arguments against your installed versions on one small example first.
