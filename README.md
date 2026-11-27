# Age of Empires II — Fandom Wiki Scraper & Anki Deck Builder

Python scripts to scrape in-game unit voice lines, emblems, native scripts, romanizations, and `.ogg` audio across **all 45 Age of Empires II: Definitive Edition civilizations** from the Fandom MediaWiki API and package them into **1-click downloadable Anki `.apkg` decks**.

Also includes `sync_lingq_csv_to_anki.py` for converting LingQ vocabulary CSV exports into deduplicated Anki `.tsv` decks.

---

## Direct Anki Deck Downloads (`.apkg`)

| Deck | Contents | Download |
|---|---|---|
| **Complete 45-Civ Voice & Emblem Deck** | All **2,641 cards** + **2,637 `.ogg` audio / emblem files** (`~60 MB`) | [Download from Latest Release](https://github.com/HipolitoB/aoe2-anki-deck/releases/latest) |
| **45-Civ Starting Deck** | **45 `Select 1` greeting cards** (1 per civilization, audio + emblem) | [Releases (`v1.0.0`)](https://github.com/HipolitoB/aoe2-anki-deck/releases/latest) · [Repo copy (`output/`)](./output/AoE2_DE_Starting_Deck_45_Civs.apkg) |
| **Full Deck TSV (`2,641` rows)** | Tab-separated Anki import with `#deck column:1` subdecks | [`output/aoe2_anki_full_deck.txt`](./output/aoe2_anki_full_deck.txt) |

> **Import into Anki:** Double-click any `.apkg` file (or open Anki → `File → Import...`). Media files are already embedded inside the archive.

---

## Repository Scripts

- [`extract.py`](./extract.py) / [`quickexport.py`](./quickexport.py): Original MediaWiki API scrapers fetching dialogue sections, native scripts (Greek, Cyrillic, Arabic/Persian, Devanagari, Bengali, Tamil, Ge'ez, CJK, Kana, Hangul), emblems, and `.ogg` files for 45 civilizations.
- [`fix_aoe2_deck.py`](./fix_aoe2_deck.py): Cleans corrupted unused wiki links, fills missing Aztecs (Classical Nahuatl) & Romans cues, verifies local audio paths, and generates `aoe2_anki_patch.txt`.
- [`apkg_builder.py`](./apkg_builder.py): Zero-dependency Python stdlib (`sqlite3` + `zipfile`) `.apkg` generator supporting subdecks (`::`) and embedded media.
- [`build_aoe2_apkg.py`](./build_aoe2_apkg.py): Packages cleaned JSON + media into both `AoE2_DE_Starting_Deck_45_Civs.apkg` and the complete 45-civilization `.apkg`.
- [`sync_lingq_csv_to_anki.py`](./sync_lingq_csv_to_anki.py): Standalone CSV → deduplicated Anki `.tsv` converter for LingQ exports.

## Usage

```powershell
# Re-build .apkg decks and full TSV from extracted dialogues + media (stdlib only)
python build_aoe2_apkg.py

# Optional: re-scrape Fandom Wiki from scratch
pip install -r requirements.txt
python extract.py
```
