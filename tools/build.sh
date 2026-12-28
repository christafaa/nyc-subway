#!/usr/bin/env bash
# Rebuild map-data.js and streets.js from tools/work. Run get_sources.sh first. Needs: pip install numpy shapely pyproj rdata
set -euo pipefail
cd "$(dirname "$0")/map"
python3 load.py
python3 coast.py
python3 export.py
python3 emit.py
python3 streets.py
