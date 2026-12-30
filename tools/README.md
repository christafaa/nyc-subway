# Tools

You only need these to refresh the map or street data, or to test a change. The app itself has no build step.

## Refresh the map

The MTA publishes a new timetable a few times a year. The current one runs to 15 May 2027.

```bash
pip install numpy shapely pyproj rdata
./tools/get_sources.sh   # downloads into tools/work, which git ignores
./tools/build.sh         # writes map-data.js and streets.js
```

Then run `python3 tools/stamp.py`, test the app, and commit `map-data.js`, `streets.js` and `sw.js`. The dates shown in settings and the holiday timetable update by themselves.

Hand-placed names (neighborhoods, boroughs, water) are at the top of `map/emit.py`. The build stops if a station would be drawn more than 15 meters from the position the MTA gives.

## Test

```bash
pip install playwright   # also needs Google Chrome and Node
python3 tools/test_app.py
```

It tries every zoom gesture, how far out the map goes on a phone and a computer, station names and logos at every zoom, lines running side by side with every station on its spot, streets, the delay card, light and dark, alerts coming and going, opening with no connection, the map filling the whole screen when opened from an iPhone's Home Screen, and an update reaching a phone that already has the app.

The alerts relay has its own test: `node relay/test_relay.mjs`.

## Other files

- `stamp.py`: updates the fingerprints in `sw.js` when an app file has changed. Without it, phones keep the version they have.
- `make_preview.py`: makes the copy that opens inside Claude, with the saved alerts in `sample-alerts.js`
- `icon.py`: draws the Home Screen icon
- `map/`: the steps that `build.sh` runs. `net.py` turns the MTA's tracks into bundles of lines: it puts lines that share a street in one bundle (the list `JOIN`), picks the order in which the fewest lines cross, and notes which bundles run right next to each other. `streets.py` sorts streets into highways, main streets, other streets and ramps, and tidies their names.
