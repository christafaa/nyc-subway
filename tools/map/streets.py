"""Write streets.js, the layer of streets the app can show under the subway.
Source: NYC Street Centerline (NYC Open Data), as packaged in github.com/kjhealy/nycstreets."""
import json,math,pickle,re
from collections import Counter,defaultdict
import numpy as np
from paths import WORK,REPO
from proj import world

def load():
    """The R data file as plain columns. Slow the first time, so the result is kept in tools/work."""
    kept=WORK/'streets.pkl'
    if kept.exists(): return pickle.load(open(kept,'rb'))
    import rdata
    v=rdata.parser.parse_file(WORK/'nyc_streets_sf.rda').object.value[0]; a=v.attributes; names=None
    while names is None:
        tag=(a.tag.value or a.tag.referenced_object.value).value
        if tag==b'names': names=[s.value.decode() for s in a.value[0].value]
        a=a.value[1]
    def col(n):
        c=v.value[names.index(n)]
        return [None if s.value is None else s.value.decode('utf-8','replace') for s in c.value] if c.info.type.name=='STR' else np.asarray(c.value).tolist()
    d={n:col(n) for n in('rw_type','boroughcod','streetwidt','number_tra','truck_rout','full_stree')}; d['geo']=[]
    for f in v.value[names.index('geometry')].value:
        d['geo'].append([np.column_stack(np.split(np.asarray(m.value),2)) for m in f.value])
    pickle.dump(d,open(kept,'wb')); return d

WORDS=dict(AVE='Av',AVENUE='Av',ST='St',STREET='St',BLVD='Blvd',PKWY='Pkwy',PARKWAY='Pkwy',EXPY='Expwy',EXPWY='Expwy',EXPRESSWAY='Expwy',DR='Dr',DRIVE='Dr',RD='Rd',ROAD='Rd',PL='Pl',CT='Ct',LN='Ln',ALY='Alley',TER='Ter',SQ='Sq',PLZ='Plaza',HWY='Hwy',TPKE='Tpke',BRG='Bridge',BRDG='Bridge',TUNL='Tunnel',
    CONC='Concourse',VLG='Village',CIR='Cir',EXT='Ext',JR='Jr',SR='Sr',BCH='Beach',RVR='River',LK='Lake',IS='Island',GRDN='Garden',JJ='JJ',FDR='FDR',RFK='RFK',JFK='JFK',LGA='LGA',DEKALB='DeKalb',LAGUARDIA='LaGuardia',MACDONOUGH='MacDonough')
WHOLE={'FRANKLIN D ROOSEVELT DR':'FDR Dr','AVE OF THE AMERICAS':'6 Av','AVENUE OF THE AMERICAS':'6 Av','BROOKLYN QUEENS EXPY':'Brooklyn-Queens Expwy','GRAND CONC':'Grand Concourse','ED KOCH QUEENSBORO BRG':'Queensboro Bridge','ROBERT F KENNEDY BRG':'RFK Bridge',
    'HUGH L CAREY TUNL':'Hugh L Carey Tunnel','MARINE PY-GIL HODGES MEMORIAL BRG':'Gil Hodges Bridge','CROSS BAY VETERANS MEMORIAL BRG':'Cross Bay Bridge'}
def nice(n):                                                             # street names the way the subway map writes them
    n=re.sub(r' [EWNS]B RB$','',' '.join((n or '').split()))
    if n in WHOLE: return WHOLE[n]
    if len(n.split())>1: n=re.sub(r'^AVE(NUE)? ','=Avenue ',n)
    o=[w[1:] if w[0]=='=' else WORDS[w] if w in WORDS else w.lower() if w in('OF','THE','AND','TO') and i else w if len(w)==1 or w[0].isdigit() else '-'.join(p.capitalize() for p in w.split('-')) for i,w in enumerate(n.split())]
    s=re.sub(r'\b(Mc|Mac) (?=[A-Z][a-z])',r'\1',' '.join(o)).replace('La Guardia','LaGuardia').replace('De Kalb','DeKalb').replace('Brooklyn Queens','Brooklyn-Queens')
    return re.sub(r"\b(Mc|O'|D')([a-z])",lambda m:m[1]+m[2].upper(),s)
FOOT=re.compile(r'PEDESTRIAN|\bPED\b|\bBIKE\b|BICYCLE|\bPATH\b|\bOPAS\b|\bUPAS\b|STWY|GREENWAY|FOOTBRIDGE|PROMENADE|CROSSING|\bTRL\b')       # not for traffic
RAMP=re.compile(r'\b(EN|ET|ENT|EXIT|ENTRANCE|ENTRY|RAMP|RP|CONNECTOR|APPROACH|TURNAROUND|UNDERPASS|OVERPASS)\b')                                          # drawn, but without a name

