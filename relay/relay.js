// The alerts relay: a small Cloudflare Worker that stands between the app and the MTA.
//
// The MTA asks that an app other people use gets its data from the app maker's own server, not from
// the MTA's. So this fetches the subway alerts, keeps a copy, and hands that copy to the app. The
// alerts are passed on exactly as they came, and never more than a minute after they were fetched.
const SOURCE = 'https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/camsys%2Fsubway-alerts.json';
const HOME = 'https://christafaa.github.io';        // where the app lives. Other websites can't read this relay from a browser
const FRESH = 30e3, STALE = 60e3;                   // look for new alerts after 30 seconds; if the MTA doesn't answer, make do with the copy up to a minute
let copy = null;                                    // {body, at, tag}

async function look() {
  const r = await fetch(SOURCE, {headers: {'user-agent': 'nyc-subway map relay (github.com/christafaa/nyc-subway)'}, signal: AbortSignal.timeout(12000)});
  if (!r.ok) throw Error('the MTA answered ' + r.status);
  const body = await r.arrayBuffer(), sum = new Uint8Array(await crypto.subtle.digest('SHA-256', body));
  copy = {body, at: Date.now(), tag: '"' + [...sum.slice(0, 8)].map(b => b.toString(16).padStart(2, '0')).join('') + '"'};
}

export default {
  async fetch(request) {
    const from = request.headers.get('origin') || '', known = from === HOME || /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(from);
    const answer = (body, status, more) => new Response(request.method === 'HEAD' ? null : body, {status, headers: {'access-control-allow-origin': known ? from : HOME, vary: 'origin', 'x-content-type-options': 'nosniff', ...more}});
    if (new URL(request.url).pathname !== '/alerts.json') return answer('This passes MTA subway alerts to ' + HOME + '/nyc-subway/\n', 404);
    if (request.method !== 'GET' && request.method !== 'HEAD') return answer(null, 405, {allow: 'GET, HEAD'});
    if (!copy || Date.now() - copy.at > FRESH) {
      try { await look(); } catch (e) {
        console.error(JSON.stringify({problem: String(e), copyAge: copy && Math.round((Date.now() - copy.at) / 1000)}));
        if (!copy || Date.now() - copy.at > STALE) return answer('No answer from the MTA.\n', 502, {'cache-control': 'no-store'});
      }
    }
    const kept = {'cache-control': 'no-cache', etag: copy.tag};                  // the phone asks every time, but only downloads alerts that changed
    if ((request.headers.get('if-none-match') || '').includes(copy.tag)) return answer(null, 304, kept);
    return answer(copy.body, 200, {...kept, 'content-type': 'application/json; charset=utf-8'});
  },
};
