# NYC subway map

A New York City subway map for iPhone that runs as a web app. It has one-finger zoom, live MTA line status and an optional layer of streets, and it opens with no signal.

**Open it:** https://christafaa.github.io/nyc-subway/

## Add it to an iPhone

1. Open the address above in Safari.
2. Tap Share, then Add to Home Screen. Keep Open as Web App on.
3. Open it once from the new icon while you're online, and wait for "Map saved on this phone."

## What it does

- **True shape:** nothing is stretched. The map is turned 29 degrees so Manhattan stands upright. Zooming out stops once every subway stop is in view.
- **Station names at every zoom:** all of them from the opening view inwards. Further out they shrink, and where there isn't room for every name the biggest stations go first. Line logos sit beside the names until you are well zoomed out.
- **Streets:** the layers button at the top puts streets and their names under the subway lines, and lets you zoom in closer. It covers Manhattan, the Bronx, Brooklyn and Queens.
- **Zoom with one finger:** double-tap and hold, then slide down to zoom in or up to zoom out. Settings can flip the direction. Pinch, double-tap and two-finger tap work too.
- **Delays:** reads the MTA's public alerts feed every minute while the app is open. The icon at the top left counts the lines with delays or suspensions. Tap it to open the card or fold it away.
- **Weekday, weekend and late night maps:** switches by New York time, or by hand.
- **Offline:** the map, streets and station details work with no connection. Alerts are hidden until there is one.

There is no server, no key and no tracking. Your lines and settings stay on your phone.

## Files

- `index.html`: the app
- `map-data.js`: lines, stations and land shapes
- `streets.js`: streets and their names, only opened when you switch them on
- `sw.js`: keeps a copy of the app on the phone
- `manifest.webmanifest` and `icon-*.png`: the Home Screen name and icon
- `tools/`: scripts that refresh the map and street data and test the app

Run `python3 tools/stamp.py` before pushing a change to the app. Phones look for a new version each time the app opens, download only the files that changed, and switch to it within a few seconds.

## Data

Lines and stops come from the MTA subway schedule that runs from 1 Nov 2026 to 15 May 2027. Alerts come from the MTA's service alerts feed. Land, parks and shoreline come from NYC Open Data and GSHHG. Streets come from the NYC Street Centerline (NYC Open Data, November 2025), as packaged in [nycstreets](https://github.com/kjhealy/nycstreets) by Kieran Healy.

This is a personal project. It is not made or endorsed by the MTA.
