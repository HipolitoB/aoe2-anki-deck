"""Fix AoE2 Anki missing cues (Aztecs/Romans), clean corrupted wiki URLs,
and generate a clean Starting Deck + patch TSV for safe 1-click Anki import.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SRC_JSON = Path(r"C:\Users\hipol\aoe2_dialogues.json")
AUDIOS_DIR = Path(r"C:\Users\hipol\audios")
OUT_TSV = BASE_DIR / "aoe2_anki_patch.txt"

HISTORICAL_CUES: dict[tuple[str, str, str], str] = {
    ("Aztecs", "Task 3", "Ic com"): "Command / affirmative movement cue (Classical Nahuatl, untranslated on wiki)",
    ("Aztecs", "Task 4", "Bantéwon"): "Work / task acknowledgement cue (recorded AoE2 Nahuatl phrase)",
    ("Aztecs", "Select 2", "Bant' ney"): "Military selection cue (recorded AoE2 Nahuatl phrase)",
    ("Aztecs", "Female Attack", ""): "Attack command (female villager — unused wiki audio)",
}


def main() -> None:
    items = json.loads(SRC_JSON.read_text(encoding="utf-8"))
    fixed_rows: list[list[str]] = []
    starting_rows: list[list[str]] = []
    seen_start_civs: set[str] = set()
    missing_audio_files: list[str] = []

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

        if audio_f:
            audio_path = AUDIOS_DIR / civ / audio_f
            if not audio_path.exists():
                missing_audio_files.append(f"{civ}/{audio_f}")

        if civ in ("Aztecs", "Romans"):
            if not trans:
                trans = HISTORICAL_CUES.get(
                    (civ, action, native),
                    f"[AoE2 {civ} {unit} — {action or 'voice cue'}]",
                )
            card_id = f"{civ}_Emblem_0000" if unit == "Emblem" else f"{civ}_{unit}_{idx:04d}"
            fixed_rows.append([
                f"Age of Empires II::{civ}",
                card_id,
                civ,
                unit,
                action,
                native,
                roman,
                trans,
                f"[sound:{audio_f}]" if audio_f else "",
                f'<img src="{img_f}">' if img_f else "",
            ])

        # Build Starting Deck: 1 greeting / Select 1 audio card per civilization
        if civ not in seen_start_civs and action == "Select 1" and audio_f:
            seen_start_civs.add(civ)
            starting_rows.append([
                "Age of Empires II::00_Starting_Deck",
                f"Start_{civ}_Select_1",
                civ,
                unit,
                action,
                native,
                roman,
                trans or f"{civ} greeting ({action})",
                f"[sound:{audio_f}]",
                f'<img src="{civ}_icon.png">' if (AUDIOS_DIR / civ / f"{civ}_icon.png").exists() else "",
            ])

    all_rows = starting_rows + fixed_rows
    with OUT_TSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(["#deck column:1"])
        writer.writerow([
            "TargetDeck",
            "ID",
            "Civilization",
            "Unit",
            "Action",
            "Native",
            "Romanization",
            "Translation",
            "Audio",
            "Image",
        ])
        writer.writerows(all_rows)

    print(
        f"Generated {OUT_TSV.name}: {len(starting_rows)} Starting_Deck cards + "
        f"{len(fixed_rows)} Aztecs/Romans cards | missing_audio={len(missing_audio_files)}"
    )


if __name__ == "__main__":
    main()
