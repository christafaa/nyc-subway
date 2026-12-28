// Try the relay with a pretend MTA. Run: node relay/test_relay.mjs
import relay from './relay.js';
let mta = {status: 200, body: '{"entity":[1]}'}, asked = 0, now = 1e12, failed = 0;
Date.now = () => now;
globalThis.fetch = async url => { asked++; if (mta.down) throw Error('no connection'); if (!String(url).startsWith('https://api-endpoint.mta.info/')) throw Error('wrong address'); return new Response(mta.body, {status: mta.status}); };
console.error = () => {};
const get = (headers = {}, path = '/alerts.json', method = 'GET') => relay.fetch(new Request('https://relay.example' + path, {headers, method}));
const check = (name, ok) => { process.stdout.write((ok ? 'pass  ' : 'FAIL  ') + name + '\n'); if (!ok) failed++; };
const APP = {origin: 'https://christafaa.github.io'};

let r = await get(APP); const tag = r.headers.get('etag');
check('passes the alerts on unchanged', r.status === 200 && await r.text() === mta.body && asked === 1);
check('lets the app read them', r.headers.get('access-control-allow-origin') === APP.origin);
now += 20e3; await get(APP); check('asks the MTA at most every 30 seconds', asked === 1);
r = await get({...APP, 'if-none-match': tag}); check('unchanged alerts are not sent twice', r.status === 304 && !await r.text());
mta.body = '{"entity":[2]}'; now += 11e3; r = await get({...APP, 'if-none-match': tag}); check('new alerts come through', r.status === 200 && await r.text() === mta.body && asked === 2);
mta.down = true; now += 45e3; r = await get(APP); check('one missed answer from the MTA goes unnoticed', r.status === 200 && await r.text() === mta.body);
now += 20e3; r = await get(APP); check('nothing older than a minute is passed on', r.status === 502);
mta = {status: 503, body: 'busy'}; r = await get(APP); check('an error page from the MTA is not passed on', r.status === 502);
mta = {status: 200, body: '{"entity":[3]}'}; r = await get(APP); check('recovers by itself', r.status === 200);
r = await get({origin: 'https://elsewhere.example'}); check('other websites cannot read it', r.headers.get('access-control-allow-origin') === APP.origin);
check('does nothing else', (await get(APP, '/')).status === 404 && (await get(APP, '/alerts.json', 'POST')).status === 405);
process.stdout.write(failed ? failed + ' failed\n' : 'All passed\n'); process.exit(failed ? 1 : 0);
