"""Open the app on a phone-size screen and try the things that must not break:
every zoom gesture, streets, alerts arriving, opening with no connection, and updates reaching the phone.
Needs: pip install playwright, and Google Chrome. Run: python3 tools/test_app.py"""
import functools, http.server, json, re, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
from playwright.sync_api import sync_playwright

REPO = Path(__file__).resolve().parent.parent
FEED = '**/alerts.json'
failed = []

def check(name, passed, detail=''):
    print(('pass  ' if passed else 'FAIL  ') + name, detail)
    if not passed: failed.append(name)

def serve(folder, port, asked=None):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if asked is not None: asked.append(self.path.split('?')[0].strip('/'))
            super().do_GET()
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

def updates(browser):
    """Publish a small change to a copy of the app and see it reach a phone that already has the app."""
    asked = []; site = Path(tempfile.mkdtemp()) / 'app'; shutil.copytree(REPO, site, ignore=shutil.ignore_patterns('.git', 'work', '__pycache__')); serve(site, 8124, asked)
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True); ctx.route(FEED, lambda r: r.abort())
    def visit(ms):
        page = ctx.new_page(); page.goto('http://127.0.0.1:8124/index.html'); page.wait_for_timeout(ms); title = page.title(); page.close(); return title
    visit(2500); visit(1500); first = sorted(set(asked)); asked.clear()
    page = site / 'index.html'; page.write_text(re.sub('<title>[^<]*', '<title>A newer map', page.read_text())); subprocess.run([sys.executable, site / 'tools' / 'stamp.py'], check=True, capture_output=True)
    title = visit(4000); again = sorted({f for f in asked if f != 'sw.js'})
    check('an update shows up the first time you open the app', title == 'A newer map', title); check('and only the changed page is downloaded', again in (['', 'index.html'], ['index.html']) and 'streets.js' in first, again)
    page.write_text(page.read_text().replace('A newer map', 'Half arrived'))                                  # the page changed but sw.js still describes the old one
    sw = site / 'sw.js'; sw.write_text(re.sub("NAME = '[^']*'", "NAME = 'subway-map-broken'", sw.read_text()).replace("'index.html': '", "'index.html': 'x"))
    check('a half-finished update is not used', visit(4000) == 'A newer map'); ctx.close(); shutil.rmtree(site.parent)

def retries(browser):
    """Every look counts toward the relay's requests for the day, so an outage must not make an open app look much more often."""
    def looks(answers, seconds):
        """Opens the app, lets time pass 5 seconds at a time, and returns when it looked for alerts and what it showed in the end."""
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); page = ctx.new_page(); now, at = [0], []
        def answer(route):
            at.append(now[0]); status = answers(now[0])
            if status: route.fulfill(status=status, content_type='application/json', headers={'access-control-allow-origin': '*'}, body=json.dumps(feed([])))
            else: route.abort()
        page.route(FEED, answer); page.clock.install(); page.goto('http://127.0.0.1:8123/index.html'); page.wait_for_timeout(300)
        while now[0] < seconds: now[0] += 5; page.clock.fast_forward(5000); page.wait_for_timeout(15)
        page.wait_for_timeout(200); mode = page.evaluate('subway.status.mode'); ctx.close(); return at, mode
    at, mode = looks(lambda t: 200, 600); check('an open app looks for alerts once a minute', len(at) == 11 and mode == 'live', len(at))
    for name, status in (('the relay has no answer', 502), ('nothing comes back', 0)):
        at, mode = looks(lambda t: status, 600); check(f'when {name}, it soon settles at once a minute too', len(at) <= 14 and at[-1] - at[-2] >= 55 and mode == 'off', at)
    at, mode = looks(lambda t: 200 if t >= 12 else 0, 20); check('after a short drop in the signal the alerts are back within seconds', mode == 'live', at)
    at, mode = looks(lambda t: 0 if 60 <= t < 600 else 200, 665); check('after a long outage they are back within a minute', mode == 'live', at)

