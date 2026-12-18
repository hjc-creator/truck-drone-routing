from solver import *
ORDERS=sorted(map(json.loads,open(ROOT/'data/orders.jsonl')),key=lambda x:x['case'])
HEADER='case kind n method seed budget cost trucks flights last_min road_km air_km cpu calls misses routes'.split()
def record(p,o,m,s,b,v):
    r,h,t,c,miss=v
    n=len(o['kg'])-1
    for j in CHECKPOINTS if b=='time' else [b]:
        _,value,r,_,_=next(x for x in reversed(h) if b!='time' or x[0]*TIME_BUDGET<=j)
        f=p.audit(r,n,True)
        assert abs(value-sum(x['cost'] for x in f))<1e-6
        yield [o['case'],o['kind'],n,m,s,j,value,len(f),sum(x['flights'] for x in f),max(x['time'] for x in f)/60,sum(x['road'] for x in f)/1000,sum(x['fly'] for x in f)/1000,*([t,c,miss] if b!='time' or j==TIME_BUDGET else ['']*3),json.dumps(r)]
def do(o):
    n=len(o['kg'])-1;p=Planner(o);rows=[]
    def solve(m,s,b,r=None):
        v=run(p,n,o['case'],m,s,b,r)
        rows.extend(record(p,o,m,s,b,v))
        return v[0]
    start=min([solve(m,0,'once') for m in ('NN','Greedy')],key=lambda x:p.cost(x,True))
    for m in ['ALNS','IALNS','GA','SA','Base','IE']:
        for seed in SEEDS:solve(m,seed,'calls',start)
        solve(m,42,'time',start)
    p.evaluate.cache_clear()
    return rows
if __name__=='__main__':
    with mp.Pool(7) as pool,open(ROOT/'results/runs.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(HEADER)
        for rows in pool.imap_unordered(do,ORDERS):w.writerows(rows);f.flush()
