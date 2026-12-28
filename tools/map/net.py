"""Turn the MTA schedule into drawable line bundles for each time of day."""
import math
from collections import defaultdict,Counter
from patterns import patterns,S,sh
from proj import world
POS={k:(float(s['stop_lon']),float(s['stop_lat'])) for k,s in S.items() if s['location_type']=='1'}
W={}
def w(n):
    if n not in W:
        x,y=world(*n); W[n]=(float(x),float(y))
    return W[n]
def dm(a,b): return math.hypot((a[0]-b[0])*84360,(a[1]-b[1])*111050)
def dist(a,b): return math.hypot(a[0]-b[0],a[1]-b[1])
def withstops(pts,stops):
    """make every stop of the pattern a vertex of its shape"""
    pts=[p for i,p in enumerate(pts) if i==0 or p!=pts[i-1]]
    have=set(pts)
    for s in stops:
        q=POS[s]
        if q in have: continue
        best=None
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            ax,ay=(q[0]-a[0])*84360,(q[1]-a[1])*111050; bx,by=(b[0]-a[0])*84360,(b[1]-a[1])*111050
            L=bx*bx+by*by; t=max(0,min(1,(ax*bx+ay*by)/L)) if L else 0
            e=math.hypot(ax-t*bx,ay-t*by)
            if best is None or e<best[0]: best=(e,i,t)
        e,i,t=best
        near=pts[i] if t<.02 else pts[i+1] if t>.98 else None
        if near is not None and dm(near,q)<8: continue   # already a vertex next to it
        pts.insert(i+1,q); have.add(q)
    return pts
def build(period,PT):
    pats=[(r,x,withstops(sh[x['shape']],x['stops'])) for (p,r),l in PT.items() if p==period for x in l]
    pats=[(r,x,pts if not x['rev'] else pts[::-1]) for r,x,pts in pats]
    # normalise: split an edge when another shape has a stop vertex on it
    allstops={POS[s] for r,x,_ in pats for s in x['stops']}
    def split(pts):
        out=[pts[0]]
        for a,b in zip(pts,pts[1:]):
            L=dm(a,b)
            if L>40:
                mids=[]
                for q in allstops:
                    if q==a or q==b: continue
                    da,db=dm(a,q),dm(q,b)
                    if da+db-L<.6: mids.append((da,q))
                out+= [q for _,q in sorted(mids)]
            out.append(b)
        return out
    pats=[(r,x,split(p)) for r,x,p in pats]
    E=defaultdict(set); ends=set(); adj=defaultdict(set)
    for r,x,p in pats:
        ends.add(p[0]); ends.add(p[-1])
        for a,b in zip(p,p[1:]):
            if a==b: continue
            E[frozenset((a,b))].add(r); adj[a].add(b); adj[b].add(a)
    def brk(n):
        if n in ends or len(adj[n])!=2: return True
        a,b=adj[n]; return E[frozenset((n,a))]!=E[frozenset((n,b))]
    chains=[]; of={}
    for n in list(adj):
        if not brk(n): continue
        for m in adj[n]:
            if frozenset((n,m)) in of: continue
            c=[n,m]; 
            while not brk(c[-1]):
                nx=[q for q in adj[c[-1]] if q!=c[-2]][0]; c.append(nx)
            a,b=w(c[0]),w(c[-1])
            if (b[1]-a[1])>abs(b[0]-a[0])*.6 or (b[0]<a[0] and abs(b[1]-a[1])<=abs(b[0]-a[0])*.6): c=c[::-1]
            cid=len(chains); chains.append(dict(n=c,r=set(E[frozenset((c[0],c[1]))])))
            for u,v in zip(c,c[1:]): of[frozenset((u,v))]=cid
    for c in chains:
        q=[w(n) for n in c['n']]; c['w']=q; c['len']=sum(dist(a,b) for a,b in zip(q,q[1:]))
    # route patterns as signed chain sequences
    seqs=defaultdict(list)
    for r,x,p in pats:
        o=[]
        for a,b in zip(p,p[1:]):
            if a==b: continue
            cid=of[frozenset((a,b))]; c=chains[cid]['n']; i=c.index(a); s=1 if i+1<len(c) and c[i+1]==b else -1
            if not o or o[-1]!=(cid,s): o.append((cid,s))
        seqs[r].append((x['share'],o,x))
    for r in seqs: seqs[r].sort(key=lambda t:(-sum(chains[c]['len'] for c,_ in t[1])))
    return chains,seqs,pats
