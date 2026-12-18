from planner import *
def target(p,rs,rng,seen):
    # Test a high-detour parcel at alternative launch gaps on the same truck.
    candidates=[]
    for i,r in enumerate(rs):
        if len(r)<3:continue
        for j,d in enumerate(r):
            if p.kg[d]>p.payload or (r,d) in seen:continue
            a=r[j-1] if j else 0
            b=r[j+1] if j+1<len(r) else 0
            candidates.append((p.time[a][d]+p.time[d][b]-p.time[a][b],i,j,d))
    if not candidates:return
    _,i,j,d=max(candidates)
    r=rs[i];seen.add((r,d))
    rest=r[:j]+r[j+1:]
    options=[]
    for k,(a,b) in enumerate(zip((0,)+rest,rest+(0,))):
        if k==j:continue
        g=p.time[a][b]+TRUCK_SERVICE*bool(b)
        f=p.flight[a][d]+AIR_SERVICE+p.flight[d][b]
        if HANDLING+max(g,f)<=p.limit:options.append((max(0,f-g),f,k))
    val=p.evaluate(r,True)[0]
    for _,_,k in sorted(options)[:3]:
        alt=rest[:k]+(d,)+rest[k:]
        c=p.evaluate(alt,True)[0]
        if c<val:rs[i]=alt;val=c

def fast(p,rs,rng):
    # Only score routes affected by a move.
    for op in range(3):
        i=rng.randrange(len(rs));a=rs[i]
        if op==0:
            if len(a)<2:continue
            lo,hi=sorted(rng.sample(range(len(a)),2))
            x=a[:lo]+a[lo:hi+1][::-1]+a[hi+1:]
            if p.evaluate(x,True)[0]<p.evaluate(a,True)[0]:rs[i]=x
        else:
            u=rng.randrange(len(a))
            j=min(range(len(rs)),key=lambda h:min(p.time[a[u]][x] for x in rs[h]) if h!=i else math.inf)
            if i==j:continue
            b=rs[j];w=rng.randrange(len(b))
            if op==1:
                x=a[:u]+a[u+1:]
                if rng.random()<.5:w+=1
                y=b[:w]+(a[u],)+b[w:]
            else:
                x=a[:u]+(b[w],)+a[u+1:]
                y=b[:w]+(a[u],)+b[w+1:]
            if p.cost([x,y],True)<p.cost([a,b],True):
                rs[i],rs[j]=x,y
                if not x:rs.pop(i)
def local(p,routes,rng):
    # Sample one move per neighborhood, accept only feasible improvements.
    for op in range(3):
        i=rng.randrange(len(routes))
        a=routes[i]
        trial=routes.copy()
        if op==0:
            if len(a)<2:continue
            lo,hi=sorted(rng.sample(range(len(a)),2))
            trial[i]=a[:lo]+a[lo:hi+1][::-1]+a[hi+1:]
        else:
            u=rng.randrange(len(a))
            j=min(range(len(routes)),key=lambda h:min(p.time[a[u]][x] for x in routes[h]) if h!=i else math.inf)
            if i==j:continue
            b=routes[j]
            v=rng.randrange(len(b))
            if op==1:
                trial[i]=a[:u]+a[u+1:]
                if rng.random()<.5:v+=1
                trial[j]=b[:v]+(a[u],)+b[v:]
            else:
                trial[i]=a[:u]+(b[v],)+a[u+1:]
                trial[j]=b[:v]+(a[u],)+b[v+1:]
        if p.cost(trial,True)<p.cost(routes,True):routes[:]=[r for r in trial if r]

