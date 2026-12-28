#!/usr/bin/env bash
# Download what the map is built from into tools/work. Needs curl, npm, pip and unzip.
set -euo pipefail
cd "$(dirname "$0")"; rm -rf work/tmp; mkdir -p work/gtfs work/tmp; cd work

# MTA subway schedule as JSON. The package is refreshed daily; MTA_VERSION picks an older copy.
npm pack "mta-gtfs-static@${MTA_VERSION:-latest}" --pack-destination tmp --silent >/dev/null
tar xzf tmp/mta-gtfs-static-*.tgz -C tmp package/gtfs_json.zip
unzip -o -q -j tmp/package/gtfs_json.zip 'gtfs_json/subway/*.json' -d gtfs

# Which stops belong to one station (a dated snapshot of the official list)
I=https://raw.githubusercontent.com/sm1else-bot/interchange/005aa604bcba0e13007473e04b56d21119b01a43/public/data/new-york
curl -fsSL "$I/subway/network.json" -o stations.json

# Boroughs, big parks and airports (NYC Open Data)
N=https://raw.githubusercontent.com/dwillis/nyc-maps/master
curl -fsSL "$N/boroughs.geojson" -o boroughs.geojson
curl -fsSL "$N/community_districts.geojson" -o districts.geojson
curl -fsSL https://raw.githubusercontent.com/nychealth/coronavirus-data/master/Geography-resources/MODZCTA_2010_WGS1984.topo.json -o unpopulated.topo.json

# Streets (NYC Street Centerline from NYC Open Data, exported in November 2025)
curl -fsSL https://raw.githubusercontent.com/kjhealy/nycstreets/009cfddadbccce11827185e1b7fa8f37f160ada8/data/nyc_streets_sf.rda -o nyc_streets_sf.rda; rm -f streets.pkl

# Shoreline outside the city (GSHHG)
pip download basemap-data-hires==2.0.0 --no-deps -d tmp -q
unzip -o -q -j tmp/basemap_data_hires-*.whl '*/gshhs_f.dat' '*/gshhsmeta_f.dat' -d .
rm -rf tmp
echo "Sources are in tools/work"
