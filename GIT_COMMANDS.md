# GitHub from VS Code: setup once, then save every time

Git does not upload on every keystroke. A change reaches GitHub when you **commit** and **push**.
Below: the one-time setup, then three ways to make that a single step. Pick one.

## One-time setup (Sprint 0)

1. Install Git: https://git-scm.com/downloads. Create a free account at https://github.com.
2. Open the `FilingPulse` folder in VS Code (File > Open Folder). Open the terminal (Ctrl+`).
3. Tell git who you are (use the email of your GitHub account):

```
git config --global user.name "Chaitanya"
git config --global user.email "chaitanyasai10.gajula@gmail.com"
```

4. Make the local repo and the first commit:

```
git init -b main
git add .
git commit -m "Initial project structure"
```

5. Create an EMPTY repo on GitHub: github.com > New repository > name `FilingPulse` > do NOT add a README. Then connect and push:

```
git remote add origin https://github.com/Chaitu10-hub/FilingPulse.git
git push -u origin main
```

The first push opens a browser sign-in (or asks for a personal access token as the password).
Alternative with the GitHub CLI: `gh auth login`, then `gh repo create FilingPulse --public --source=. --push`.

6. Before the first commit, check `.env` is NOT listed by `git status` (it holds your email and must stay private).

## Save to GitHub every time (choose one)

**A. One command (works everywhere, recommended):**

```
python save.py "P03 cleaning: split sections"
```

**B. Click in VS Code:** `.vscode/settings.json` is already set up. Open Source Control (Ctrl+Shift+G), type a message in the box, press **Ctrl+Enter** (Cmd+Enter on Mac). VS Code commits all changes and pushes.

**C. Plain git commands:**

```
git add -A
git commit -m "P03 cleaning: split sections"
git push
```

Optional: the VS Code extension **GitDoc** commits and pushes on every save. It works, but fills the history with hundreds of tiny commits, so most people prefer A or B.

## Commit message for each phase file

Use the phase number first, so the GitHub history reads like your plan.

| File | Commit message |
|---|---|
| `phases/p01_data_source.py` | `P01 data source: SEC urls and headers` |
| `phases/p02_extraction.py` | `P02 extraction: EDGAR client and download` |
| `phases/p03_cleaning.py` | `P03 cleaning: html to text and sections` |
| `phases/p04_chunking.py` | `P04 chunking: token windows and metadata` |
| `phases/p05_embedding.py` | `P05 embedding: bge-small` |
| `phases/p06_vector_store.py` | `P06 vector store: Chroma upsert` |
| `phases/p07_automation.py` | `P07 automation: scheduled pipeline` |
| `phases/p08_query_rewrite.py` | `P08 query rewrite (optional)` |
| `phases/p09_hybrid_search.py` | `P09 hybrid search: BM25 + vectors + RRF` |
| `phases/p10_reranking.py` | `P10 reranking: cross-encoder` |
| `phases/p11_context.py` | `P11 context builder` |
| `phases/p12_llm.py` | `P12 LLM wrapper` |
| `phases/p13_answer_check.py` | `P13 answer schema and citation check` |
| `phases/p14_router_charts.py` | `P14 router, numbers tool and charts` |
| `phases/p15_backend.py` | `P15 backend: FastAPI endpoints` |
| `frontend/` | `P16 frontend: React chat and source viewer` |
| `phases/p17a_encoder_finetune.py` | `P17a encoder fine-tune` |
| `phases/p17b_decoder_lora.py` | `P17b decoder LoRA` |
| `phases/p18_evaluation.py` | `P18 evaluation` |

## Finish a sprint: tag it

```
python save.py "Sprint 1 done: data in"
git tag sprint-1
git push --tags
```

## Useful commands

```
git status              # what changed
git log --oneline       # history
git pull                # get changes made elsewhere (do this before working on a second computer)
git restore phases/p03_cleaning.py   # throw away UNSAVED edits to one file
git revert HEAD         # undo the last commit safely (creates a new commit)
```

## If something goes wrong

- **"rejected ... fetch first"**: GitHub has changes you do not have. Run `git pull --rebase`, then `git push`.
- **"Authentication failed"**: use the browser sign-in, or a personal access token (GitHub > Settings > Developer settings) as the password.
- **You committed `.env` or a big `data/` folder by mistake**: stop, do not push. Run `git rm -r --cached data .env`, commit, then push. If it was already pushed, change anything that was secret (it stays in the history).
- **Large files**: GitHub rejects files over 100 MB. `data/` is already in `.gitignore` for this reason.
