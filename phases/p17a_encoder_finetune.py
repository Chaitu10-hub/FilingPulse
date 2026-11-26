"""PHASE 17a: FINE-TUNE AN ENCODER to classify 8-K event type (Sprint 7).

Free labels: the 8-K item number in each section file name (e.g. ACCESSION_2.02.txt = results of
operations). Split train/test BY DATE, never randomly, so the test set is truly later data.
Baseline first (TF-IDF + logistic regression), then ModernBERT-base.

This is a starting skeleton (untested). Needs a few hundred 8-K sections in data/sections, so
raise MAX_PER_FORM["8-K"] in config.py and run the pipeline (Phase 7) first.

    python -m phases.p17a_encoder_finetune baseline
    python -m phases.p17a_encoder_finetune finetune     # slow on CPU; free Colab GPU helps
"""
import json
import sys

import pandas as pd

import phases.config as config


def build_dataset() -> pd.DataFrame:
    rows = []
    for meta_file in config.RAW.glob("*.meta.json"):
        meta = json.loads(meta_file.read_text(encoding="utf-8"))
        if meta["form"] != "8-K":
            continue
        for f in config.SECTIONS.glob(f"{meta['accession']}_*.txt"):
            item = f.stem.split("_", 1)[1]
            if item == "UNKNOWN":
                continue
            rows.append({"text": f.read_text(encoding="utf-8")[:4000], "label": item, "filed": meta["filed"]})
    return pd.DataFrame(rows).sort_values("filed").reset_index(drop=True)


def time_split(df: pd.DataFrame, test_share: float = 0.2):
    cut = int(len(df) * (1 - test_share))
    return df.iloc[:cut], df.iloc[cut:]  # oldest -> train, newest -> test


def baseline() -> None:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import confusion_matrix, f1_score
    from sklearn.pipeline import make_pipeline

    train, test = time_split(build_dataset())
    model = make_pipeline(TfidfVectorizer(max_features=20000), LogisticRegression(max_iter=1000))
    model.fit(train["text"], train["label"])
    pred = model.predict(test["text"])
    print("macro F1:", f1_score(test["label"], pred, average="macro"))
    print(confusion_matrix(test["label"], pred))


def finetune() -> None:
    """ModernBERT-base classifier. TODO in Sprint 7: label mapping, Trainer, save scores to eval/results."""
    from datasets import Dataset
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, Trainer, TrainingArguments

    df = build_dataset()
    labels = sorted(df["label"].unique())
    l2i = {l: i for i, l in enumerate(labels)}
    train, test = time_split(df)
    tok = AutoTokenizer.from_pretrained("answerdotai/ModernBERT-base")

    def enc(d: pd.DataFrame) -> Dataset:
        ds = Dataset.from_dict({"text": d["text"].tolist(), "label": [l2i[x] for x in d["label"]]})
        return ds.map(lambda b: tok(b["text"], truncation=True, max_length=512), batched=True)

    model = AutoModelForSequenceClassification.from_pretrained(
        "answerdotai/ModernBERT-base", num_labels=len(labels))
    args = TrainingArguments(output_dir="models/encoder", num_train_epochs=3,
                             per_device_train_batch_size=8, report_to=[])
    Trainer(model=model, args=args, train_dataset=enc(train), eval_dataset=enc(test), processing_class=tok).train()


if __name__ == "__main__":
    {"baseline": baseline, "finetune": finetune}.get(sys.argv[1] if len(sys.argv) > 1 else "", baseline)()