# ---- order lines inside each bundle so they peel off on the correct side ----
GROUP={**dict.fromkeys('123','R'),**dict.fromkeys('456','G'),**dict.fromkeys('ACE','B'),**dict.fromkeys('BDFM','O'),**dict.fromkeys('NQRW','Y'),**dict.fromkeys('JZ','N'),'7':'P','G':'K','L':'L','GS':'S','FS':'S','H':'S','SI':'I'}
FALL='1 2 3 A C E B D F M N Q R W 4 5 6 J Z G L 7 GS FS H SI'.split()
def order(chains,seqs):
    nxt=defaultdict(lambda: defaultdict(set))    # route -> (chain,exit sign) -> next (chain,sign)
    for r,l in seqs.items():
        for _,o,_x in l:
            for a,b in zip(o,o[1:]): nxt[r][a].add(b)
            ro=[(c,-s) for c,s in o[::-1]]
            for a,b in zip(ro,ro[1:]): nxt[r][a].add(b)
    def pts(cs):
        c,s=cs; q=chains[c]['w']; return q if s>0 else q[::-1]
    def along(p,d):
        t=0
        for a,b in zip(p,p[1:]):
            l=dist(a,b)
            if t+l>=d: k=(d-t)/l if l else 0; return (a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k)
            t+=l
        return p[-1]
    def ahead(r,first,d=420):
        p=list(pts(first)); cur=first; seen={first[0]}
        while sum(dist(a,b) for a,b in zip(p,p[1:]))<d:
            n=[x for x in nxt[r][cur] if x[0] not in seen]
            if not n: break
            cur=sorted(n)[0]; seen.add(cur[0]); p+=pts(cur)[1:]
        return along(p,d)
    def turn(inc,v,q):
        dx,dy=inc; ex,ey=q[0]-v[0],q[1]-v[1]; return math.atan2(dx*ey-dy*ex,dx*ex+dy*ey)
    def side(r1,r2,start):
        """follow both routes; -1 if r1 leaves on the left of r2, +1 right, 0 unknown; also the divergence node"""
        cur=start; seen=set()
        while True:
            seen.add(cur[0]); p=pts(cur); v=p[-1]; q=along(p[::-1],250); inc=(v[0]-q[0],v[1]-q[1])
            a={x for x in nxt[r1][cur] if x[0] not in seen}; b={x for x in nxt[r2][cur] if x[0] not in seen}
            if not a or not b: return 0,v
            if a==b and len(a)==1: cur=next(iter(a)); continue
            A=a-b or a; B=b-a or b
            ta=sum(turn(inc,v,ahead(r1,x)) for x in A)/len(A); tb=sum(turn(inc,v,ahead(r2,x)) for x in B)/len(B)
            if abs(ta-tb)<.02:
                com=a&b
                if com: cur=sorted(com)[0]; continue
                return 0,v
            return (-1 if ta<tb else 1),v
    memo={}
    def rel(c,r1,r2):
        if (c,r1,r2) in memo: return memo[c,r1,r2]
        f,vf=side(r1,r2,(c,1)); b,vb=side(r1,r2,(c,-1)); b=-b
        if f and b and f!=b: res=f if (vf[1],vf[0])<(vb[1],vb[0]) else b
        else: res=f or b
        memo[c,r1,r2]=res; memo[c,r2,r1]=-res; return res
    for i,c in enumerate(chains):
        rs=sorted(c['r'],key=FALL.index)
        gs=[]; [gs.append(GROUP[r]) for r in rs if GROUP[r] not in gs]
        by={g:[r for r in rs if GROUP[r]==g] for g in gs}
        def srt(items,cmpf):
            sc={x:sum((cmpf(x,y)>0)-(cmpf(x,y)<0) for y in items if y!=x) for x in items}
            return sorted(items,key=lambda x:(sc[x],items.index(x)))
        gg=srt(gs,lambda a,b:sum(rel(i,x,y) for x in by[a] for y in by[b]))
        c['o']=[r for g in gg for r in srt(by[g],lambda x,y:rel(i,x,y))]
if __name__=='__main__':
    PT=patterns()
    for p in('day','wknd','night'):
        ch,sq,_=build(p,PT); order(ch,sq); print(p,'chains',len(ch),'short<60m',sum(c['len']<60 for c in ch),'pts',sum(len(c['n']) for c in ch))
        if p=='day':
            for c in sorted(ch,key=lambda c:-c['len'])[:46]: print(round(c['len']),c['o'],[S[k]['stop_name'] for k,v in POS.items() if v in(c['n'][0],c['n'][-1])][:4])
