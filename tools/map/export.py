"""Put lines, stations, land and PATH together in one file for emit.py."""
import json,math,pickle,shapely
from paths import WORK,GTFS
from collections import defaultdict
from shapely.geometry import Polygon,LineString,box
from shapely.ops import unary_union
from patterns import patterns,S,sh
from proj import world,P,LON0,LAT0,KX,KY
from net import build,order,POS,w,dist,GROUP,FALL
net=json.load(open(WORK/'stations.json'))
cxof={}; 
for s in net['stations']:
    for p in s['platforms']: cxof[p['gtfs_stop_id']]=s['complex_id']
miss=[k for k in POS if k not in cxof]; print('stops without complex',[(m,S[m]['stop_name']) for m in miss])
cxlist=sorted({cxof[k] for k in POS if k in cxof},key=int); cxi={c:i for i,c in enumerate(cxlist)}
def rdp(pts,keep,tol):
    keep=set(keep)|{0,len(pts)-1}; idx=sorted(keep); out=set(idx)
    def rec(a,b):
        if b<=a+1: return
        (ax,ay),(bx,by)=pts[a],pts[b]; L=math.hypot(bx-ax,by-ay); m=0;mi=None
        for i in range(a+1,b):
            x,y=pts[i]
            if L==0: d=math.hypot(x-ax,y-ay)
            else:
                t=max(0,min(1,((x-ax)*(bx-ax)+(y-ay)*(by-ay))/(L*L))); d=math.hypot(x-ax-t*(bx-ax),y-ay-t*(by-ay))
            if d>m: m,mi=d,i
        if m>tol: out.add(mi); rec(a,mi); rec(mi,b)
    for a,b in zip(idx,idx[1:]): rec(a,b)
    return sorted(out)
def delta(pts):
    o=[];px=py=0
    for x,y in pts:
        x,y=round(x),round(y); o+=[x-px,y-py]; px,py=x,y
    return o
PT=patterns(); periods={}; names=[]; nidx={}
def nm(s):
    if s not in nidx: nidx[s]=len(names); names.append(s)
    return nidx[s]
