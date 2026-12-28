"""Open the app on a phone-size screen and try the things that must not break:
every zoom gesture, alerts arriving, and opening with no connection.
Needs: pip install playwright, and Google Chrome. Run: python3 tools/test_app.py"""
import functools, http.server, json, subprocess, sys, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parent.parent
FEED = '**/api-endpoint.mta.info/**'
failed = []

def check(name, passed, detail=''):
    print(('pass  ' if passed else 'FAIL  ') + name, detail)
    if not passed: failed.append(name)

def serve(folder, port):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    s = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=s.serve_forever, daemon=True).start()

def feed(extra=()):
    """The saved example alerts, put back into the MTA's own format and moved to now."""
    js = "global.window={};require('%s');console.log(JSON.stringify(window.SAMPLE))" % (REPO / 'tools' / 'sample-alerts.js')
    sample = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
    now = int(time.time()); shift = now - sample['at']; out = list(extra)
    for a in sample['list']:
        who = [{'agency_id': 'MTASBWY', 'route_id': r, **({'stop_id': s} if s else {}),
                'transit_realtime.mercury_entity_selector': {'sort_order': f'MTASBWY:{r}:{n}'}}
               for r, n in a['lines'].items() for s in (a['stops'].get(r) or [None])]
        out.append({'id': f"lmm:alert:{a['id']}:26", 'alert': {
            'active_period': [{'start': s + shift, **({'end': e + shift} if e else {})} for s, e in a['on']],
            'informed_entity': who, 'header_text': {'translation': [{'text': a['head'], 'language': 'en'}]},
            'transit_realtime.mercury_alert': {'alert_type': a['type'], 'updated_at': a['up'] + shift, 'display_before_active': a['lead']}}})
    return {'header': {'timestamp': now - 420}, 'entity': out}   # the real feed is often a few minutes old

def suspended():
    now = int(time.time())
    return {'id': 'lmm:alert:999:39', 'alert': {'active_period': [{'start': now - 30}],
        'informed_entity': [{'agency_id': 'MTASBWY', 'route_id': 'L', 'transit_realtime.mercury_entity_selector': {'sort_order': 'MTASBWY:L:39'}}],
        'header_text': {'translation': [{'text': '[L] service is suspended in both directions.', 'language': 'en'}]},
        'transit_realtime.mercury_alert': {'alert_type': 'Suspended', 'updated_at': now, 'display_before_active': 0}}}

