"""PHASE 12: THE LLM (Qwen3 running locally through Ollama).

One small wrapper that every other phase uses to talk to the model: temperature 0 (stable
answers), a fixed context size, and an optional JSON schema (structured output).

Check that Ollama and the model work:
    ollama pull qwen3:1.7b
    python -m phases.p12_llm
"""
import phases.config as config

SYSTEM_ANSWER = (
    "Answer ONLY from the excerpts. Quote exact text. "
    "If the excerpts lack the answer, set found_in_filings to false."
)


def call_llm(messages: list[dict], schema: dict | None = None, num_ctx: int = config.LLM_NUM_CTX) -> str:
    """Return the model's reply text. Pass a JSON schema to force structured output."""
    from ollama import chat
    kwargs = {}
    if schema is not None:
        kwargs["format"] = schema
    # If Qwen3's "thinking" text breaks the JSON, try adding think=False here
    # (needs a recent ollama package) or switch the model, then re-test.
    r = chat(model=config.LLM_MODEL, messages=messages,
             options={"temperature": 0, "num_ctx": num_ctx}, **kwargs)
    return r.message.content


if __name__ == "__main__":
    print(call_llm([{"role": "user", "content": "Say hello in five words."}]))
