"""Build standalone downloadable Anki .apkg decks and cleaned TSV from AoE2 wiki data."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from apkg_builder import AnkiCardInput, write_apkg
from fix_aoe2_deck import HISTORICAL_CUES

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
COMPLETE_APKG = Path(
    r"C:\Users\hipol\.gemini\antigravity\brain\16ac09af-c258-4151-877b-d9900026dac9\scratch\AoE2_DE_Complete_45_Civs.apkg"
)
STARTING_APKG = OUTPUT_DIR / "AoE2_DE_Starting_Deck_45_Civs.apkg"
FULL_TSV = OUTPUT_DIR / "aoe2_anki_full_deck.txt"

FRONT_HTML = """
<div class="meta">{{Civilization}} · {{Unit}}</div>
<div class="native">{{Native}}</div>
<div class="media">{{Audio}}{{Image}}</div>
""".strip()

BACK_HTML = """
{{FrontSide}}
<hr id="answer">
<div class="roman">{{Romanization}}</div>
<div class="trans">{{Translation}}</div>
<div class="meta">{{Action}}</div>
""".strip()


def resolve_sources() -> tuple[Path, Path]:
    src_json = BASE_DIR / "aoe2_dialogues.json"
    if not src_json.exists():
        src_json = Path(r"C:\Users\hipol\aoe2_dialogues.json")
    audios_dir = BASE_DIR / "audios"
    if not audios_dir.exists():
        audios_dir = Path(r"C:\Users\hipol\audios")
    return src_json, audios_dir


def main() -> None:
    src_json, audios_dir = resolve_sources()
    items = json.loads(src_json.read_text(encoding="utf-8"))

    all_cards: list[AnkiCardInput] = []
    start_cards: list[AnkiCardInput] = []
    tsv_rows: list[list[str]] = []
    seen_start: set[str] = set()

    for idx, item in enumerate(items, start=1):
        civ = item["civilization"]
        unit = item["unit"]
        action = item.get("action", "")
        native = item.get("native", "").strip()
        roman = item.get("romanization", "").strip()
        trans = item.get("translation", "").strip()
        audio_f = item.get("audio_file", "").strip()
        img_f = item.get("image_file", "").strip()

        if "https://ageofempires.fandom.com" in native or "(not used)" in native:
            native = "[Unused in-game voice line]"

        if civ in ("Aztecs", "Romans") and not trans:
            trans = HISTORICAL_CUES.get(
                (civ, action, native),
                f"[AoE2 {civ} {unit} — {action or 'voice cue'}]",
            )

        media_paths: list[Path] = []
        audio_path = audios_dir / civ / audio_f if audio_f else None
        if audio_path and audio_path.is_file():
            media_paths.append(audio_path)

        icon_name = img_f or (f"{civ}_icon.png" if (audios_dir / civ / f"{civ}_icon.png").is_file() else "")
        img_path = audios_dir / civ / icon_name if icon_name else None
        if img_path and img_path.is_file():
            media_paths.append(img_path)

        audio_tag = f"[sound:{audio_f}]" if audio_f else ""
        img_tag = f'<img src="{icon_name}">' if icon_name else ""
        card_id = f"{civ}_Emblem_0000" if unit == "Emblem" else f"{civ}_{unit}_{idx:04d}"

        all_cards.append(
            AnkiCardInput(
                deck_name=f"Age of Empires II::{civ}",
                guid_seed=f"aoe2:{idx}:{card_id}",
                fields=[card_id, civ, unit, action, native, roman, trans, audio_tag, img_tag],
                tags=["aoe2", civ.lower().replace(" ", "_")],
                media_paths=media_paths,
            )
        )

        tsv_rows.append([
            f"Age of Empires II::{civ}",
            card_id,
            civ,
            unit,
            action,
            native,
            roman,
            trans,
            audio_tag,
            img_tag,
        ])

        if civ not in seen_start and action == "Select 1" and audio_f:
            seen_start.add(civ)
            start_cards.append(
                AnkiCardInput(
                    deck_name="Age of Empires II::00_Starting_Deck",
                    guid_seed=f"aoe2:start:{civ}",
                    fields=[
                        f"Start_{civ}_Select_1",
                        civ,
                        unit,
                        action,
                        native,
                        roman,
                        trans or f"{civ} greeting ({action})",
                        audio_tag,
                        img_tag,
                    ],
                    tags=["aoe2", "starting_deck", civ.lower().replace(" ", "_")],
                    media_paths=media_paths,
                )
            )

    field_names = ["ID", "Civilization", "Unit", "Action", "Native", "Romanization", "Translation", "Audio", "Image"]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with FULL_TSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(["#deck column:1"])
        writer.writerow(["TargetDeck", *field_names])
        writer.writerows(tsv_rows)

    start_notes, start_media = write_apkg(
        STARTING_APKG,
        "AoE2 Dialogue Note",
        field_names,
        FRONT_HTML,
        BACK_HTML,
        start_cards,
    )
    full_notes, full_media = write_apkg(
        COMPLETE_APKG,
        "AoE2 Dialogue Note",
        field_names,
        FRONT_HTML,
        BACK_HTML,
        all_cards,
    )
    print(f"Starting APKG: {STARTING_APKG} ({start_notes} notes, {start_media} media)")
    print(f"Complete APKG: {COMPLETE_APKG} ({full_notes} notes, {full_media} media)")
    print(f"Full TSV:      {FULL_TSV} ({len(tsv_rows)} rows)")


if __name__ == "__main__":
    main()
