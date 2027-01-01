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

## How to Use

### Run Smoke Tests

```bash
python -m unittest discover -s tests -v
```
