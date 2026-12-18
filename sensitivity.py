from experiment import *
def test(o):
    n=len(o['kg'])-1
    p=Planner(o)
    candidates=[construct(p,n,nn) for nn in (True,False)]
    start=min(candidates,key=lambda r:p.cost(r,True))
    out=[]
    for k,detour in [(0,True),(1,True),(2,True),(4,True),(6,True),(4,False)]:
        model=Planner(o,k,detour)
        init=start if math.isfinite(model.cost(start,True)) else construct(model,n,True)
        best,h,t,c,miss=run(model,n,o['case'],'IALNS',42,'calls',init)
        fleet=model.audit(best,n,True)
        out.append([o['case'],n,k,detour,h[-1][1],len(best),sum(x['flights'] for x in fleet),max(x['flights'] for x in fleet)])
        model.evaluate.cache_clear()
    return out
if __name__=='__main__':
    with open(ROOT/'results/sensitivity.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow('case n batteries detour cost trucks flights max_flights'.split())
        for o in ORDERS:
            if o['case']:w.writerows(test(o))