def home_screen(browser):
    """iOS 26 opens a Home Screen app on a page one status bar too short and only gives it the whole screen if the page is that tall."""
    ctx = browser.new_context(viewport={'width': 390, 'height': 797}, has_touch=True, is_mobile=True, service_workers='block'); page = ctx.new_page(); page.route(FEED, lambda r: r.abort())
    page.add_init_script("if(!location.search){Object.defineProperty(navigator,'standalone',{value:true});Object.defineProperty(screen,'height',{get:()=>844});Object.defineProperty(screen,'width',{get:()=>390})}")
    page.route('**/index.html*', lambda r: r.fulfill(status=200, content_type='text/html', body=(REPO / 'index.html').read_text().replace('env(safe-area-inset-top,0px)', '47px')))
    see = lambda: page.evaluate("(()=>{const c=subway.cam,m=subway.net('day').marks.find(m=>m.stops.includes('635')),h=document.querySelector('#cv').getBoundingClientRect().height;return[document.documentElement.offsetHeight,h,Math.round((m.c.y[m.v]-c.y)*c.k+h/2),document.documentElement.scrollHeight-innerHeight]})()")
    def launch(tab=''):
        page.set_viewport_size({'width': 390, 'height': 797}); page.goto('http://127.0.0.1:8123/index.html' + tab); page.wait_for_timeout(900); a = see(); page.set_viewport_size({'width': 390, 'height': 844}); page.wait_for_timeout(400); return a, see()
    a, b = launch(); check('opened from the Home Screen, the page asks for the whole screen and the map fills it', a[0] == 844 and b[1] == 844 and b[3] == 0, [a, b])
    page.mouse.move(200, 400); page.mouse.wheel(0, .01); page.wait_for_timeout(700); c, d = launch(); check('the map stays put as it grows, and is in the same place next time', a[2] == b[2] == c[2] == d[2], [a[2], b[2], c[2], d[2]])
    a, b = launch('?tab'); check('in a browser tab the page is just as tall as the window', a[0] == a[1] == 797 and a[3] == 0 and b[1] == 844, [a, b]); ctx.close()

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
        page.add_init_script("window.dashes=0;const p=CanvasRenderingContext2D.prototype,f=p.setLineDash;p.setLineDash=function(a){if(a.length)window.dashes++;return f.call(this,a)};window.flashed=0;(function look(){const e=document.querySelector('#card');if(e&&getComputedStyle(e).visibility==='visible')window.flashed++;if(performance.now()<1200)requestAnimationFrame(look)})()")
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
        # a tap on that message closes it, and doesn't reach a station that happens to be behind it
        page.evaluate("""()=>{const b=document.querySelector('#msg').getBoundingClientRect(),m=subway.net('day').marks.find(m=>m.stops.includes('635')),c=subway.cam;c.k=.1;c.x=m.c.x[m.v]-(b.x+b.width/2-innerWidth/2)/c.k;c.y=m.c.y[m.v]-(b.y+b.height/2-innerHeight/2)/c.k;document.querySelector('#cv').dispatchEvent(new WheelEvent('wheel',{deltaY:.01,clientX:200,clientY:300,bubbles:true,cancelable:true}))}""")
        b = page.locator('#msg').bounding_box(); wait(200); page.touchscreen.tap(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2); wait(700)
        check('tapping a message closes it and leaves the map alone', not page.is_visible('#msg') and not opened())
        reset(); a = zoom(); slide(110); check('double-tap, hold, slide down zooms in', 1.8 < zoom() / a < 2.3, round(zoom() / a, 2))
        slide(-110); check('slide up zooms back out', .88 < zoom() / a < 1.12)
        page.click('#gear'); page.click('[data-set="flip:1"]'); page.click('#x'); wait(300)
        reset(); a = zoom(); slide(-110); check('flipped direction works', 1.8 < zoom() / a < 2.3)
        page.click('#gear'); page.click('[data-set="flip:0"]'); page.click('#x'); wait(300)
        reset(); a = zoom()
        for _ in range(2): touch('touchStart', (200, 400)); wait(35); touch('touchEnd'); wait(80)
        wait(500); check('double-tap zooms in and opens nothing', 1.9 < zoom() / a < 2.1 and not opened())
        blue = lambda: page.evaluate("(()=>{const q=devicePixelRatio,d=document.querySelector('#cv').getContext('2d').getImageData(150*q,350*q,100*q,100*q).data;let n=0;for(let i=0;i<d.length;i+=4)if(Math.abs(d[i]-47)<6&&Math.abs(d[i+1]-125)<6&&Math.abs(d[i+2]-225)<6)n++;return n})()")
        reset(); touch('touchStart', (200, 400)); wait(40); touch('touchEnd'); wait(90); touch('touchStart', (200, 400)); wait(150); a = blue(); touch('touchMove', (200, 430)); wait(60); b = blue(); touch('touchEnd'); wait(400)
        check('no circle under the finger', a == b == 0, [a, b])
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
        # how far out you can go: every stop, name and logo on screen and clear of the controls, and no further
        def out_far():
            reset(.001); page.evaluate("document.querySelector('#cv').dispatchEvent(new WheelEvent('wheel',{deltaY:900,clientX:200,clientY:350,bubbles:true,cancelable:true}))"); wait(900)
            return page.evaluate("""(()=>{const c=subway.cam,N=subway.net('day'),S=subway.spread(N,c.k),l=subway.layout(N,subway.stepOf(S.z)),ox=innerWidth/2-c.x*c.k,oy=innerHeight/2-c.y*c.k;
                const seen=q=>{const e=document.querySelector(q),r=e.getBoundingClientRect();return getComputedStyle(e).visibility==='hidden'||!r.width?[]:[[r.left,r.top,r.right,r.bottom]]},shut=['#flag','#per','#streets','#gear','#card'].flatMap(seen);
                const at=(m,i,w,h)=>{const s=subway.spot(S,m,ox,oy),x=(s[0]+s[2])/2+i.dx,y=(s[1]+s[3])/2+i.dy;return[x,y,x+w,y+h]};
                const stops=window.MAP.groups.map(g=>{const x=g[0]*c.k+ox,y=g[1]*c.k+oy;return[x-3,y-3,x+3,y+3]}),all=[...stops,...l.labels.map(n=>at(n.m,n,n.w,n.h)),...l.ends.map(e=>at(e.m,e,e.w,e.d))];
                const lost=all.filter(b=>b[0]<0||b[1]<0||b[2]>innerWidth||b[3]>innerHeight||shut.some(r=>b[0]<r[2]&&b[2]>r[0]&&b[1]<r[3]&&b[3]>r[1])).length,low=i=>Math.min(...all.map(b=>b[i])),high=i=>Math.max(...all.map(b=>b[i]));
                return{lost,left:low(0),top:low(1),right:innerWidth-high(2),bottom:innerHeight-high(3)}})()""")
        for name, size in (('phone', (390, 844)), ('phone held sideways', (844, 390)), ('computer window', (1411, 759))):
            page.set_viewport_size({'width': size[0], 'height': size[1]}); wait(500)
            for state in ('card minimized', 'card open'):
                if state == 'card open': page.click('#flag'); wait(400)
                m = out_far(); gap = {k: round(v) for k, v in m.items()}
                check(f'fully zoomed out, all stops, names and logos are on screen ({name}, {state})', m['lost'] == 0, gap)
                if size[0] == 1411: check('and the map fills the window from top to bottom', m['top'] < 40 and m['bottom'] < 40)
            page.click('#fold'); wait(400)
        page.set_viewport_size({'width': 390, 'height': 844}); wait(500)
        a = page.evaluate('[subway.cam.x,subway.cam.y]'); touch('touchStart', (200, 500))
        for i in range(1, 9): touch('touchMove', (200 - 15 * i, 500 + 15 * i)); wait(12)
        touch('touchEnd'); wait(900); b = page.evaluate('[subway.cam.x,subway.cam.y,subway.cam.k]')
        check('the map cannot be dragged away', abs(a[0] - b[0]) * b[2] < 40 and abs(a[1] - b[1]) * b[2] < 40)
        # names: every station up close, fewer as you zoom out, and never on top of each other
        names = page.evaluate("""()=>{const o={bad:0,crowd:0,long:0,calm:{names:0,pointers:0,tiny:0},blink:{},first:{},close:{},far:{},big:[]};for(const p of['day','wknd','night']){const N=subway.net(p),all=N.labels.length,seen=[];for(let s=-6;s<=37;s++){const l=subway.layout(N,s),part=l.labels.length/all;seen.push(new Set(l.labels.map(n=>n.key)));
            if(s>=10)o.first[p]=Math.min(o.first[p]??1,part);if(s>=17)o.close[p]=Math.min(o.close[p]??1,part);if(s===-5){o.far[p]=l.labels.length;o.big.push(l.labels.map(n=>n.ls.join(' ').replace(/- /g,'-')))}if(s<8)for(const n of l.labels)if(n.lead)o.long=Math.max(o.long,Math.hypot(...n.lead));
            for(const f of[0,.99]){const k=.02*2**((s+f)/6),S=subway.spread(N,k),B=l.labels.map(n=>{const q=subway.spot(S,n.m,0,0),g=n.k0?k/n.k0-1:0,x=(q[0]+q[2])/2+n.dx+(g&&n.lead[0]*g),y=(q[1]+q[3])/2+n.dy+(g&&n.lead[1]*g);return[x,y,x+n.w,y+n.h]});
            if(!f&&s>=8&&s<=16)for(const[X,Y]of[[-750,1070],[-900,-900],[-300,3800]]){const v=l.labels.filter((n,i)=>B[i][2]>X*k-195&&B[i][0]<X*k+195&&B[i][3]>Y*k-375&&B[i][1]<Y*k+375);
                o.calm.names=Math.max(o.calm.names,v.length);o.calm.pointers=Math.max(o.calm.pointers,v.filter(n=>n.lead&&Math.hypot(...n.lead)>14).length);o.calm.tiny+=v.filter(n=>n.fs<7.5).length}
            if(!f)for(const[X,Y]of[[900,600],[-500,270],[-500,-6000],[3500,4500],[8000,-500]])o.crowd=Math.max(o.crowd,B.filter(b=>b[2]>X*k-195&&b[0]<X*k+195&&b[3]>Y*k-422&&b[1]<Y*k+422).length);
            for(let i=0;i<B.length;i++)for(let j=0;j<i;j++)if(Math.min(B[i][2],B[j][2])-Math.max(B[i][0],B[j][0])>2&&Math.min(B[i][3],B[j][3])-Math.max(B[i][1],B[j][1])>2)o.bad++}}
            o.blink[p]=N.labels.reduce((n,L)=>{const a=seen.findIndex(x=>x.has(L.key));return n+seen.slice(Math.max(1,a)).filter(x=>!x.has(L.key)).length},0)}return o}""")
        check('most stations are named in the first view, and all of them up close', min(names['first'].values()) >= .65 and min(names['close'].values()) == 1, names['first'])
        check('Manhattan stays uncluttered at the zooms in between', names['calm']['names'] <= 75 and names['calm']['pointers'] <= 24 and names['calm']['tiny'] == 0, names['calm'])
        big = page.evaluate("(()=>{const N=subway.net('day'),l=subway.layout(N,10),on=new Set(l.labels.map(n=>n.key));return N.labels.filter(L=>on.has(L.key)).map(L=>L.text)})()")
        check('the big stations are always among them', {'Times Sq-42 St', '34 St-Penn Station', 'Grand Central-42 St', '34 St-Herald Sq', '14 St-Union Sq', '59 St-Columbus Circle', 'Lexington Av/59 St', 'Fulton St', 'Canal St', 'Atlantic Av-Barclays Ctr'} <= set(big), len(big))
        check('zoomed right out, only big stations and the ends of lines are named', all(20 <= n <= 40 for n in names['far'].values()) and all({'Times Sq-42 St', 'Atlantic Av-Barclays Ctr', 'Broadway Junction', 'Coney Island-Stillwell Av'} <= set(b) for b in names['big']), names['far'])
        check('never more than 100 names on a phone screen', names['crowd'] <= 100, names['crowd']); check('names stay close to their stops when zoomed out', names['long'] < 60, round(names['long']))
        check('names that are showing stay as you zoom in', max(names['blink'].values()) <= 10, names['blink']); check('names never overlap', names['bad'] == 0, names['bad'])
        logos = page.evaluate("[.04,.05,.065,.1].map(k=>{const l=subway.layout(subway.net('day'),subway.stepOf(Math.log2(k/.02))).labels;return[k,Math.round(100*l.filter(n=>n.bl.length).length/l.length)]})")
        check('line logos show well before the first view', logos[0][1] >= 70 and logos[2][1] >= 85 and logos[3][1] >= 92, {k: f'{v}%' for k, v in logos})
        # lines: side by side where they split or share a street, never through each other's marker, and the stations stay on their spots
        apart = page.evaluate("""list=>Object.fromEntries(list.map(([name,at,line,far,A,B])=>[name,+Math.min(...[2.8,3.4,4.2,5.2].map(z=>{const N=subway.net('day'),k=.02*2**z,S=subway.spread(N,k),m=N.marks.find(m=>m.r.includes(line)&&m.names.some(i=>window.MAP.names[i]===at)),X=m.c.x[m.v]*k,Y=m.c.y[m.v]*k;
            const dots=l=>N.C.flatMap(c=>c.r.flatMap((r,i)=>{if(!l.includes(r))return[];const a=subway.points(S,c,i,0,0),o=[];for(let q=2;q<a.length;q+=2){const x=a[q-2],y=a[q-1],u=a[q]-x,v=a[q+1]-y,L=Math.hypot(u,v);for(let t=0;t<L;t+=2)if(Math.hypot(x+u*t/L-X,y+v*t/L-Y)<far*k)o.push([x+u*t/L,y+v*t/L,u/L,v/L,S.cell[c.id][i]])}return o}));
            const b=dots(B);let least=9;for(const p of dots(A))for(const q of b)if(Math.abs(p[2]*q[2]+p[3]*q[3])>.9)least=Math.min(least,Math.hypot(p[0]-q[0],p[1]-q[1])/Math.min(p[4],q[4]));return least})).toFixed(2)]))""",
            [['Q leaving N R W at 57 St', '57 St-7 Av', 'Q', 450, ['Q'], ['N', 'R', 'W']], ['S and 7 on 42 St', '5 Av', '7', 300, ['GS'], ['7']], ['A C and E at Chambers St', 'Chambers St', 'A', 500, ['A', 'C'], ['E']],
             ['B D and N Q on the bridge', 'York St', 'F', 500, ['B', 'D'], ['N', 'Q']], ['1 leaving 2 3 at 96 St', '103 St', '1', 400, ['1'], ['2', '3']], ['F M R E on Queens Blvd', '36 St', 'M', 300, ['R', 'M'], ['F', 'E']]])
        check('lines that split or share a street run side by side', min(apart.values()) > .8, apart)
        spots = page.evaluate("""()=>{const o={covered:0,most:0,far:0,all:0,lost:0};for(const p of['day','wknd','night']){const N=subway.net(p);for(const z of[-.5,1,2.5,4,5.5]){const k=.02*2**z,S=subway.spread(N,k);
            for(const m of N.marks){const s=subway.spot(S,m,0,0),d=Math.hypot((s[0]+s[2])/2-m.c.x[m.v]*k,(s[1]+s[3])/2-m.c.y[m.v]*k)/(S.tot[m.c.id]/m.c.r.length);o.all++;o.most=Math.max(o.most,d);if(d>.6)o.far++;if(Math.max(...m.at)-Math.min(...m.at)>=m.at.length)o.covered++}
            for(const c of N.C)for(let i=0;i<c.r.length;i++)for(let q=0;q<=9;q++)if(!isFinite(subway.lateral(S,c,i,c.len*q/9)))o.lost++}}return o}""")
        jogs = page.evaluate("""()=>{const o=[];for(const p of['day','wknd','night']){const N=subway.net(p);for(const z of[1,2.5,3.4,4.2,5.2]){const k=.02*2**z,S=subway.spread(N,k);for(const c of N.C)for(let i=0;i<c.r.length;i++)for(const e of[0,1]){if(c.len*k<6)continue;
            const l=c.lod[0],j=e?l.n-1:0,g=e?l.n-2:0,at=subway.shift(S,c,i,e?c.len:0,l.nx[j],l.ny[j]),[a,b]=[.02,2/k].map(s=>subway.lateral(S,c,i,e?c.len-s:s));if(Math.abs(a-at[0]*l.sx[g]-at[1]*l.sy[g])>1.2||Math.abs(a-b)>1.6)o.push([p,z,c.r.join(''),c.r[i]].join(' '))}}}return o}""")
        check('lines run smoothly from one stretch to the next', not jogs, jogs[:5])
        check('a station marker never covers a line that runs past', spots['covered'] == 0, spots['covered'])
        check('stations stay on their spots, the lines make way', spots['most'] < 1.6 and spots['far'] < spots['all'] * .01 and spots['lost'] == 0, {k: round(v, 2) for k, v in spots.items()})
        # streets
        on = lambda: page.evaluate("[document.querySelector('#streets').getAttribute('aria-pressed')==='true',subway.roads.state]")
        far_in = lambda: (page.evaluate("Object.assign(subway.cam,{x:-700,y:300,k:9});document.querySelector('#cv').dispatchEvent(new WheelEvent('wheel',{deltaY:-9,clientX:200,clientY:400,bubbles:true,cancelable:true}))"), wait(500), round(zoom(), 2))[2]
        check('streets are on from the start', on() == [True, 'ready']); a = far_in()
        page.click('#streets'); wait(500); b = far_in(); check('one tap hides them', not on()[0] and b < a / 2, [a, b])
        wait(500); page.reload(); wait(1500); check('and they stay hidden next time', on() == [False, '']); page.click('#streets'); page.wait_for_function("subway.roads.state==='ready'")
        reset(.3, -700, 300); wait(600); found = page.evaluate("[...new Set([...subway.roads.last.done.values()].flat().map(n=>n[0]))]")
        check('street names appear', {'W 23 St', 'E 23 St', '5 Av', 'Broadway', 'Park Av S'} <= set(found), f'{len(found)} names')
        x, y = page.evaluate("(()=>{const m=subway.net('day').marks.find(m=>m.names.some(i=>window.MAP.names[i]==='Jamaica-179 St'));return[m.c.x[m.v],m.c.y[m.v]]})()"); seen = []
        for scheme in ('light', 'dark'):                                                                # east of the last stops there are highways but no subway
            for k in (.05, .2): page.emulate_media(color_scheme=scheme); page.evaluate(f"Object.assign(subway.cam,{{x:{x + 6500},y:{y - 1500},k:{k}}});document.querySelector('#cv').dispatchEvent(new WheelEvent('wheel',{{deltaY:.01,clientX:200,clientY:400,bubbles:true,cancelable:true}}))"); wait(900); seen.append(page.evaluate("(()=>{const c=document.querySelector('#cv'),d=c.getContext('2d').getImageData(0,200,c.width,c.height-200).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i]-d[i+2]>40)n++;return n})()"))
        page.emulate_media(color_scheme='light'); reset(.3, -700, 300); wait(600); check('highways are grey, so only subway lines are yellow', sum(seen) == 0, seen)
        crash = page.evaluate("""()=>{let bad=0;for(const k of[.1,.2,.3,.6]){const N=subway.net('day'),l=subway.layout(N,subway.stepOf(Math.log2(k/.02))),S=subway.spread(N,l.k),B=l.labels.map(n=>{const q=subway.spot(S,n.m,0,0),x=(q[0]+q[2])/2+n.dx,y=(q[1]+q[3])/2+n.dy;return[x,y,x+n.w,y+n.h]});
            const s=subway.roads.steps.get('day'+l.step);if(s)for(const t of s.done.values())for(const[,x,y,dx,dy]of t){const a=x*l.k+dx,b=y*l.k+dy;if(B.some(r=>a>r[0]&&a<r[2]&&b>r[1]&&b<r[3]))bad++}}return bad}"""); check('they stay off the station names', crash == 0, crash)
        wait(500); page.reload(); wait(2500); check('switched back on, they stay on', on() == [True, 'ready'])
        page.evaluate("localStorage.setItem('subway.v1',JSON.stringify({mine:['L'],streets:false}))"); page.reload(); wait(2500)
        check('a phone that had the app before streets were the default gets them too', on() == [True, 'ready'] and page.evaluate('subway.opt.mine.join()') == 'L'); page.evaluate("subway.opt.mine.length=0")
        # the delay card starts as an icon every time
        hidden = lambda: page.evaluate("getComputedStyle(document.querySelector('#card')).visibility==='hidden'")
        top = page.evaluate("document.querySelector('#flag').getBoundingClientRect().top"); check('delays start minimized, as an icon at the top', hidden() and top < 60 and page.inner_text('#flag').strip() == '6', page.inner_text('#flag').strip())
        page.click('#flag'); wait(900); check('tapping the icon opens the card', not hidden()); page.reload(); wait(1500); check('and it is minimized again next time, without a flash of the card', hidden() and page.evaluate('window.flashed') == 0, page.evaluate('window.flashed'))
        page.click('#flag'); wait(400); page.click('#fold'); wait(400); check('the arrow minimizes it too', hidden())
        # light or dark: whatever the phone is set to, until you choose
        look = lambda: page.evaluate("""(()=>{const c=document.querySelector('#cv'),d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let s=0,n=0;for(let i=0;i<d.length;i+=4000){s+=d[i]+d[i+1]+d[i+2];n+=3}
            return[s/n<110?'dark':'light',getComputedStyle(document.querySelector('#gear')).backgroundColor==='rgb(255, 255, 255)'?'light':'dark'].join()})()""")
        def choose(v): page.click('#gear'); wait(300); page.click(f'[data-set="look:{v}"]'); page.click('#x'); wait(700)
        seen = [look()]; page.emulate_media(color_scheme='dark'); wait(500); seen.append(look()); check('light or dark follows the phone', seen == ['light,light', 'dark,dark'], seen)
        choose('light'); seen = [look()]; page.reload(); wait(1500); seen.append(look()); check('the switch can keep it light', seen == ['light,light'] * 2, seen)
        page.emulate_media(color_scheme='light'); choose('dark'); seen = [look()]; page.reload(); wait(1500); seen.append(look()); check('or dark', seen == ['dark,dark'] * 2, seen)
        choose('auto'); check('and hand it back to the phone', look() == 'light,light', look()); page.click('#flag'); wait(400)
        page.click('#gear'); text = page.inner_text('#in'); page.click('#x'); wait(300); check('settings only say it is not an MTA app', 'This is not an MTA app.' in text and 'personal' not in text)
        check('no location button, and location is never asked for', page.locator('#loc').count() == 0 and 'geolocation' not in page.content())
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
        page.reload(); wait(1500); check('opens with no connection', page.title() == 'NYC Subway Map' and page.evaluate("subway.net('day').marks.length") > 400); wait(1500); check('streets work offline', on() == [True, 'ready'])
        reset(.15, x, y); touch('touchStart', (195, 422)); wait(50); touch('touchEnd'); wait(650); check('station details work offline', opened() and 'Trains' in page.inner_text('#in')); page.click('#x'); wait(400)
        net['mode'] = 'up'; ctx.set_offline(False)
        # The phone does not always announce that it is back online, so allow for the app's own retry.
        for _ in range(24):
            wait(500)
            if mode()[0] == 'live': break
        check('alerts return with the connection', mode()[0] == 'live')
        check('no dashed lines', page.evaluate('window.dashes') == 0)
        page.click('#streets'); wait(500); check('one more tap puts the streets away', not on()[0] and zoom() <= .62)
        check('no script errors', not errors, errors or ''); ctx.close(); retries(browser); home_screen(browser); updates(browser); browser.close()
    print('\n' + (f'{len(failed)} failed' if failed else 'All passed')); sys.exit(bool(failed))

if __name__ == '__main__': main()
