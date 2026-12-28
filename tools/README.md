# Tools

You only need these to refresh the map data or test a change. The app itself has no build step.

## Refresh the map

The MTA publishes a new timetable a few times a year. The current one runs to 15 May 2027.

```bash
pip install numpy shapely
./tools/get_sources.sh   # downloads into tools/work, which git ignores
./tools/build.sh         # writes map-data.js
```

Then run `python3 tools/stamp.py`, test the app, and commit `map-data.js` and `sw.js`. The dates shown in settings and the holiday timetable update by themselves.

Hand-placed names (neighborhoods, boroughs, water) are at the top of `map/emit.py`.

## Test

```bash
pip install playwright   # also needs Google Chrome and Node
python3 tools/test_app.py
```

It tries every zoom gesture, how far out the map goes, station names at every zoom, the delay card, alerts coming and going, and opening with no connection.

## Other files

- `stamp.py`: gives `sw.js` a new version name when an app file has changed. Without it, phones keep the version they have.
- `make_preview.py`: makes the copy that opens inside Claude, with the saved alerts in `sample-alerts.js`
- `icon.py`: draws the Home Screen icon
- `map/`: the steps that `build.sh` runs. `net.py` decides which side each line sits on when several share a track.
