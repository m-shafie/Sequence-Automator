# Sequence Automator

A GUI automation sequence recorder and player. Define a series of screen-image-based clicks, text typing, and keyboard shortcuts — then replay them on demand.

## Features

- **Step-Based Sequences** — Image click, anchored click (with offset), text typing, keyboard shortcuts
- **Image Template Matching** — Confidence-based matching with retry logic (up to 4 attempts)
- **Alternative Images** — Fallback images per step if primary not found
- **Configurable Delays** — Per-step delay toggle and duration
- **Packaged Sequences** — Save/load as `.gsa_pack` files (ZIP with embedded images)
- **Snipping Tool Integration** — Use OS screenshot tool, paste from clipboard

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3 |
| GUI | Tkinter |
| Automation | PyAutoGUI |
| Images | Pillow |
| Packaging | ZIP (.gsa_pack) |

## Usage

```bash
python new.py
```
