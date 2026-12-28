# Tools

You only need these to refresh the map data or test a change. The app itself has no build step.

## Refresh the map

The MTA publishes a new timetable a few times a year. The current one runs to 15 May 2027.

```bash
pip install numpy shapely
./tools/get_sources.sh   # downloads into tools/work, which git ignores
./tools/build.sh         # writes map-data.js
```

Check `git diff --stat`, open the app, then commit `map-data.js`. The dates shown in settings and the holiday timetable update by themselves.

Hand-placed names (neighborhoods, boroughs, water) are at the top of `map/emit.py`.

## Test

```bash
pip install playwright   # also needs Google Chrome and Node
python3 tools/test_app.py
```

It tries every zoom gesture, alerts coming and going, and opening with no connection.

## Other files

- `make_preview.py`: makes the copy that opens inside Claude, with the saved alerts in `sample-alerts.js`
- `icon.py`: draws the Home Screen icon
- `map/`: the steps that `build.sh` runs. `net.py` decides which side each line sits on when several share a track.
