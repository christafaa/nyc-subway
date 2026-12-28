"""Read the MTA subway schedule once and keep the parts the map needs."""
import json,pickle
from collections import defaultdict
from paths import GTFS,WORK
def L(n): return json.load(open(GTFS/f'{n}.json'))
def tsec(s):
    h,m,x=s.split(':'); return int(h)*3600+int(m)*60+int(x)
def load():
    T={t['trip_id']:t for t in L('trips')}
    S={s['stop_id']:s for s in L('stops')}
    st=defaultdict(list)
    for r in L('stop_times'):
        st[r['trip_id']].append((int(r['stop_sequence']),r['stop_id'],tsec(r['departure_time'] or r['arrival_time'])))
    for k in st: st[k].sort()
    sh=defaultdict(list)
    for r in L('shapes'): sh[r['shape_id']].append((int(r['shape_pt_sequence']),float(r['shape_pt_lon']),float(r['shape_pt_lat'])))
    for k in sh: sh[k]=[(a,b) for _,a,b in sorted(sh[k])]
    return T,S,st,sh
if __name__=='__main__':
    T,S,st,sh=load(); pickle.dump((T,S,dict(st),dict(sh)),open(WORK/'gtfs.pkl','wb')); print(len(T),'trips,',len(S),'stops,',len(sh),'shapes')