def main():
    serve(REPO, 8123)
    subprocess.run([sys.executable, REPO / 'tools' / 'stamp.py', '--check'], check=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', args=['--no-sandbox', '--disable-gpu'])
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True)
        page = ctx.new_page(); errors = []; net = {'mode': 'up', 'extra': []}
        page.on('pageerror', lambda e: errors.append(str(e)))
        def answer(route):
            if net['mode'] == 'up': route.fulfill(status=200, content_type='application/json', headers={'access-control-allow-origin': '*'}, body=json.dumps(feed(net['extra'])))
            elif net['mode'] == 'bad': route.fulfill(status=500, body='')
            else: route.abort()
        page.route(FEED, answer)
        page.goto('http://127.0.0.1:8123/index.html'); page.wait_for_timeout(2500)
        cdp = ctx.new_cdp_session(page)
        wait = page.wait_for_timeout
        touch = lambda kind, *pts: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(pts)]})
        zoom = lambda: page.evaluate('subway.cam.k')
        bar = lambda: page.inner_text('#bar').replace('\n', ' ')
        mode = lambda: page.evaluate('[subway.status.mode,subway.status.line.size]')
        opened = lambda: not page.evaluate("document.querySelector('#sheet').classList.contains('off')")
        later = lambda ms: page.evaluate('ms=>{window.realNow??=Date.now;const n=window.realNow;Date.now=()=>n.call(Date)+ms}', ms)
        def reset(k=.07, x=250, y=1000):
            page.evaluate(f'Object.assign(subway.cam,{{x:{x},y:{y},k:{k}}})'); wait(450)
        def slide(dy, x=200, y=400):
            touch('touchStart', (x, y)); wait(40); touch('touchEnd'); wait(90)
            touch('touchStart', (x, y)); wait(120)
            for i in range(1, 13): touch('touchMove', (x, y + dy * i / 12)); wait(16)
            wait(60); touch('touchEnd'); wait(350)

        check('says the map is saved for offline use', page.inner_text('#msg').startswith('Map saved'))
        reset(); a = zoom(); slide(110); check('double-tap, hold, slide down zooms in', 1.8 < zoom() / a < 2.3, round(zoom() / a, 2))
        slide(-110); check('slide up zooms back out', .88 < zoom() / a < 1.12)
        page.click('#gear'); page.click('[data-set="flip:1"]'); page.click('#x'); wait(300)
        reset(); a = zoom(); slide(-110); check('flipped direction works', 1.8 < zoom() / a < 2.3)
        page.click('#gear'); page.click('[data-set="flip:0"]'); page.click('#x'); wait(300)
        reset(); a = zoom()
        for _ in range(2): touch('touchStart', (200, 400)); wait(35); touch('touchEnd'); wait(80)
        wait(500); check('double-tap zooms in and opens nothing', 1.9 < zoom() / a < 2.1 and not opened())
        reset(); a = zoom(); touch('touchStart', (150, 400), (250, 400)); wait(50); touch('touchEnd', (150, 400)); touch('touchEnd'); wait(500)
        check('two-finger tap zooms out', .45 < zoom() / a < .55)
        reset(); a = zoom(); touch('touchStart', (150, 400), (250, 400))
        for i in range(1, 11): touch('touchMove', (150 - 5 * i, 400), (250 + 5 * i, 400)); wait(16)
        touch('touchEnd'); wait(300); check('pinch zooms in', 1.85 < zoom() / a < 2.15)
        # how far out you can go: every stop in view, and no further
        reset(.1, 0, 0)
        for _ in range(4):
            touch('touchStart', (40, 400), (350, 400))
            for i in range(1, 11): touch('touchMove', (40 + 14 * i, 400), (350 - 14 * i, 400)); wait(12)
            touch('touchEnd'); wait(120)
        out = page.evaluate('''(()=>{const c=subway.cam,b=document.querySelector('#bar').getBoundingClientRect().top;
            const p=window.MAP.groups.map(g=>[(g[0]-c.x)*c.k+innerWidth/2,(g[1]-c.y)*c.k+innerHeight/2]),xs=p.map(q=>q[0]),ys=p.map(q=>q[1]);
            return{k:c.k,l:Math.min(...xs),r:innerWidth-Math.max(...xs),t:Math.min(...ys),b:b-Math.max(...ys)}})()''')
        check('fully zoomed out, every stop is in view', min(out['l'], out['r'], out['t'], out['b']) >= 10, {k: round(v, 3) for k, v in out.items()})
        check('and it stops there', out['l'] + out['r'] < 60 or out['t'] + out['b'] < 90)
        a = page.evaluate('[subway.cam.x,subway.cam.y]'); touch('touchStart', (200, 300))
        for i in range(1, 9): touch('touchMove', (200 - 15 * i, 300 + 15 * i)); wait(12)
        touch('touchEnd'); wait(900); b = page.evaluate('[subway.cam.x,subway.cam.y]')
        check('the map cannot be dragged away', abs(a[0] - b[0]) * out['k'] < 40 and abs(a[1] - b[1]) * out['k'] < 40)
        page.set_viewport_size({'width': 844, 'height': 390}); wait(500); reset(.001)
        page.mouse.move(600, 200); page.mouse.wheel(0, 900); wait(500)
        side = page.evaluate('''(()=>{const c=subway.cam,b=document.querySelector('#bar').getBoundingClientRect().right;
            const p=window.MAP.groups.map(g=>[(g[0]-c.x)*c.k+innerWidth/2,(g[1]-c.y)*c.k+innerHeight/2]),xs=p.map(q=>q[0]),ys=p.map(q=>q[1]);
            return[Math.min(...xs)-b,innerWidth-Math.max(...xs),Math.min(...ys),innerHeight-Math.max(...ys)]})()''')
        check('the same with the phone held sideways', min(side) >= 10, [round(v) for v in side])
        page.set_viewport_size({'width': 390, 'height': 844}); wait(500)
        check('no search box and no zoom note', page.locator('input').count() == 0 and 'ouble-tap' not in page.inner_text('body'))
        check('no Staten Island Railway or PATH', page.evaluate("!('SI' in window.MAP.routes)&&!window.MAP.path.lines.length&&!window.MAP.boroughs.some(b=>/Staten/.test(b[0]))"))
        x, y = page.evaluate("(()=>{const m=subway.net('day').marks.find(m=>m.stops.includes('635'));return[m.c.x[m.v],m.c.y[m.v]]})()")
        reset(.15, x, y); touch('touchStart', (195, 422)); wait(50); touch('touchEnd'); wait(650)
        check('tap opens the station', opened() and page.inner_text('#ti') == '14 St-Union Sq'); page.click('#x'); wait(300)

        check('alerts show while online', mode()[0] == 'live' and mode()[1] > 5, bar())
        clock = page.evaluate("new Date().toLocaleTimeString('en-US',{timeZone:'America/New_York',hour:'numeric',minute:'2-digit'})")
        ago = page.evaluate("new Date(Date.now()-60000).toLocaleTimeString('en-US',{timeZone:'America/New_York',hour:'numeric',minute:'2-digit'})")
        check('shows when it last looked', any(('checked ' + t).replace('\u202f', ' ') in bar().replace('\u202f', ' ') for t in (clock, ago)), bar()[-24:])
        net['extra'] = [suspended()]; later(61000); wait(6000)
        check('a new suspension pops up', page.is_visible('#toast') and 'Suspended' in bar())
        net['mode'] = 'bad'; later(122000); wait(5600); check('one failed check keeps the alerts', mode()[0] == 'live')
        wait(8500); check('a second failed check hides them', mode() == ['off', 0], bar())
        net['mode'] = 'up'; later(150000); wait(5600); check('they come back by themselves', mode()[0] == 'live')
        net['mode'] = 'down'; ctx.set_offline(True); wait(700); check('losing the connection hides them at once', mode() == ['off', 0])
        page.reload(); wait(1500); check('opens with no connection', page.title() == 'My subway map' and page.evaluate("subway.net('day').marks.length") > 400)
        reset(.15, x, y); touch('touchStart', (195, 422)); wait(50); touch('touchEnd'); wait(650); check('station details work offline', opened() and 'Trains' in page.inner_text('#in')); page.click('#x'); wait(400)
        net['mode'] = 'up'; ctx.set_offline(False)
        # The phone does not always announce that it is back online, so allow for the app's own retry.
        for _ in range(24):
            wait(500)
            if mode()[0] == 'live': break
        check('alerts return with the connection', mode()[0] == 'live')
        check('no script errors', not errors, errors or ''); browser.close()
    print('\n' + (f'{len(failed)} failed' if failed else 'All passed')); sys.exit(bool(failed))

if __name__ == '__main__': main()
