"""PHASE 11: CONTEXT BUILDING (pack the best chunks into a token budget).

Chunks are added in rank order until CONTEXT_BUDGET tokens are used. Each chunk is labelled
with its ID, company, form, date and item so the LLM can cite it. The embedding tokenizer only
approximates the LLM's own count, so the budget keeps a safety margin inside num_ctx.
"""
import phases.config as config
from phases.p04_chunking import get_tokenizer


def build_context(chunks: list[dict], budget: int = config.CONTEXT_BUDGET) -> str:
    tok = get_tokenizer()
    out, used = [], 0
    for c in chunks:
        n = len(tok.encode(c["text"], add_special_tokens=False))
        if used + n > budget:
            break
        m = c["meta"]
        head = f"[{c['id']}] {m['company']} {m['form']} {m['filed']} Item {m['section']}"
        out.append(head + "\n" + c["text"])
        used += n
    return "\n\n".join(out)
