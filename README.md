# NYC Subway Map

A New York City subway map for iPhone and Android that runs as a web app. It has one-finger zoom, live MTA line status and the streets above the trains, and it opens with no signal.

**Open it:** https://christafaa.github.io/nyc-subway/

## Add it to your phone

Open the address above on the phone, then follow the steps for your browser.

### iPhone

- **Safari:** tap Share, then Add to Home Screen. Keep Open as Web App on, then tap Add.
- **Chrome:** tap the Share icon in the address bar, then Add to Home Screen, then Add. This needs iOS 16.4 or later.

### Android

- **Chrome** (Pixel and most other phones): tap the three dots, then Add to Home screen, then Install.
- **Samsung Internet** (Galaxy phones): tap the menu with three lines, then Add page to, then Home screen.
- **Firefox:** tap the three dots, then Install. Some versions call it Add to Home screen.

Button names can differ a little between versions.

### Then, on any phone

Open it once from the new icon while you're online, and wait for "Map saved on this phone." After that it opens with no signal.

## What it does

- **True shape:** nothing is stretched. The map is turned 29 degrees so Manhattan stands upright. Zooming out stops once every subway stop is in view.
- **Station names that suit the zoom:** every station up close, then fewer as you zoom out, until only the big stations and the ends of lines are left. Line logos sit beside the names until you are well zoomed out.
- **Streets:** streets and their names lie under the subway lines, in Manhattan, the Bronx, Brooklyn and Queens. The layers button at the top hides them.
- **Zoom with one finger:** double-tap and hold, then slide down to zoom in or up to zoom out. Settings can flip the direction. Pinch, double-tap and two-finger tap work too.
- **Delays:** reads the MTA's alerts every minute while the app is open. The icon at the top left counts the lines with delays or suspensions. Tap it to see which ones.
- **Weekday, weekend and late night maps:** switches by New York time, or by hand.
- **Light or dark:** follows the phone, or pick one in Settings.
- **Offline:** the map, streets and station details work with no connection. Alerts are hidden until there is one.

There are no accounts, no ads and no tracking. Your lines and settings stay on your phone.

## Files

- `index.html`: the app
- `map-data.js`: lines, stations and land shapes
- `streets.js`: streets and their names
- `sw.js`: keeps a copy of the app on the phone
- `manifest.webmanifest` and `icon-*.png`: the Home Screen name and icon
- `relay/`: passes the MTA's alerts to the app
- `tools/`: scripts that refresh the map and street data and test the app

Run `python3 tools/stamp.py` before pushing a change to the app. Phones look for a new version each time the app opens, download only the files that changed, and switch to it within a few seconds.

## The alerts relay

The MTA asks that an app other people use gets its data from the app maker's own server, not straight from the MTA's. `relay/relay.js` is that server. It runs on a free Cloudflare account, fetches the alerts when the app asks, keeps the copy for 30 seconds, and passes it on unchanged. If the MTA stops answering, the copy is used for up to a minute, and then the app hides the alerts. It looks again after 5, 10, 20 and 40 seconds and then once a minute, so an outage doesn't use up the 100,000 requests a day that the free account allows. The relay records errors, but not who asked.

To change it, edit `relay/relay.js`, run `node relay/test_relay.mjs`, then `npx wrangler deploy` in `relay/`. The app finds it through `FEED` in `index.html`.

## Data

Lines and stops come from the MTA subway schedule that runs from 1 Nov 2026 to 15 May 2027. Alerts come from the MTA's service alerts feed, by way of the relay. Land, parks and shoreline come from NYC Open Data and GSHHG. Streets come from the NYC Street Centerline (NYC Open Data, November 2025), as packaged in [nycstreets](https://github.com/kjhealy/nycstreets) by Kieran Healy.

This is not an MTA app.
