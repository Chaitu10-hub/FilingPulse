"""PHASE 17b: LoRA FINE-TUNE OF A SMALL DECODER (Qwen3-1.7B) for structured extraction (Sprint 7).

Plan (fill in when you reach Sprint 7):
 1. Define the schema below (what facts to pull out of an 8-K section).
 2. prompt_only_baseline(): run the base model with prompting only and save its outputs.
 3. Fix those outputs by hand -> a few hundred labelled examples in data/extraction_train.jsonl.
 4. Train with LoRA (free Colab GPU is the easy route), then compare against step 2 on held-out data.
 5. Plug the winner into the pipeline only if it is better on your evaluation set.

Fine-tuning teaches a skill and a format, not the filings themselves: retrieval still supplies facts.
"""
import json
import sys

from pydantic import BaseModel

import phases.config as config
from phases.p12_llm import call_llm


class EventFacts(BaseModel):
    """Example schema: change it to what you actually want to extract."""
    event_type: str
    counterparty: str | None = None
    amount_usd: float | None = None
    effective_date: str | None = None


PROMPT = "Extract the facts from this 8-K section into the JSON schema. Use null when a field is absent."


def prompt_only_baseline(limit: int = 50) -> None:
    out = config.DATA / "extraction_baseline.jsonl"
    with out.open("w", encoding="utf-8") as fh:
        for f in list(config.SECTIONS.glob("*.txt"))[:limit]:
            raw = call_llm([{"role": "system", "content": PROMPT},
                            {"role": "user", "content": f.read_text(encoding="utf-8")[:6000]}],
                           schema=EventFacts.model_json_schema(), num_ctx=8192)
            fh.write(json.dumps({"file": f.name, "output": raw}) + "\n")
    print("saved", out, "-> correct a few hundred by hand to make training data")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "baseline":
        prompt_only_baseline()
    else:
        print(__doc__)