stopname={k:S[k]['stop_name'] for k in POS}
for per in('day','wknd','night'):
    ch,sq,pats=build(per,PT); order(ch,sq)
    serve=defaultdict(set)                       # stop -> routes stopping
    for r,l in sq.items():
        for _,_,x in l:
            for s in x['stops']: serve[s].add(r)
    if per=='day':                               # Z shares the J tracks in rush hours
        pass
    # candidate chain vertices for each stop
    nodeat=defaultdict(list)
    for i,c in enumerate(ch):
        for j,n in enumerate(c['n']): nodeat[n].append((i,j))
    allv=[(n,i,j) for n,v in nodeat.items() for i,j in v]
    bycx=defaultdict(list)
    for s,rs in serve.items(): bycx[cxof[s]].append((s,rs))
    marks=[];forced=defaultdict(set)
    for cx,l in sorted(bycx.items(),key=lambda t:int(t[0])):
        cand=defaultdict(lambda:[set(),set()])
        for s,rs in l:
            q=POS[s]
            for r in rs:
                hit=[(i,j) for i,j in nodeat.get(q,[]) if r in ch[i]['r']]
                if not hit:
                    d,i,j=min((math.hypot((n[0]-q[0])*84360,(n[1]-q[1])*111050),i,j) for n,i,j in allv if r in ch[i]['r'])
                    if d>30: print('  far stop',per,stopname[s],r,round(d))
                    hit=[(i,j)]
                for i,j in hit: cand[i,j][0].add(r); cand[i,j][1].add(s)
        need={r for s,rs in l for r in rs}; needs={(s,r) for s,rs in l for r in rs}
        while needs:
            best=max(cand.items(),key=lambda kv:(sum((s,r) in needs for s in kv[1][1] for r in kv[1][0]),ch[kv[0][0]]['len']))
            (i,j),(rs,ss)=best; got={(s,r) for s in ss for r in rs}&needs
            if not got: print('uncovered',per,needs); break
            needs-=got; rr=[r for r in ch[i]['o'] if r in rs]
            marks.append([cxi[cx],i,j,rr,sorted(ss)]); forced[i].add(j)
    # merge marks of one complex on the same chain vertex
    leaf=defaultdict(set)
    for r,l in sq.items():
        endsr=defaultdict(int); inner=set()
        for _,_,x in l:
            inner|=set(x['stops'][1:-1])
        for _,_,x in l:
            for e in(x['stops'][0],x['stops'][-1]):
                if e not in inner: leaf[e].add(r)
    outc=[];vmap=[]
    for i,c in enumerate(ch):
        ix=rdp(c['w'],forced[i],5); vmap.append({k:n for n,k in enumerate(ix)}); outc.append([c['o'],delta([c['w'][k] for k in ix])])
    paths={}
    for r,l in sq.items():
        done=set(); pl=[]
        for _,o,_x in l:
            run=[]
            for k,(c,s) in enumerate(o+[(None,0)]):
                if c is not None and c not in done: run.append((c,s,k)); continue
                if run:
                    a=run[0][2]-1; b=run[-1][2]+1
                    sg=lambda t:(t[0]+1)*t[1]
                    pl.append([sg(o[a]) if a>=0 else 0,[sg(t) for t in run],sg(o[b]) if b<len(o) else 0]); done|={t[0] for t in run}; run=[]
        paths[r]=pl
    mk=[]
    for cx,i,j,rr,ss in marks:
        term=[r for r in rr if any(r in leaf[s] for s in ss)]
        mk.append([cx,i,vmap[i][j],rr,sorted({nm(stopname[s]) for s in ss}),term,ss])
    periods[per]=dict(c=outc,p=paths,m=mk)
    print(per,'chains',len(outc),'pts',sum(len(c[1])//2 for c in outc),'marks',len(mk),'bytes',len(json.dumps(periods[per],separators=(',',':'))))
# ---- land ----
land,lake,boro,un=pickle.load(open(WORK/'geo.pkl','rb'))
city=unary_union([g for g in boro.values()]).buffer(0)
hud=Polygon([(-74.0135,40.7600),(-74.0195,40.7665),(-74.0140,40.7745),(-74.0075,40.7835),(-74.0005,40.7920),(-73.9935,40.8010),(-73.9860,40.8110),(-73.9790,40.8220),(-73.9722,40.8335),(-73.9665,40.8445),(-73.9625,40.8530),(-73.9570,40.8650),(-73.9510,40.8775),(-73.9435,40.8920),(-73.9335,40.9130),(-73.9255,40.9300),(-73.9175,40.9500),(-73.9085,40.98),(-73.90,41.03),(-73.915,41.10),(-73.93,41.20),(-73.975,41.33),(-73.955,41.33),(-73.90,41.20),(-73.875,41.10),(-73.885,41.03),(-73.8895,40.98),(-73.8985,40.95),(-73.9045,40.93),(-73.9095,40.9155),(-73.915,40.90),(-73.93,40.87),(-73.95,40.84),(-73.975,40.80),(-74.00,40.765)])
region=city.buffer(.0045).buffer(-.0045).buffer(.0002)
outer=land.difference(region).difference(hud)
outer=outer.intersection(box(-75.1,40.05,-73.0,41.6))
def proj(g):
    out=[]
    for p in getattr(g,'geoms',[g]):
        if p.geom_type!='Polygon' or p.is_empty: continue
        def ring(c):
            c=shapely.segmentize(LineString(c),.004).coords; x,y=world([a for a,_ in c],[b for _,b in c]); return list(zip(x.tolist(),y.tolist()))
        q=Polygon(ring(p.exterior.coords),[ring(h.coords) for h in p.interiors if Polygon(h).area>2e-6]); out.append(q if q.is_valid else q.buffer(0))
    return unary_union(out)
def rings(g,tol,amin,open_=0):
    g=proj(g)
    if open_: g=g.buffer(-open_).buffer(open_*1.0)
    g=g.simplify(tol); o=[]
    for p in getattr(g,'geoms',[g]):
        if p.geom_type=='Polygon' and p.area>amin: o.append([delta(list(p.exterior.coords)[:-1])]+[delta(list(h.coords)[:-1]) for h in p.interiors if Polygon(h).area>amin])
    return o
cd=json.load(open(WORK/'districts.geojson'))
from shapely.geometry import shape
jia={int(f['properties']['BoroCD']):shapely.make_valid(shape(f['geometry'])) for f in cd['features'] if int(f['properties']['BoroCD'])%100>20}
parkids=[164,226,227,228,355,481,482]; air=[480,483]
parks=unary_union([jia[i] for i in parkids]+[un]).intersection(city)
airs=unary_union([jia[i] for i in air]).intersection(city)
G=dict(city=rings(city,14,45000,9),outer=rings(outer,30,200000),parks=rings(parks,14,60000),air=rings(airs,20,60000))
print({k:(len(v),len(json.dumps(v,separators=(',',':')))) for k,v in G.items()})
# ---- PATH ----
cr=json.load(open(WORK/'rail.json')); rt=json.load(open(WORK/'rail.geojson'))
pst=[s for s in cr['stations'] if any(str(r).startswith('path:') for r in s.get('route_ids',[]))]
print([(s['name'],s['coordinates'],[r[5:] for r in s['route_ids'] if r.startswith('path:')]) for s in pst])
seg=defaultdict(int); lines=[]
for f in rt['features']:
    if not f['id'].startswith('path:'): continue
    g=f['geometry']; cs=[g['coordinates']] if g['type']=='LineString' else g['coordinates']
    for c in cs:
        cur=[]
        for a,b in zip(c,c[1:]):
            k=frozenset((tuple(a),tuple(b)))
            if seg[k]: 
                if len(cur)>1: lines.append(cur)
                cur=[]; continue
            seg[k]+=1; cur=(cur or [a])+[b]
        if len(cur)>1: lines.append(cur)
PL=[]
for c in lines:
    x,y=world([a[0] for a in c],[a[1] for a in c]); q=list(zip(x.tolist(),y.tolist())); L=sum(dist(a,b) for a,b in zip(q,q[1:]))
    if L>60: PL.append(delta(list(LineString(q).simplify(8).coords)))
print('PATH lines',len(PL))
PS=[[s['name']]+[round(float(v)) for v in world(*s['coordinates'])]+[[r[5:] for r in s['route_ids'] if r.startswith('path:')]] for s in pst]
RT=[]
info={r['gtfs_id']:r for r in net['routes']}
gt={r['route_id']:r for r in json.load(open(GTFS/'routes.json'))}
R={r:dict(c='#'+gt[r]['route_color'],g=GROUP[r],n=gt[r]['route_long_name'],d=gt[r]['route_desc']) for r in FALL}
cx=[]
for c in cxlist:
    ks=[k for k in POS if cxof.get(k)==c]; x=sum(w(POS[k])[0] for k in ks)/len(ks); y=sum(w(POS[k])[1] for k in ks)/len(ks); cx.append([round(x),round(y),ks])
json.dump(dict(names=names,periods=periods,geo=G,path=dict(l=PL,s=PS),routes=R,cx=cx,stop=stopname),open(WORK/'raw.json','w'),separators=(',',':'))
