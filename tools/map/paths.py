"""Where things live. Everything downloaded or half-built goes in tools/work, which git ignores."""
from pathlib import Path
REPO = Path(__file__).resolve().parents[2]
WORK = REPO / 'tools' / 'work'
GTFS = WORK / 'gtfs'