d=load(); from pyproj import Transformer
geo=Transformer.from_crs(2263,4326,always_xy=True)
big=re.compile(r'EXPY|EXPWY|PKWY|\bHWY\b|TUNL|ROOSEVELT DR$|HARLEM RIVER DR|\bBRG$'); share=defaultdict(lambda:[0,0]); segs=[]
for i,g in enumerate(d['geo']):
    t=int(d['rw_type'][i]); b=int(d['boroughcod'][i]); n=' '.join((d['full_stree'][i] or '').split())
    wide,lanes=(v if v==v and v else 0 for v in(d['streetwidt'][i],d['number_tra'][i]))
    if b==5 or t not in(1,2,3,4,9) or t!=9 and FOOT.search(n) or t in(3,4) and not lanes and 'KOSCIUSZKO' not in n: continue
    if RAMP.search(n): t=9
    L=sum(np.hypot(*np.diff(m,axis=0).T).sum() for m in g)
    if t in(1,3,4): s=share[n,b]; s[0]+=L; s[1]+=L*(lanes>=4 and wide>=44 or d['truck_rout'][i]=='2')
    for m in g:
        x,y=world(*geo.transform(m[:,0],m[:,1])); segs.append([t,b,n,np.column_stack([x,y])])
# 0 highways, 1 main streets, 2 other streets, 3 ramps
def level(t,b,n): return 3 if t==9 else 0 if t==2 or t in(3,4) and big.search(n) else 1 if share[n,b][1]>=.4*share[n,b][0] else 2

def chains(parts):
    """Join pieces of one street end to end, going as straight as possible at every corner."""
    P=[p for p in parts if len(p)>1]; key=lambda q:(round(q[0]*2),round(q[1]*2)); at=defaultdict(list)
    for i,p in enumerate(P): at[key(p[0])].append((i,0)); at[key(p[-1])].append((i,1))
    used=[False]*len(P); out=[]
    def ahead(line):
        while True:
            a,b=line[-2],line[-1]; best=None
            for i,e in at[key(b)]:
                if used[i]: continue
                q=P[i] if e==0 else P[i][::-1]; u,v=b-a,q[1]-q[0]; c=float(u@v)/(math.hypot(*u)*math.hypot(*v)+1e-9)
                if c>.5 and (best is None or c>best[0]): best=(c,i,q)
            if best is None: return line
            used[best[1]]=True; line=np.vstack([line,best[2][1:]])
    for i in sorted(range(len(P)),key=lambda i:-len(P[i])):
        if used[i]: continue
        used[i]=True; out.append(ahead(ahead(P[i])[::-1]))
    return out
def thin(p,tol):
    keep=np.zeros(len(p),bool); keep[[0,-1]]=True; st=[(0,len(p)-1)]
    while st:
        a,b=st.pop()
        if b<=a+1: continue
        q=p[a+1:b]; v=p[b]-p[a]; L=float(v@v); t=np.clip((q-p[a])@v/L,0,1) if L else np.zeros(len(q)); e=np.hypot(*(q-p[a]-t[:,None]*v).T); i=int(e.argmax())
        if e[i]>tol: keep[a+1+i]=True; st+=[(a,a+1+i),(a+1+i,b)]
    return p[keep]
def enc(v):
    v=v*2 if v>=0 else -v*2-1; s=''
    while v>=32: s+=chr((v&31)+91 if (v&31)+91!=92 else 124); v>>=5       # 32 codes that mean "more to come" (backslash is swapped for |)
    return s+chr(v+48)                                                      # and 32 that end a number
groups=defaultdict(list)
for t,b,n,p in segs: groups[level(t,b,n),'' if t==9 else nice(n)].append(p)
names=['']+sorted({n for _,n in groups if n}); idx={n:i for i,n in enumerate(names)}; text=[[] for _ in range(4)]; count=[[0,0,0.] for _ in range(4)]
for (c,n),parts in sorted(groups.items(),key=lambda kv:(kv[0][0],idx[kv[0][1]])):
    lines=[]
    for p in chains(parts):
        q=np.rint(thin(p,1.2)).astype(int); q=q[np.r_[True,np.any(np.diff(q,axis=0)!=0,axis=1)]]
        if len(q)<2: continue
        count[c][0]+=1; count[c][1]+=len(q); count[c][2]+=float(np.hypot(*np.diff(q,axis=0).T).sum())/1000; lines.append(q)
    if lines: text[c].append((idx[n],lines))
out=[]
for c in range(4):
    s='';x=y=last=0
    for i,lines in text[c]:
        s+=enc(i-last)+enc(len(lines)); last=i
        for q in lines:
            s+=enc(len(q))
            for a,b in q.tolist(): s+=enc(a-x)+enc(b-y); x,y=a,b
    out.append(s)
f=REPO/'streets.js'
f.write_text("// Streets of Manhattan, the Bronx, Brooklyn and Queens, made by tools/map/streets.py from the NYC Street Centerline (NYC Open Data, November 2025).\n// lines: highways, main streets, other streets, ramps. Each is a run of numbers: name, how many pieces, then for each piece its length and its steps in metres.\nwindow.STREETS={names:"+json.dumps(names,separators=(',',':'))+",\nlines:"+json.dumps(out,separators=(',',':'))+"};\n")
import gzip; b=f.read_bytes(); print('wrote streets.js',len(b),'bytes,',len(gzip.compress(b,9)),'compressed;',len(names),'names; pieces, points, km per kind',[[a,b,round(k)] for a,b,k in count])
