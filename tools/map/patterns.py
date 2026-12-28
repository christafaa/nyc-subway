"""The stops and track each line normally uses on weekdays, weekends and late at night."""
import pickle
from collections import defaultdict,Counter
from paths import WORK
T,S,st,sh=pickle.load(open(WORK/'gtfs.pkl','rb'))
def par(x): return x[:-1] if x[-1] in 'NS' else x
ALIAS={'6X':'6','7X':'7','FX':'F'}
SKIP={'SI'}                       # not on this map
def periods(t):
    s=st[t['trip_id']]; mid=(s[0][2]+s[-1][2])/2/3600; svc=t['service_id']; o=[]
    if svc=='Weekday' and 6.5<=mid<=21: o.append('day')
    if svc in('Saturday','Sunday') and 8<=mid<=22: o.append('wknd')
    if svc=='Weekday' and (mid<=4.5 or 24.75<=mid<=28.5): o.append('night')
    return o
def patterns(minshare=.10):
    C=defaultdict(Counter); SHP=defaultdict(Counter)
    for t in T.values():
        if t['route_id'] in SKIP: continue
        r=ALIAS.get(t['route_id'],t['route_id'])
        stops=tuple(par(x[1]) for x in st[t['trip_id']])
        d=t['direction_id']
        key=stops[::-1] if d=='1' else stops
        for p in periods(t):
            C[(p,r)][key]+=1; SHP[(p,r,key)][(t['shape_id'],d)]+=1
    out=defaultdict(list)
    for (p,r),c in C.items():
        tot=sum(c.values())
        for k,v in c.most_common():
            if v/tot>=minshare:
                # prefer a direction-0 shape
                shp=SHP[(p,r,k)]
                best=sorted(shp.items(), key=lambda kv:(kv[0][1]!='0',-kv[1]))[0][0]
                out[(p,r)].append(dict(stops=k,shape=best[0],rev=best[1]=='1',share=v/tot))
    return out
