"""Shoreline, boroughs, parks and airports."""
import numpy as np, shapely, json, pickle
from shapely.geometry import Polygon, shape
from shapely.ops import unary_union
from paths import WORK
BB=(-75.2,40.0,-72.9,41.7)
def gshhs():
    raw=np.memmap(WORK/'gshhs_f.dat',dtype='<f4',mode='r')
    land=[];lake=[]
    for line in open(WORK/'gshhsmeta_f.dat'):
        f=line.split(); typ=int(f[0]); npts=int(f[2]); s=float(f[3]); n=float(f[4]); off=int(f[5]); cnt=int(f[6])
        if n<BB[1] or s>BB[3]: continue
        a=np.array(raw[off//4:(off+cnt)//4]).reshape(-1,2)
        lon=a[:,0].copy(); lon[lon>180]-=360
        if lon.max()<BB[0] or lon.min()>BB[2]: continue
        p=Polygon(np.c_[lon,a[:,1]])
        c=shapely.clip_by_rect(p,*BB)
        if c.is_empty: continue
        (land if typ==1 else lake).append(shapely.make_valid(c))
    return unary_union(land), unary_union(lake) if lake else None
def topo(fn):
    d=json.load(open(fn)); sx,sy=d['transform']['scale']; tx,ty=d['transform']['translate']; arcs=[]
    for a in d['arcs']:
        x=y=0; o=[]
        for dx,dy in a: x+=dx;y+=dy;o.append((x*sx+tx,y*sy+ty))
        arcs.append(o)
    def ring(r):
        o=[]
        for i in r:
            a=arcs[i] if i>=0 else arcs[~i][::-1]
            o+=a if not o else a[1:]
        return o
    out=[]
    for g in list(d['objects'].values())[0]['geometries']:
        if g['type'] is None: continue
        ps=[g['arcs']] if g['type']=='Polygon' else g['arcs']
        out.append((g['properties'],unary_union([shapely.make_valid(Polygon(ring(p[0]),[ring(h) for h in p[1:]])) for p in ps])))
    return out
if __name__=='__main__':
    land,lake=gshhs(); print(land.geom_type, len(getattr(land,'geoms',[land])), shapely.get_num_coordinates(land), lake and shapely.get_num_coordinates(lake))
    b=json.load(open(WORK/'boroughs.geojson')); boro={f['properties']['BoroName']:shapely.make_valid(shape(f['geometry'])) for f in b['features']}
    un=[g for p,g in topo(WORK/'unpopulated.topo.json') if p['MODZCTA']==99999][0]; print('unpop',un.geom_type,len(un.geoms),shapely.get_num_coordinates(un))
    pickle.dump((land,lake,boro,un),open(WORK/'geo.pkl','wb'))
