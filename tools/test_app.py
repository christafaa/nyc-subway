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
        page.add_init_script("window.dashes=0;const p=CanvasRenderingContext2D.prototype,f=p.setLineDash;p.setLineDash=function(a){if(a.length)window.dashes++;return f.call(this,a)}")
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
        # Manhattan stands upright: stops on one avenue share a line straight up the screen, and so does the west shore
        lean = page.evaluate("""(()=>{const M=window.MAP,at=(n,r)=>{const m=M.periods.day.m.find(m=>m[4].some(i=>M.names[i]===n)&&m[3].split(' ').includes(r));return M.groups[m[0]]};
            const a=at('72 St','C'),b=at('103 St','C'),deg=(p,q)=>Math.atan2(q[0]-p[0],p[1]-q[1])*180/Math.PI;
            const pts=[];for(const poly of M.land.city)for(const ring of poly){let x=0,y=0;for(let i=0;i<ring.length;i+=2){x+=ring[i];y+=ring[i+1];pts.push([x,y])}}
            const west=(y0,y1)=>pts.filter(p=>p[1]>y0&&p[1]<y1&&p[0]<-1500).sort((p,q)=>p[0]-q[0])[0];
            return[deg(a,b),deg(west(-1500,-500),west(-7000,-6000))]})()""")
        check('avenues run straight up the screen', abs(lean[0]) < 1, round(lean[0], 2)); check("so does Manhattan's west edge", abs(lean[1]) < 5, round(lean[1], 1))
        # how far out you can go: every stop in view beside the controls, and no further
        def out_far():
            reset(.001); page.evaluate("document.querySelector('#cv').dispatchEvent(new WheelEvent('wheel',{deltaY:900,clientX:200,clientY:350,bubbles:true,cancelable:true}))"); wait(700)
            return page.evaluate("""(()=>{const c=subway.cam,box=q=>document.querySelector(q).getBoundingClientRect(),shut=document.querySelector('#card').classList.contains('off'),side=innerWidth>innerHeight;
                const l=side?box(shut?'#flag':'#card').right:0,r=side?box('#per').left:innerWidth,t=side?0:box(shut?'#top':'#card').bottom;
                const p=window.MAP.groups.map(g=>[(g[0]-c.x)*c.k+innerWidth/2,(g[1]-c.y)*c.k+innerHeight/2]),xs=p.map(q=>q[0]),ys=p.map(q=>q[1]);
                return[Math.min(...xs)-l,r-Math.max(...xs),Math.min(...ys)-t,innerHeight-Math.max(...ys),c.k]})()""")
        for name, size in (('upright', (390, 844)), ('sideways', (844, 390))):
            page.set_viewport_size({'width': size[0], 'height': size[1]}); wait(500)
            for state in ('card open', 'card minimized'):
                if state == 'card minimized': page.click('#fold'); wait(400)
                m = out_far(); check(f'fully zoomed out, every stop is in view ({name}, {state})', min(m[:4]) >= 10 and (m[0] + m[1] < 90 or m[2] + m[3] < 90), [round(v) for v in m[:4]])
            page.click('#flag'); wait(400)
        page.set_viewport_size({'width': 390, 'height': 844}); wait(500)
        a = page.evaluate('[subway.cam.x,subway.cam.y]'); touch('touchStart', (200, 500))
        for i in range(1, 9): touch('touchMove', (200 - 15 * i, 500 + 15 * i)); wait(12)
        touch('touchEnd'); wait(900); b = page.evaluate('[subway.cam.x,subway.cam.y,subway.cam.k]')
        check('the map cannot be dragged away', abs(a[0] - b[0]) * b[2] < 40 and abs(a[1] - b[1]) * b[2] < 40)
        # names: all of them from the first view inwards, as many as fit further out, and never on top of each other
        names = page.evaluate("""()=>{const o={bad:0,min:{}};for(const p of['day','wknd','night']){const N=subway.net(p),all=N.labels.length;for(let s=-6;s<=29;s++){const l=subway.layout(N,s);if(s>=11)o.min[p]=Math.min(o.min[p]??1,l.labels.length/all);if(s===-4)o[p]=l.labels.length;
            for(const f of[0,.99]){const k=.02*2**((s+f)/6),S=subway.spread(N,k),B=l.labels.map(n=>{const q=subway.spot(S,n.m,0,0),g=n.lead?k/n.k0-1:0,x=(q[0]+q[2])/2+n.dx+(g&&n.lead[0]*g),y=(q[1]+q[3])/2+n.dy+(g&&n.lead[1]*g);return[x,y,x+n.w,y+n.h]});
            for(let i=0;i<B.length;i++)for(let j=0;j<i;j++)if(Math.min(B[i][2],B[j][2])-Math.max(B[i][0],B[j][0])>2&&Math.min(B[i][3],B[j][3])-Math.max(B[i][1],B[j][1])>2)o.bad++}}}return o}""")
        check('every station is named from the first view inwards', min(names['min'].values()) == 1, names['min']); check('over 100 names even fully zoomed out', min(names[p] for p in ('day', 'wknd', 'night')) > 100, {p: names[p] for p in ('day', 'wknd', 'night')}); check('names never overlap', names['bad'] == 0, names['bad'])
        # the delay card folds into the icon and stays that way
        page.click('#fold'); wait(400); hidden = lambda: page.evaluate("getComputedStyle(document.querySelector('#card')).visibility==='hidden'")
        top = page.evaluate("document.querySelector('#flag').getBoundingClientRect().top"); check('the card folds into an icon at the top', hidden() and top < 60 and page.inner_text('#flag').strip() == '6', page.inner_text('#flag').strip())
        wait(500); page.reload(); wait(1500); check('and stays folded next time', hidden()); page.click('#flag'); wait(400); check('tapping the icon brings it back', not hidden())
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
        check('no dashed lines', page.evaluate('window.dashes') == 0)
        check('no script errors', not errors, errors or ''); browser.close()
    print('\n' + (f'{len(failed)} failed' if failed else 'All passed')); sys.exit(bool(failed))

if __name__ == '__main__': main()
