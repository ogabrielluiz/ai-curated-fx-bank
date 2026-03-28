# AI-Curated FX Bank Builder

## What This Project Does

Builds curated ZOIA effect patch banks from PatchStorage. The curation is AI-assisted: patches are fetched from PatchStorage's API, scored via heuristic analysis, then reviewed and re-scored by Claude for sound design quality and eurorack FX relevance. The top 64 patches are exported as a ZOIA bank to SD card.

## How Scoring Works

This is the most important thing to understand. There are two scoring stages:

### Stage 1: Heuristic (automated)
`uv run python cli.py score` assigns 0-75 based on metadata (likes, downloads, FX tags, known authors). This is a rough filter — it can't evaluate sound design.

### Stage 2: AI Review (Claude)
Claude reads patch descriptions and assigns 0-100 scores. This is where the actual curation happens. The heuristic gets the ballpark right, but Claude makes the judgment calls:

- Is this patch actually useful as a eurorack FX processor?
- Does the author have a track record of quality?
- Is the sound design original or just another generic delay?
- Does it have stereo I/O, CV control, expression pedal mapping?

To score a patch:
```python
import db
conn = db.connect()
db.set_score(conn, patch_id=106557, score=95, reason="Alterneath: acclaimed delay, stereo, expression-ready")
```

### Score Scale
| Score | Meaning |
|-------|---------|
| 90-100 | Essential — must-have FX for eurorack |
| 80-89 | Excellent — high quality, directly useful |
| 70-79 | Very good — solid with some caveats |
| 60-69 | Good — useful but niche |
| < 60 | Skip |

## Commands

All from repo root:

```bash
uv run python cli.py fetch          # Fetch all ZOIA Effect patches from PatchStorage
uv run python cli.py score          # Heuristic scoring (automated, caps at 75)
uv run python cli.py list           # Show top patches by score
uv run python cli.py search QUERY   # Search patches
uv run python cli.py build          # Download + export bank to SD card
uv run python cli.py build --eject  # Build + eject SD card
uv run python cli.py stats          # Database stats
```

## File Map

| File | What It Does |
|------|-------------|
| `patchstorage.py` | Minimal PatchStorage API client. No auth needed for reads/downloads. Uses `get_patch_meta()` → `files[0]["url"]` for downloads (the `/download` endpoint needs auth). |
| `db.py` | SQLite wrapper. `patches.db` is gitignored. Key functions: `connect()`, `upsert()`, `set_score()`, `top_patches()`, `search_db()`. |
| `score.py` | Heuristic scoring. Analyzes tags for FX relevance, penalizes synth-focused patches, bonuses for known quality authors. |
| `bank.py` | Downloads .bin files to `~/Library/Application Support/.ZoiaLibraryApp/`, exports 64-slot bank to SD card. Handles zip archives (multi-version patches). |
| `cli.py` | CLI entry point. |

## PatchStorage API

- Base URL: `https://patchstorage.com/api/beta/`
- ZOIA platform: 3003
- Effect category: 77
- No auth needed for listing/metadata/downloads
- Downloads: get metadata first, then fetch `files[0]["url"]` directly

## SD Card

- ZOIA SD cards mount as `/Volumes/NONAME` or `/Volumes/ZOIA`
- Bank folder: `Curated FX/` in SD root
- File format: `{slot:03d}_zoia_{name}.bin` (32768 bytes each)
- Always `dot_clean` before ejecting (build script handles this)

## What NOT to Commit

- `patches.db` — database with scores (gitignored)
- `*.bin` — patch binary files (gitignored)
- `.venv/` — uv virtual environment (gitignored)
