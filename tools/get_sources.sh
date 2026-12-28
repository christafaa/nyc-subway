#!/usr/bin/env bash
# Download what the map is built from into tools/work. Needs curl, npm, pip and unzip.
set -euo pipefail
cd "$(dirname "$0")"; rm -rf work/tmp; mkdir -p work/gtfs work/tmp; cd work

# MTA subway schedule as JSON. The package is refreshed daily; MTA_VERSION picks an older copy.
npm pack "mta-gtfs-static@${MTA_VERSION:-latest}" --pack-destination tmp --silent >/dev/null
tar xzf tmp/mta-gtfs-static-*.tgz -C tmp package/gtfs_json.zip
unzip -o -q -j tmp/package/gtfs_json.zip 'gtfs_json/subway/*.json' -d gtfs

# Which stops belong to one station, and the PATH lines (a dated snapshot of the official feeds)
I=https://raw.githubusercontent.com/sm1else-bot/interchange/005aa604bcba0e13007473e04b56d21119b01a43/public/data/new-york
curl -fsSL "$I/subway/network.json" -o stations.json
curl -fsSL "$I/commuter-rail/network.json" -o rail.json
curl -fsSL "$I/commuter-rail/routes.geojson" -o rail.geojson

# Boroughs, big parks and airports (NYC Open Data)
N=https://raw.githubusercontent.com/dwillis/nyc-maps/master
curl -fsSL "$N/boroughs.geojson" -o boroughs.geojson
curl -fsSL "$N/community_districts.geojson" -o districts.geojson
curl -fsSL https://raw.githubusercontent.com/nychealth/coronavirus-data/master/Geography-resources/MODZCTA_2010_WGS1984.topo.json -o unpopulated.topo.json

# Shoreline outside the city (GSHHG)
pip download basemap-data-hires==2.0.0 --no-deps -d tmp -q
unzip -o -q -j tmp/basemap_data_hires-*.whl '*/gshhs_f.dat' '*/gshhsmeta_f.dat' -d .
rm -rf tmp
echo "Sources are in tools/work"
