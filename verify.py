from experiment import *
from itertools import permutations
def brute(p,route):
    if sum(p.kg[x] for x in route)>CAPACITY or len(route)>MAX_STOPS:return math.inf
    def go(a,rest,t,q,fee):
        if t>SHIFT:return math.inf
        if not rest:return FIXED+t*HOURLY/3600+fee
        b=rest[0]
        arrival=t+p.time[a][b]+TRUCK_SERVICE*bool(b)
        best=go(b,rest[1:],arrival,q,fee+ROAD_RATE*p.road[a][b]) if arrival<=deadline(b) else math.inf
        if q>=p.batteries:return best
        launch=t+SWAP*bool(q)+HANDLING
        for j,b in enumerate(rest):
            for k,d in enumerate(rest[:j]):
                if p.kg[d]>PAYLOAD:continue
                served=launch+p.flight[a][d]+AIR_SERVICE
                if served>deadline(d):continue
                truck=launch;cost=fee+FLIGHT_FEE+AIR_RATE*(p.dist[a][d]+p.dist[d][b]);last=a
                for u in rest[:k]+rest[k+1:j+1]:
                    truck+=p.time[last][u]+TRUCK_SERVICE*bool(u)
                    if truck>deadline(u):break
                    cost+=p.road[last][u]*ROAD_RATE;last=u
                else:
                    finish=max(truck,served+p.flight[d][b])
                    if finish-launch+HANDLING<=LIMIT:
                        best=min(best,go(b,rest[j+1:],finish,q+1,cost))
        return best
    return go(0,route+(0,),0,0,0)
if __name__=='__main__':
    assert flight_distance((10000,6800),(13000,6800))>3000
    assert math.isinf(flight_distance(CENTRE,(13000,6800)))
    o=dict(points=list(range(8)),kg=[x['kg'] for x in base[:8]])
    p=Planner(o);num=0;best={0:0}
    for mask in range(1,128):
        val=math.inf
        for seq in permutations([i+1 for i in range(7) if mask>>i&1]):
            a=brute(p,seq);b=p.evaluate(seq,True)[0]
            assert math.isclose(a,b,abs_tol=1e-7),(seq,a,b)
            num+=1;val=min(val,b)
        sub=(mask-1)&mask
        while sub:
            val=min(val,best[sub]+best[mask^sub]);sub=(sub-1)&mask
        best[mask]=val
    tiny=run(p,7,0,'IALNS',42,'calls',construct(p,7,True))[1][-1][1]
    assert tiny>=best[127]-1e-7
    print(num,best[127],tiny)
    example=None
    for o in ORDERS:
        p=Planner(o)
        for r in construct(p,len(o["kg"])-1,True)+construct(p,len(o["kg"])-1,False):
            labels=p._evaluate(r,True,True)
            for i,L in enumerate(labels):
                for t,c,q,ops in L:
                    for u,v,k,steps in L:
                        if q==k and t+0.1<u and c>v+.001:
                            ex=dict(case=o['case'],route=r,i=i,site=(0,*r,0)[i],a=[t,c,q,ops],b=[u,v,k,steps])
                            if example is None or c-v>example['a'][1]-example['b'][1]:example=ex
    print(str(example)[:330])
    (ROOT/'results/check.json').write_text(json.dumps(dict(permutations=num,exact=best[127],heuristic=tiny,example=example),indent=2))
