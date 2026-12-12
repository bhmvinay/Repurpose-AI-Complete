"""Generation evaluation using a 50-sample transcript corpus.

Never creates evaluation data or fabricates scores. A real corpus must be
supplied with --input. Fields accepted for each record:
  transcript/text/source/input, and optional sample_id/id/name.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
import zipfile
from pathlib import Path
from typing import Iterable
from xml.sax.saxutils import escape

import numpy as np


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine.pipelines.generation_llm import caption as conditioned_caption


EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
PLAIN_PROMPT = "Write a social media caption for this content"
PLATFORM_LIMITS = {"Instagram": 2200, "X": 280, "LinkedIn": 3000}
PLATFORM_HASHTAG_RANGES = {"Instagram": (5, 8), "X": (1, 8), "LinkedIn": (3, 5)}

CAPTION_FIELDS = [
    "sample_id", "platform", "method", "prompt", "tone", "caption", "character_count",
    "hashtag_count", "char_limit", "char_limit_compliant", "hashtag_count_compliant",
    "required_element_compliant", "overall_compliant", "embedding_similarity",
    "random_pair_similarity", "error",
]

HASHTAG_FIELDS = [
    "sample_id", "method", "blind_label", "hashtag", "rank", "relevant",
]

RATING_FIELDS = [
    "pair_id", "sample_id", "platform", "X_text", "Y_text", "relevance", "creativity",
    "tone_match", "preferred",
]

ANSWER_FIELDS = [
    "pair_id", "sample_id", "platform", "X_method", "Y_method",
]


def load_corpus(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Evaluation corpus not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".csv":
        with open(path, "r", newline="", encoding="utf-8-sig") as handle:
            records = list(csv.DictReader(handle))
    elif suffix == ".jsonl":
        with open(path, "r", encoding="utf-8") as handle:
            records = [json.loads(line) for line in handle if line.strip()]
    elif suffix == ".json":
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
            records = data if isinstance(data, list) else None
            if records is None:
                for key in ("samples", "evaluation", "data", "records"):
                    if isinstance(data, dict) and isinstance(data.get(key), list):
                        records = data[key]
                        break
            if records is None:
                raise ValueError("JSON object did not contain a recognized samples/evaluation/data/records list")
    else:
        raise ValueError("Unsupported corpus format; use CSV, JSON, or JSONL")

    normalized = []
    for index, record in enumerate(records, 1):
        transcript = None
        for key in ("transcript", "text", "source", "input"):
            if key in record and record[key] is not None:
                transcript = str(record[key]).strip()
                break
        if not transcript:
            raise ValueError(f"Record {index} has no transcript/text/source/input field")

        sample_id = None
        for key in ("sample_id", "id", "name"):
            if key in record and record[key] is not None:
                sample_id = str(record[key]).strip()
                break
        normalized.append({
            "sample_id": sample_id or f"sample_{index:03d}",
            "transcript": transcript,
        })

    if len(normalized) != 50:
        raise ValueError(f"Expected exactly 50 evaluation records, found {len(normalized)}")
    return normalized


def plain_gpt4o_caption(transcript: str) -> tuple[str, str | None]:
    try:
        from openai import OpenAI
        from app.core.config import settings

        if not settings.OPENAI_API_KEY:
            return "", "ExternalServiceException: OPENAI_API_KEY is not configured"

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": PLAIN_PROMPT},
                {"role": "user", "content": transcript},
            ],
            temperature=0,
            max_tokens=800,
        )
        text = response.choices[0].message.content
        return (text.strip() if text else ""), None
    except Exception as exc:
        return "", f"{type(exc).__name__}: {exc}"


def hashtag_count(text: str) -> int:
    return len(re.findall(r"(?:^|\s)[#＃][A-Za-z0-9_]+", text))


def is_required_element_compliant(platform: str, caption: str) -> bool:
    if not caption.strip():
        return False
    if hashtag_count(caption) == 0:
        return False

    # Deterministic required checks: platform character/hashtag limits and CTA
    # presence. CTA detection is deliberately simple and observable in text.
    cta_patterns = (
        r"\b(comment|share|save|follow|tag|click|join|subscribe|reply|learn|visit|try)\b",
        r"[?!]",
    )
    if platform == "X":
        return True
    if platform == "Instagram":
        return bool(re.search(cta_patterns[0], caption, re.IGNORECASE) or re.search(cta_patterns[1], caption))
    if platform == "LinkedIn":
        return bool(re.search(cta_patterns[0], caption, re.IGNORECASE) or re.search(cta_patterns[1], caption))
    return True


def compliance_row(platform: str, method: str, caption: str) -> dict:
    char_limit = PLATFORM_LIMITS[platform]
    char_ok = len(caption) <= char_limit
    count = hashtag_count(caption)
    low, high = PLATFORM_HASHTAG_RANGES[platform]
    hashtag_ok = low <= count <= high
    required_ok = is_required_element_compliant(platform, caption)
    return {
        "character_count": len(caption),
        "hashtag_count": count,
        "char_limit": char_limit,
        "char_limit_compliant": char_ok,
        "hashtag_count_compliant": hashtag_ok,
        "required_element_compliant": required_ok,
        "overall_compliant": char_ok and hashtag_ok and required_ok,
    }


def load_embedding_model():
    try:
        from sentence_transformers import SentenceTransformer
        from app.ai_engine.config import model_config
        model = SentenceTransformer(
            EMBEDDING_MODEL,
            cache_folder=model_config.hf_cache_dir,
        )
        return model, None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


def cosine_similarity(model, text_a: str, text_b: str) -> float | None:
    if model is None:
        return None
    try:
        vectors = model.encode([text_a, text_b], convert_to_numpy=True, normalize_embeddings=True)
        return round(float(np.dot(vectors[0], vectors[1])), 6)
    except Exception:
        return None


def static_keyword_hashtags(transcript: str, count: int = 10) -> list[str]:
    stopwords = {
        "the", "and", "for", "that", "with", "this", "from", "have", "are", "was", "were",
        "your", "you", "our", "will", "can", "but", "not", "into", "about", "than", "then",
        "also", "more", "most", "how", "what", "when", "where", "why", "because", "their",
        "they", "them", "there", "been", "which", "while", "would", "could", "should",
    }
    words = re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}", transcript.lower())
    frequencies = {}
    for word in words:
        if word not in stopwords:
            frequencies[word] = frequencies.get(word, 0) + 1

    ranked = sorted(frequencies, key=lambda word: (-frequencies[word], word))
    return [f"#{word.replace('-', '')}" for word in ranked[:count]]


def current_hashtags(transcript: str, platform: str) -> tuple[list[str], str | None]:
    try:
        from app.ai_engine.pipelines.generation_llm import hashtags
        result = hashtags(transcript, platform, 10)
        return result.get("hashtags", []), None
    except Exception as exc:
        return [], f"{type(exc).__name__}: {exc}"


def write_csv(path: Path, fields: list[str], rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    return str(value)


def excel_column(index: int) -> str:
    result = ""
    while index:
        index, remainder = divmod(index - 1, 26)
        result = chr(65 + remainder) + result
    return result


def worksheet_xml(headers: list[str], rows: list[list]) -> str:
    def row_xml(row_index: int, values: list) -> str:
        cells = []
        for column_index, value in enumerate(values, 1):
            ref = f"{excel_column(column_index)}{row_index}"
            text = escape(cell(value))
            cells.append(f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>')
        return f'<row r="{row_index}">{"".join(cells)}</row>'

    xml_rows = [row_xml(1, headers)]
    xml_rows.extend(row_xml(index, row) for index, row in enumerate(rows, 2))
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        '<sheetViews><sheetView workbookViewId="0"/></sheetViews><sheetFormatPr defaultRowHeight="15"/>'
        '<cols><col min="1" max="20" width="18" customWidth="1"/></cols>'
        f"<sheetData>{''.join(xml_rows)}</sheetData></worksheet>"
    )


def write_xlsx(path: Path, sheets: list[tuple[str, list[str], list[list]]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/_rels/workbook.xml.rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/></Types>''')

        archive.writestr("_rels/.rels", '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>''')

        sheet_xml = []
        workbook_sheets = []
        rels = []
        for index, (name, headers, rows) in enumerate(sheets, 1):
            sheet_xml.append((f"xl/worksheets/sheet{index}.xml", worksheet_xml(headers, rows)))
            workbook_sheets.append(f'<sheet name="{escape(name)}" sheetId="{index}" r:id="rId{index}"/>')
            rels.append(f'<Relationship Id="rId{index}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{index}.xml"/>')

        archive.writestr("xl/workbook.xml", '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>''' + ''.join(workbook_sheets) + '</sheets></workbook>')
        archive.writestr("xl/_rels/workbook.xml.rels", '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">''' + ''.join(rels) + '</Relationships>')

        for path_name, xml in sheet_xml:
            archive.writestr(path_name, xml)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate 50 generation samples")
    parser.add_argument("--input", type=Path, required=True, help="CSV, JSON, or JSONL with 50 transcripts")
    parser.add_argument("--output-dir", type=Path, default=BACKEND_DIR / "results")
    parser.add_argument("--seed", type=int, default=2026)
    return parser


def main() -> int:
    args = parse_args().parse_args()
    try:
        corpus = load_corpus(args.input)
    except Exception as exc:
        print(f"Evaluation aborted: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2

    embedding_model, embedding_error = load_embedding_model()

    caption_rows = []
    hashtag_rows = []
    rating_rows = []
    answer_rows = []

    rng = random.Random(args.seed)

    for record in corpus:
        transcript = record["transcript"]
        sample_id = record["sample_id"]

        unrelated_index = (corpus.index(record) + 1) % len(corpus)
        unrelated_transcript = corpus[unrelated_index]["transcript"]

        for platform in ("Instagram", "X", "LinkedIn"):
            try:
                conditioned = conditioned_caption(transcript, platform, "professional")
                conditioned_text = conditioned.get("text", "")
                conditioned_error = None
            except Exception as exc:
                conditioned_text = ""
                conditioned_error = f"{type(exc).__name__}: {exc}"

            plain_text, plain_error = plain_gpt4o_caption(transcript)

            pair = [("conditioned", conditioned_text, conditioned_error), ("plain", plain_text, plain_error)]
            for method, text, method_error in pair:
                checks = compliance_row(platform, method, text)
                embedding_similarity = cosine_similarity(embedding_model, text, transcript)
                random_similarity = cosine_similarity(embedding_model, text, unrelated_transcript)

                caption_rows.append({
                    "sample_id": sample_id,
                    "platform": platform,
                    "method": method,
                    "prompt": (
                        f"Write one scroll-stopping professional caption for {platform} based on the source content. Return only the caption."
                        if method == "conditioned" else PLAIN_PROMPT
                    ),
                    "tone": "professional" if method == "conditioned" else "not_specified",
                    "caption": text,
                    **checks,
                    "embedding_similarity": embedding_similarity,
                    "random_pair_similarity": random_similarity,
                    "error": "; ".join(error for error in (method_error, embedding_error) if error),
                })

            blinded = [("X", "conditioned", conditioned_text), ("Y", "plain", plain_text)]
            if rng.random() < 0.5:
                blinded = [("X", "plain", plain_text), ("Y", "conditioned", conditioned_text)]
            pair_id = f"{sample_id}-{platform}"
            rating_rows.append({
                "pair_id": pair_id,
                "sample_id": sample_id,
                "platform": platform,
                "X_text": next(text for label, method, text in blinded if label == "X"),
                "Y_text": next(text for label, method, text in blinded if label == "Y"),
                "relevance": "",
                "creativity": "",
                "tone_match": "",
                "preferred": "",
            })
            answer_rows.append({
                "pair_id": pair_id,
                "sample_id": sample_id,
                "platform": platform,
                "X_method": next(method for label, method, text in blinded if label == "X"),
                "Y_method": next(method for label, method, text in blinded if label == "Y"),
            })

        current_tags, current_error = current_hashtags(transcript, "Instagram")
        static_tags = static_keyword_hashtags(transcript, 10)

        current_blind = "A" if rng.random() < 0.5 else "B"
        static_blind = "B" if current_blind == "A" else "A"
        for rank, hashtag in enumerate(current_tags[:10], 1):
            hashtag_rows.append({
                "sample_id": sample_id,
                "method": "current_system",
                "blind_label": current_blind,
                "hashtag": hashtag,
                "rank": rank,
                "relevant": "",
            })
        for rank, hashtag in enumerate(static_tags[:10], 1):
            hashtag_rows.append({
                "sample_id": sample_id,
                "method": "static_keyword_matching",
                "blind_label": static_blind,
                "hashtag": hashtag,
                "rank": rank,
                "relevant": "",
            })

    args.output_dir.mkdir(parents=True, exist_ok=True)

    raw_caption_path = args.output_dir / "generation_captions_raw.csv"
    raw_hashtag_path = args.output_dir / "generation_hashtags_raw.csv"
    compliance_path = args.output_dir / "generation_compliance.csv"
    answer_key_path = args.output_dir / "rating_answer_key.csv"

    write_csv(raw_caption_path, CAPTION_FIELDS, caption_rows)
    write_csv(raw_hashtag_path, HASHTAG_FIELDS, hashtag_rows)

    compliance_rows = []
    for platform in ("Instagram", "X", "LinkedIn"):
        for method in ("conditioned", "plain"):
            matching = [row for row in caption_rows if row["platform"] == platform and row["method"] == method]
            if not matching:
                compliant_pct = None
            else:
                compliant_pct = round(100.0 * sum(bool(row["overall_compliant"]) for row in matching) / len(matching), 2)
            compliance_rows.append({
                "platform": platform,
                "method": method,
                "sample_count": len(matching),
                "compliant_count": sum(bool(row["overall_compliant"]) for row in matching),
                "compliant_percent": compliant_pct,
                "character_limit": PLATFORM_LIMITS[platform],
                "required_hashtag_range": f"{PLATFORM_HASHTAG_RANGES[platform][0]}-{PLATFORM_HASHTAG_RANGES[platform][1]}",
                "required_elements": "non-empty text; at least one hashtag; Instagram/LinkedIn CTA or question mark",
            })
    write_csv(compliance_path, [
        "platform", "method", "sample_count", "compliant_count", "compliant_percent",
        "character_limit", "required_hashtag_range", "required_elements",
    ], compliance_rows)

    write_csv(answer_key_path, ANSWER_FIELDS, answer_rows)

    rating_sheet_path = args.output_dir / "rating_sheet.xlsx"
    rubric_headers = ["criterion", "1", "2", "3", "4", "5"]
    rubric_rows = [
        ["Relevance", "Unrelated", "Mostly unrelated", "Somewhat relevant", "Relevant", "Highly relevant"],
        ["Creativity", "Generic", "Low originality", "Moderate originality", "Creative", "Highly creative"],
        ["Tone match", "Wrong tone", "Mostly wrong", "Mixed", "Good match", "Excellent match"],
        ["Preferred", "Choose X or Y", "", "", "", ""],
    ]
    write_xlsx(rating_sheet_path, [
        ("Ratings", RATING_FIELDS, [list(row[field] for field in RATING_FIELDS) for row in rating_rows]),
        ("Rubric", rubric_headers, rubric_rows),
    ])

    hashtag_blind_path = args.output_dir / "generation_hashtags_blind.csv"
    write_csv(hashtag_blind_path, HASHTAG_FIELDS, hashtag_rows)

    print(f"Embedding model: {EMBEDDING_MODEL}")
    print(f"Caption raw: {raw_caption_path}")
    print(f"Hashtag sheet data: {raw_hashtag_path}")
    print(f"Compliance table: {compliance_path}")
    print(f"Rating sheet: {rating_sheet_path}")
    print(f"Answer key: {answer_key_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
