# aoe2-anki-deck

[![CI](https://github.com/HipolitoB/aoe2-anki-deck/actions/workflows/ci.yml/badge.svg)](https://github.com/HipolitoB/aoe2-anki-deck/actions/workflows/ci.yml)

## About

`aoe2-anki-deck` is a zero-dependency Python toolkit that scrapes *Age of Empires II* civilization dialogue and audio from Fandom MediaWiki, patches Classical Nahuatl and Latin cues, syncs LingQ CSVs, and compiles ready-to-import Anki `.apkg` decks.

## Download

📦 **[Download the ready-to-import `.apkg` deck from the latest release](https://github.com/HipolitoB/aoe2-anki-deck/releases/latest)** — then open it in Anki via *File → Import*. Includes the starting deck and the complete 45-civilization deck (~56 MB, with audio).

## Features

- **MediaWiki Dialogue & Audio Scraper:** Extracts civilization voice lines and audio files cleanly.
- **Zero-Dependency `.apkg` Builder (`apkg_builder.py`):** Packages SQLite and media directly into valid Anki decks using only the Python standard library.
- **LingQ Sync Utility (`sync_lingq_csv_to_anki.py`):** Maps exported LingQ vocabulary into spaced-repetition flashcards.

## Card Preview

![AoE2 Anki Card Preview](assets/card-preview.svg)

## How to Use

### Build Decks from Extracted Data

```bash
# Scrape civilization dialogues and audio from Fandom MediaWiki
python extract.py

# Compile .apkg decks and cleaned TSV into output/
python build_aoe2_apkg.py
```

### Sync LingQ CSV to Anki TSV

```bash
python sync_lingq_csv_to_anki.py --input lingq_export.csv --output output/lingq_deck.tsv --lang-tag chinese --min-status 4
```

### Run Smoke Tests

```bash
python -m unittest discover -s tests -v
```
