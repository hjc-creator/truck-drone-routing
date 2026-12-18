from planner import *
from time import process_time as clock
from collections import Counter
from moves import fast,target,local
class Stop(Exception):pass

def construct(p,n,nn):
    rng=random.Random(0)
    if not nn:
        routes=[]
        for d in sorted(range(1,n+1),key=lambda i:(deadline(i),-p.kg[i])):
            p.insert(routes,d,True,False,rng)
        return routes
    left=set(range(1,n+1));routes=[]
    while left:
        r=()
        while left and len(r)<MAX_STOPS:
            a=r[-1] if r else 0
            d=next((d for d in sorted(left,key=lambda d:p.time[a][d]) if math.isfinite(p.evaluate(r+(d,),True)[0])),None)
            if d is None:break
            r+=d,
            left.remove(d)
        assert r
        routes.append(r)
    return routes

def mutate(rs,rng):
    z=list(map(list,rs))
    a,b=rng.choice(z),rng.choice(z)
    i=rng.randrange(len(a));j=rng.randrange(len(b))
    k=rng.randrange(3)
    if k==0:b.insert(j,a.pop(i))
    elif k==1:a[i],b[j]=b[j],a[i]
    else:
        l,h=sorted([i,rng.randrange(len(a))]);a[l:h+1]=reversed(a[l:h+1])
    return [tuple(r) for r in z if r]

def run(p,n,key,m,seed,budget,start):
    rng=random.Random(seed)
    raw=p.evaluate;raw.cache_clear()
    calls=0;iters=0;history=[];cnt=Counter()
    def progress():return calls/EVAL_BUDGET if budget=='calls' else (clock()-t)/TIME_BUDGET
    def meter(*args):
        nonlocal calls
        if budget!='once' and progress()>=1:raise Stop
        calls+=1
        return raw(*args)
    p.evaluate=meter
    seen=set();ops=['rand','near','route']
    weights={(o,j):1 for o in ops for j in (['plain','noise'] if m=='ALNS' else ['plain'])}
    t=clock()
    best=cur=construct(p,n,m=='NN') if budget=='once' else start
    bc=cost=p.cost(best,True);pool=[(cost,best)]
    history.append((0,bc,best, calls,raw.cache_info().misses))
    try:
        while budget!='once':
            frac=progress()
            if frac>=1:break
            if m=='GA':
                def select():return min(rng.sample(pool,min(3,len(pool))),key=lambda x:x[0])[1]
                trial=select()
                if len(pool)>=4 and rng.random()<.75:
                    donor=rng.choice(select())
                    chosen=set(donor)
                    trial=[tuple(x for x in r if x not in chosen) for r in trial]
                    trial=[r for r in trial if r]+[donor]
                trial=mutate(trial,rng)
            elif m=='SA':trial=mutate(cur,rng)
            else:
                op,j=rng.choices(list(weights),list(weights.values()))[0]
                cnt[op]+=1;cnt[j]+=1
                q=min(n,rng.randint(3,8));points=[x for r in cur for x in r]
                if op=='rand':rm=rng.sample(points,q)
                elif op=='route':rm=list(rng.choice(cur))
                elif op=='near':
                    x=rng.choice(points);rm=sorted(points,key=lambda d:p.flight[x][d])[:q]

                drop=set(rm)
                trial=[tuple(x for x in r if x not in drop) for r in cur]
                trial=[r for r in trial if r]
                if not math.isfinite(p.cost(trial,True)):continue
                if j=='noise':rng.shuffle(rm)
                else:rm.sort(key=lambda d:(deadline(d),-p.kg[d]))
                for d in rm:
                    p.insert(trial,d,True,j=='noise',rng)
                if m in ('IALNS','IE'):

                    fast(p,trial,rng)
                    if m=='IALNS':target(p,trial,rng,seen)
                elif m!='ALNS':local(p,trial,rng)
            val=p.cost(trial,True)
            if progress()>1:break
            iters+=1;reward=.3
            if m=='GA':
                if math.isfinite(val) and all(x[1]!=trial for x in pool):
                    pool.append((val,trial));pool.sort(key=lambda x:x[0]);pool=pool[:12]
            elif val<cost or rng.random()<math.exp((cost-val)/(12*.025**frac)):
                reward=3 if val<cost else 1
                cur,cost=trial,val
            if val<bc:
                best,bc=trial,val;reward=7
                history.append((min(1,progress()),bc,best,calls,raw.cache_info().misses))
            if m not in ('GA','SA'):weights[op,j]=.85*weights[op,j]+.15*reward
    except Stop:pass
    elapsed=clock()-t;p.evaluate=raw
    if budget=='calls':assert calls==EVAL_BUDGET
    return best,history,elapsed,calls,raw.cache_info().misses
