"""Fetch a reproducible 50-sample evaluation corpus from public HuggingFace datasets."""
import json
from pathlib import Path
import httpx

SOURCES = [
    ("abisee/cnn_dailymail", "3.0.0", "test", "News_Articles", "article", "highlights"),
    ("EdinburghNLP/xsum", "default", "test", "Blog_Editorial", "document", "summary"),
    ("knkarthick/dialogsum", "default", "test", "Conversational_Dialogue", "dialogue", "summary"),
    ("ccdv/arxiv-summarization", "section", "test", "Academic_Technical", "article", "abstract"),
    ("FiscalNote/billsum", "default", "test", "Longform_Policy", "text", "summary"),
]


def main():
    out_path = Path(__file__).resolve().parent / "eval_corpus_50.jsonl"
    samples = []
    with httpx.Client(timeout=30.0) as client:
        for ds, cfg, split, category, text_col, sum_col in SOURCES:
            url = f"https://datasets-server.huggingface.co/rows?dataset={ds}&config={cfg}&split={split}&offset=0&length=15"
            resp = client.get(url)
            resp.raise_for_status()
            rows = resp.json().get("rows", [])
            count = 0
            for idx, item in enumerate(rows):
                row = item.get("row", {})
                text = str(row.get(text_col, "")).strip()
                ref = str(row.get(sum_col, "")).strip()
                if len(text.split()) < 40 or len(ref.split()) < 8:
                    continue
                count += 1
                samples.append({
                    "sample_id": f"{category.lower()}_{count:02d}",
                    "category": category,
                    "source_dataset": ds,
                    "source_split": split,
                    "source_row": idx,
                    "transcript": text,
                    "reference_summary": ref,
                })
                if count == 10:
                    break
            print(f"Fetched {count} samples for {category} from {ds}")

    with open(out_path, "w", encoding="utf-8") as f:
        for s in samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    print(f"Saved {len(samples)} total samples to {out_path}")


if __name__ == "__main__":
    main()
