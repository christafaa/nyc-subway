"""Turn the MTA schedule into drawable line bundles for each time of day."""
import math
from collections import defaultdict,Counter
from itertools import combinations,groupby,permutations,product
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
        pts.insert(len(pts) if t==1 and i==len(pts)-2 else 0 if t==0 and i==0 else i+1,q); have.add(q)     # the MTA's track can stop short of the last station
    return pts
# lines of one group that run in the same street as another line: they take over its path there, so all of them end up in one bundle, side by side
JOIN=[(['GS'],['7']),(['N','W'],['E','F','M']),(['FS'],['B','Q'])]
def follow(pats,near=8,touch=3,least=30):
    def cum(q):
        s=[0]
        for a,b in zip(q,q[1:]): s.append(s[-1]+dist(a,b))
        return s
    def at(q,s,d):
        i=next((i for i in range(1,len(q)) if s[i]>=d),len(q)-1); f=max(0,min(1,(d-s[i-1])/((s[i]-s[i-1]) or 1)))
        return i,f,(q[i-1][0]+(q[i][0]-q[i-1][0])*f,q[i-1][1]+(q[i][1]-q[i-1][1])*f)
    def beside(q,s,p,u):                        # how far point p is from path q where q runs the same way as u
        b=(1e9,0)
        for i in range(1,len(q)):
            (ax,ay),(bx,by)=q[i-1],q[i]; dx,dy=bx-ax,by-ay; L=math.hypot(dx,dy)
            if L<1e-6 or abs(dx*u[0]+dy*u[1])<.85*L: continue
            t=max(0,min(1,((p[0]-ax)*dx+(p[1]-ay)*dy)/L/L)); d=math.hypot(p[0]-ax-t*dx,p[1]-ay-t*dy)
            if d<b[0]: b=(d,s[i-1]+t*L)
        return b
    stops={POS[k] for _,x,_ in pats for k in x['stops']}
    for who,lead in JOIN:
        for n,(r,x,pts) in enumerate(pats):
            if r not in who: continue
            q=[w(p) for p in pts]; s=cum(q); best=None      # where they are within `touch` metres, and in between never more than `near`
            for m,(r2,_,path) in enumerate(pats):
                if r2 not in lead: continue
                Q=[w(p) for p in path]; Z=cum(Q); run=None; same={frozenset(e) for e in zip(path,path[1:])}
                for k in range(int(s[-1]//5)+1):
                    i,_,p=at(q,s,k*5); L=(s[i]-s[i-1]) or 1
                    if frozenset((pts[i-1],pts[i])) in same: continue     # on the same track already
                    d,t=beside(Q,Z,p,((q[i][0]-q[i-1][0])/L,(q[i][1]-q[i-1][1])/L))
                    if run and (d>near or abs(t-was)>15): run=None
                    was=t
                    if d<touch:
                        if run: run[1],run[3]=k*5,t
                        else: run=[k*5,k*5,t,t,m]
                        if best is None or run[1]-run[0]>best[1]-best[0]: best=run
            if not best: continue
            a,b,ta,tb,m=best; path=pats[m][2]; Q=[w(p) for p in path]; Z=cum(Q)
            if s[-1]-b<6: b=s[-1]
            if b-a<least: continue
            def corner(t):                      # a point on the leading line's path that both share from here on
                i,f,_=at(Q,Z,t); u,v=path[i-1],path[i]
                for e,o in((u,Z[i-1]),(v,Z[i])):
                    if abs(o-t)<12: return e
                return (u[0]+(v[0]-u[0])*f,u[1]+(v[1]-u[1])*f)
            A,B=(pts[0] if a<=1 else corner(ta)),(pts[-1] if b==s[-1] else corner(tb))
            for e in(A,B):                      # every line that uses this piece of track gets the new point
                if e in path: continue
                i=at(Q,Z,ta if e==A else tb)[0]; u,v=path[i-1],path[i]
                for h,(r3,x3,p3) in enumerate(pats):
                    o=[p3[0]]
                    for c,d in zip(p3,p3[1:]):
                        if {c,d}=={u,v}: o.append(e)
                        o.append(d)
                    pats[h]=(r3,x3,o)
                path=pats[m][2]; Q=[w(p) for p in path]; Z=cum(Q)
            i,j=path.index(A),path.index(B); mid=path[i:j+1] if i<=j else path[j:i+1][::-1]
            keep=[p for p,o in zip(pts,s) if o<a-15 or o>b+15 or p in stops and not a<=o<=b]
            head=[p for p in keep if s[pts.index(p)]<a]; tail=[p for p in keep if s[pts.index(p)]>b]
            pats[n]=(r,x,head+[p for p in mid if p not in head and p not in tail]+tail)
            print('  ',r,'runs beside',pats[m][0],'for',round(b-a),'m')
    return pats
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
    pats=follow([(r,x,split(p)) for r,x,p in pats])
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
GROUP={**dict.fromkeys('123','R'),**dict.fromkeys('456','G'),**dict.fromkeys('ACE','B'),**dict.fromkeys('BDFM','O'),**dict.fromkeys('NQRW','Y'),**dict.fromkeys('JZ','N'),'7':'P','G':'K','L':'L','GS':'S','FS':'S','H':'S'}
FALL='1 2 3 A C E B D F M N Q R W 4 5 6 J Z G L 7 GS FS H'.split()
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
def ends(chains):
    """node -> the chain ends that meet there, as (chain, 0 for its start or 1 for its end)"""
    o=defaultdict(list)
    for i,c in enumerate(chains): o[c['n'][0]].append((i,0)); o[c['n'][-1]].append((i,1))
    return o
def onright(p,q):
    """two tracks that leave the same point: is q on the right of p once they are 12 m apart? None if they never are"""
    def walk(p,d):
        for a,b in zip(p,p[1:]):
            L=dist(a,b)
            if L>=d: return (a[0]+(b[0]-a[0])*d/L,a[1]+(b[1]-a[1])*d/L)
            d-=L
        return p[-1]
    def near(p,q):
        best=(1e9,0)
        for (ax,ay),(bx,by) in zip(p,p[1:]):
            dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
            if L: t=max(0,min(1,((q[0]-ax)*dx+(q[1]-ay)*dy)/L)); best=min(best,(math.hypot(q[0]-ax-t*dx,q[1]-ay-t*dy),dy*(q[0]-ax)-dx*(q[1]-ay)))
        return best
    for s in range(10,1500,10):
        u=near(q,walk(p,s)); v=near(p,walk(q,s))
        if min(u[0],v[0])>12: return u[1]>0
def neighbours(chains,close=60,step=25):
    """Bundles that run next to each other for at least 200 m and never cross: [bundle, bundle, 1 if they run the same way or else -1, [[metres along the one, metres along the other, metres apart, above 0 if the other is on the right], ...]]"""
    box=[(min(x for x,_ in c['w']),min(y for _,y in c['w']),max(x for x,_ in c['w']),max(y for _,y in c['w'])) for c in chains]; out=[]
    for (i,a),(j,b) in combinations(enumerate(chains),2):
        A,B=box[i],box[j]
        if a['r']&b['r'] or {a['n'][0],a['n'][-1]}&{b['n'][0],b['n'][-1]} or A[0]>B[2]+close or B[0]>A[2]+close or A[1]>B[3]+close or B[1]>A[3]+close: continue
        runs=[]; s=0
        for (ax,ay),(bx,by) in zip(a['w'],a['w'][1:]):
            L=math.hypot(bx-ax,by-ay); d=-s%step
            while d<L:
                x,y,ux,uy=ax+(bx-ax)*d/L,ay+(by-ay)*d/L,(bx-ax)/L,(by-ay)/L; best=None; t=0
                for (cx,cy),(ex,ey) in zip(b['w'],b['w'][1:]):
                    vx,vy=ex-cx,ey-cy; M=math.hypot(vx,vy)
                    if M:
                        f=max(0,min(1,((x-cx)*vx+(y-cy)*vy)/M/M)); px,py=cx+vx*f-x,cy+vy*f-y; g=math.hypot(px,py); cos=(vx*ux+vy*uy)/M
                        if g<close and abs(cos)>.85 and (best is None or g<abs(best[2])): best=[s+d,t+f*M,math.copysign(g,ux*py-uy*px),1 if cos>0 else -1]
                    t+=M
                if best:
                    if runs and s+d-runs[-1][-1][0]<step*1.5 and runs[-1][-1][3]==best[3]: runs[-1].append(best)
                    else: runs.append([best])
                d+=step
            s+=L
        for r in runs:
            if len(r)*step>=200 and (all(q[2]>0 for q in r) or all(q[2]<0 for q in r)): out.append([i,j,r[0][3],[[round(v) for v in q[:3]] for q in r]])
    return out
def untangle(chains,stops):
    """Give every bundle the order that makes the fewest lines cross where bundles meet, lines of one color staying together.
    First of all, lines that stop at a station lie next to each other there, so its marker doesn't cover one that runs past.
    stops: bundle -> the sets of lines that share a marker. Lines of one color may change places: the app draws those straight on, see split() in index.html"""
    E=ends(chains); at=defaultdict(list); out=lambda q: chains[q[0]]['w'] if q[1]==0 else chains[q[0]]['w'][::-1]; sides={}
    def right(a,b):
        if (a,b) not in sides: sides[a,b]=onright(out(a),out(b))
        return sides[a,b]
    for n,l in E.items():
        for q in l: at[q[0]].append((q,[x for x in l if x!=q]))
    seen=lambda q,o,leaving: o if (q[1]==0)==leaving else o[::-1]        # from left to right for someone leaving or arriving there
    def crossed(i,o):
        """[crossings of different colors, of the same color] at both ends of bundle i if its order is o"""
        n=[0,0]
        for me,others in at[i]:
            come,go=seen(me,o,False),seen(me,o,True); order={q:seen(q,chains[q[0]]['o'],True) for q in others}
            for q,l in order.items():                                    # lines that go on together
                both=[r for r in come if r in l]
                for x,y in combinations(both,2): n[GROUP[x]==GROUP[y]]+=l.index(x)>l.index(y)
            for a,b in combinations(others,2):                           # lines that leave this bundle on two sides
                if not(set(order[a])<set(o) and set(order[b])<set(o)) or right(a,b) is None: continue
                if not right(a,b): a,b=b,a
                for x in order[a]:
                    for y in order[b]:
                        if x!=y: n[GROUP[x]==GROUP[y]]+=come.index(x)>come.index(y)
            for stem in others:                                          # or this bundle is one of the sides
                l=seen(stem,chains[stem[0]]['o'],False)
                if not set(o)<set(l): continue
                for q in others:
                    if q==stem or not set(order[q])<set(l) or right(me,q) is None: continue
                    for x in go:
                        for y in order[q]:
                            if x!=y: n[GROUP[x]==GROUP[y]]+=(l.index(x)>l.index(y))==right(me,q)
        return n
    past=lambda i,q: sum(len(q[min(map(q.index,g)):max(map(q.index,g))+1])-len(g) for g in stops[i])
    def cost(i,q,was): a,b=crossed(i,q); return past(i,q),a,b,sum(q.index(x)>q.index(y) for x,y in combinations(was,2))
    for turn in range(9):
        moved=False
        for i,c in enumerate(chains):
            if len(c['o'])<2: continue
            groups=[list(g) for _,g in groupby(c['o'],key=GROUP.get)]
            best=min(([r for g in p for r in g] for gs in permutations(groups) for p in product(*(permutations(g) for g in gs))),key=lambda q:cost(i,q,c['o']))
            if best!=c['o']: print('  ',' '.join(c['o']),'becomes',' '.join(best),'for',len(stops[i]),'stations'); c['o']=best; moved=True
        if not moved: break
    print('   lines covered by a marker they pass:',sum(past(i,c['o']) for i,c in enumerate(chains)))
if __name__=='__main__':
    PT=patterns()
    for p in('day','wknd','night'):
        ch,sq,_=build(p,PT); order(ch,sq); print(p,'chains',len(ch),'short<60m',sum(c['len']<60 for c in ch),'pts',sum(len(c['n']) for c in ch))
        if p=='day':
            for c in sorted(ch,key=lambda c:-c['len'])[:46]: print(round(c['len']),c['o'],[S[k]['stop_name'] for k,v in POS.items() if v in(c['n'][0],c['n'][-1])][:4])
