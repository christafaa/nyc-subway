# NYC subway map

A New York City subway map for iPhone that runs as a web app. It has one-finger zoom, live MTA line status, and opens with no signal.

**Open it:** https://christafaa.github.io/nyc-subway/

## Add it to an iPhone

1. Open the address above in Safari.
2. Tap Share, then Add to Home Screen. Keep Open as Web App on.
3. Open it once from the new icon while you're online, and wait for "Map saved on this phone."

## What it does

- **Zoom with one finger:** double-tap and hold, then slide down to zoom in or up to zoom out. Settings can flip the direction. Pinch, double-tap and two-finger tap work too.
- **Line status:** reads the MTA's public alerts feed every minute while the app is open. Delayed lines are dotted and out-of-service stretches are dashed.
- **Weekday, weekend and late night maps:** switches by New York time, or by hand.
- **Offline:** the map, search and station details work with no connection. Alerts are hidden until there is one.

There is no server, no key and no tracking. Your lines and settings stay on your phone.

## Files

- `index.html`: the app
- `map-data.js`: lines, stations and land shapes
- `sw.js`: keeps a copy of the app on the phone
- `manifest.webmanifest` and `icon-*.png`: the Home Screen name and icon
- `tools/`: scripts that refresh the map data and test the app

Phones pick up a pushed change by themselves, usually the second time the app is opened.

## Data

Lines and stops come from the MTA subway schedule that runs from 1 Nov 2026 to 15 May 2027. Alerts come from the MTA's service alerts feed. PATH lines come from the PATH schedule. Land, parks and shoreline come from NYC Open Data and GSHHG.

This is a personal project. It is not made or endorsed by the MTA.
