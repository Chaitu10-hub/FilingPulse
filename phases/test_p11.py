from phases.p11_context import build_context

chunks = [
    {
        "id": "test1",
        "text": "This is a sample filing passage.",
        "meta": {
            "company": "AAPL",
            "form": "10-K",
            "filed": "2024-01-01",
            "section": "1A",
        },
    }
]

print(build_context(chunks))