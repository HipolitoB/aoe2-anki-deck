"""Convert exported LingQ vocabulary CSV files into deduplicated Anki TSV decks."""

from __future__ import annotations

import argparse
import csv
import html
import re
from pathlib import Path


def normalize_term(text: str) -> str:
    """Normalize a word/phrase key for case-insensitive deduplication."""
    return re.sub(r"\s+", " ", text.strip().lower())


def load_existing_terms(existing_path: Path | None) -> set[str]:
    """Read an existing Anki TSV/CSV export and collect normalized Front-column terms."""
    if not existing_path or not existing_path.exists():
        return set()
    known: set[str] = set()
    with existing_path.open("r", encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            first_col = stripped.split("\t")[0]
            plain = re.sub(r"<[^>]+>", "", first_col)
            if plain:
                known.add(normalize_term(html.unescape(plain)))
    return known


def first_non_empty(row: dict[str, str], keys: tuple[str, ...]) -> str:
    """Return the first stripped non-empty value across candidate column names."""
    lowered = {k.strip().lower(): (v or "") for k, v in row.items() if k}
    for key in keys:
        val = lowered.get(key.lower(), "").strip()
        if val:
            return val
    return ""


def convert_lingq_to_anki(
    input_paths: list[Path],
    output_path: Path,
    existing_path: Path | None = None,
    lang_tag: str = "",
    min_status: int | None = None,
) -> tuple[int, int]:
    """Read LingQ CSVs, filter/deduplicate entries, and write an Anki TSV file.

    Returns (written_count, skipped_count).
    """
    seen = load_existing_terms(existing_path)
    written = 0
    skipped = 0
    rows_out: list[tuple[str, str, str, str]] = []

    for csv_path in input_paths:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                term = first_non_empty(row, ("term", "word", "lingq", "front"))
                if not term:
                    skipped += 1
                    continue

                if min_status is not None:
                    raw_status = first_non_empty(row, ("status", "importance"))
                    try:
                        if int(raw_status) < min_status:
                            skipped += 1
                            continue
                    except ValueError:
                        pass

                key = normalize_term(term)
                if key in seen:
                    skipped += 1
                    continue
                seen.add(key)

                meaning = first_non_empty(
                    row, ("meaning1", "meaning", "meanings", "translation", "back")
                )
                extra_meaning = first_non_empty(row, ("meaning2", "meaning3"))
                if extra_meaning:
                    meaning = f"{meaning} ; {extra_meaning}".strip(" ;")

                phrase = first_non_empty(row, ("phrase", "context", "sentence", "example"))
                raw_tags = first_non_empty(row, ("tags", "tag"))
                tag_parts = [re.sub(r"\s+", "_", t.strip()) for t in re.split(r"[,;\s]+", raw_tags) if t.strip()]
                tag_parts.insert(0, "lingq")
                if lang_tag:
                    tag_parts.insert(1, re.sub(r"\s+", "_", lang_tag.strip()))
                tags_str = " ".join(dict.fromkeys(tag_parts))

                rows_out.append((term, meaning, phrase, tags_str))
                written += 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as out:
        out.write("#separator:tab\n")
        out.write("#html:false\n")
        out.write("#tags column:4\n")
        for front, back, example, tags_str in rows_out:
            clean = [c.replace("\t", " ").replace("\r", " ").replace("\n", " ") for c in (front, back, example, tags_str)]
            out.write("\t".join(clean) + "\n")

    return written, skipped


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert exported LingQ vocabulary CSV file(s) to deduplicated Anki TSV."
    )
    parser.add_argument(
        "--input",
        "-i",
        nargs="+",
        required=True,
        type=Path,
        help="Path(s) to exported LingQ vocabulary CSV file(s).",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        type=Path,
        help="Destination Anki TSV path (import via File -> Import in Anki).",
    )
    parser.add_argument(
        "--existing",
        "-e",
        type=Path,
        default=None,
        help="Optional existing Anki TSV/TXT export to skip already-synced terms.",
    )
    parser.add_argument(
        "--lang-tag",
        default="",
        help="Optional language tag added to every Anki note (e.g. greek, chinese, russian).",
    )
    parser.add_argument(
        "--min-status",
        type=int,
        default=None,
        help="Optional minimum LingQ numeric status (e.g. 4 for Known words only).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    written, skipped = convert_lingq_to_anki(
        input_paths=args.input,
        output_path=args.output,
        existing_path=args.existing,
        lang_tag=args.lang_tag,
        min_status=args.min_status,
    )
    print(f"Wrote {written} card(s) to {args.output} (skipped {skipped} empty/duplicate/filtered rows).")


if __name__ == "__main__":
    main()
