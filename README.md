# AI-Curated ZOIA FX Bank Builder

Build curated ZOIA effect patch banks from [PatchStorage](https://patchstorage.com). Fetches all ZOIA Effect patches, scores them for eurorack FX relevance using a two-stage process (heuristic + AI review), and exports a 64-slot bank to SD card.

## How It Works

1. **Fetch** all ZOIA Effect patches from PatchStorage's API into a local SQLite database
2. **Score** them — first with automated heuristics (tags, likes, known authors), then with AI review (Claude reads descriptions, evaluates sound design quality)
3. **Download** the top-ranked patch binaries
4. **Export** as a 64-slot ZOIA bank to SD card

The AI review is the critical step. Heuristic scoring gets the ranking roughly right, but can't evaluate sound design quality, originality, or eurorack compatibility from metadata alone. Claude reads the actual patch descriptions and makes the judgment calls.

## Repository Structure

```
ai-curated-fx-bank/
├── cli.py              # CLI entry point — all commands go through here
├── patchstorage.py     # Minimal PatchStorage API client (list, metadata, download)
├── db.py               # SQLite database wrapper (upsert, score, search, top patches)
├── score.py            # Heuristic scoring engine (automated, caps at 75)
├── bank.py             # Downloads .bin files, exports 64-slot bank to SD card
├── pyproject.toml      # uv project config
├── CLAUDE.md           # Points to AGENTS.md (Claude Code context)
├── AGENTS.md           # Full project docs for any AI coding agent
├── README.md           # This file
├── .gitignore          # Excludes patches.db, *.bin, .venv/
├── patches.db          # (gitignored) SQLite database with patch metadata + scores
└── .venv/              # (gitignored) uv virtual environment
```

### Why Two Agent Files?

- **`AGENTS.md`** — Standard agent context file. Works with Claude Code, Codex, Cursor, Amp, and any tool that reads it. Contains full project documentation, architecture, commands, and scoring methodology.
- **`CLAUDE.md`** — Claude Code specific. Just `@AGENTS.md` to include the standard file. This is a temporary workaround until Claude Code natively supports AGENTS.md ([tracking issue](https://github.com/anthropics/claude-code/issues/6235)).

## Usage

```bash
# Fetch all ZOIA Effect patches from PatchStorage
uv run python cli.py fetch

# Apply heuristic scoring (automated, caps at 75)
uv run python cli.py score

# List top patches by score
uv run python cli.py list

# Search patches
uv run python cli.py search reverb

# Build bank + export to SD card
uv run python cli.py build

# Build + auto-eject SD card
uv run python cli.py build --eject

# Database stats
uv run python cli.py stats
```

## Scoring

Patches are scored 0-100 for eurorack FX relevance in two stages:

### Stage 1: Heuristic (automated, 0-75)

`uv run python cli.py score` analyzes metadata — likes, downloads, FX-relevant tags, known authors. Good for initial ranking but can't evaluate sound design.

### Stage 2: AI Review (Claude, 0-100)

Claude reads full patch descriptions and assigns final scores based on:
- **Sound quality**: acclaimed authors (CHMJ, WZ, meanmedianmoge, ambienttrash), community engagement
- **FX relevance**: reverb, delay, lo-fi, granular, glitch, tape, filter, distortion, modulation
- **Eurorack compatibility**: stereo I/O, CV control, expression pedal mapping, wet/dry mix
- **Uniqueness**: novel concepts, pedal clones (Strymon, EQD, CBA, Meris, Mutable Instruments)
- **Penalties**: synth-focused patches, MIDI-only, requires external hardware

| Score | Meaning |
|-------|---------|
| 90-100 | Essential — must-have FX for eurorack |
| 80-89 | Excellent — high quality, directly useful |
| 70-79 | Very good — solid with some caveats |
| 60-69 | Good — useful but niche |
| < 60 | Skip |

## Requirements

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) for running
- SD card mounted (macOS: `/Volumes/NONAME` or `/Volumes/ZOIA`)
