"""Guangzhou parcel planning. All times in seconds and all prices in CNY."""
import gzip
import json
import math
import random
from functools import lru_cache
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parent
with gzip.open(ROOT / "data/gz.json.gz", "rt") as stream:
    DATA = json.load(stream)
JOBS = DATA["jobs"]
from config import *
import csv, multiprocessing as mp
base=JOBS.copy()
def deadline(i):return URGENT if i and i%4==0 else SHIFT

def flight_distance(x,y,detour=True):
    r=RADIUS+BUFFER
    a,b=math.dist(x,CENTRE),math.dist(y,CENTRE)
    if min(a,b)<=r:return math.inf
    d=math.dist(x,y)
    theta=math.acos(max(-1,min(1,(a*a+b*b-d*d)/(2*a*b))))
    arc=theta-math.acos(r/a)-math.acos(r/b)
    if arc<=0:return d
    if not detour:return math.inf
    return math.sqrt(a*a-r*r)+math.sqrt(b*b-r*r)+arc*r

@lru_cache(None)
def roads(i,j):
    path=DATA['paths'][i][j];nodes=DATA['nodes']
    return sum(math.dist(nodes[a],nodes[b]) for a,b in zip(path,path[1:]))

class Planner:
    def __init__(self,order,batteries=BATTERIES,detour=True):
        ids=order['points']
        self.kg=order['kg']
        self.batteries=batteries
        self.payload=PAYLOAD;self.limit=LIMIT
        self.time=[[DATA['time'][i][j] for j in ids] for i in ids]
        self.road=[[roads(i,j) for j in ids] for i in ids]
        self.dist=[[flight_distance(base[i]['xy'],base[j]['xy'],detour) for j in ids] for i in ids]
        self.flight=[[x/SPEED for x in row] for row in self.dist]
        self.evaluate=lru_cache(16000)(self._evaluate)
    def _evaluate(self,sequence,air,show=False):
        if not sequence:return 0,()
        if len(sequence)>MAX_STOPS or sum(self.kg[x] for x in sequence)>CAPACITY:return math.inf,()
        r=(0,*sequence,0)
        labels=[[] for _ in r]; labels[0]=[(0,0,0,())]
        for i,a in enumerate(r[:-1]):
            if not labels[i]:continue
            b=r[i+1];g=self.time[a][b]+TRUCK_SERVICE*bool(b)
            arcs=[(i+1,g,deadline(b)-g,(a,b),0,g,0,self.road[a][b],0)]
            if air and any(q<self.batteries for t,c,q,_ in labels[i]):
                for k in range(i+1,len(r)-1):
                    d=r[k];out=self.flight[a][d]+AIR_SERVICE
                    if self.kg[d]>self.payload or out+HANDLING>self.limit:continue
                    path=[a];g=length=0;latest=deadline(d)-out
                    for j in range(i+1,len(r)):
                        if j==k:continue
                        b=r[j]
                        g+=self.time[path[-1]][b]+TRUCK_SERVICE*bool(b)
                        if g+HANDLING>self.limit:break
                        length+=self.road[path[-1]][b];path.append(b)
                        latest=min(latest,deadline(b)-g)
                        if j>k:
                            f=out+self.flight[d][b]
                            if f+HANDLING<=self.limit:
                                arcs.append((j,max(g,f),latest,tuple(path),d,g,f,length,self.dist[a][d]+self.dist[d][b]))
            for t,c,q,steps in labels[i]:
                for j,span,latest,path,d,g,f,road,fly in arcs:
                    nq=q+bool(d)
                    pre=(HANDLING+SWAP*bool(q)) if d else 0
                    nt=t+pre+span
                    if nq>self.batteries or t+pre>latest or nt>SHIFT:continue
                    nc=c+(pre+span)*HOURLY/3600+road*ROAD_RATE+fly*AIR_RATE+bool(d)*FLIGHT_FEE
                    L=labels[j]
                    if any(u<=nt and v<=nc and z<=nq for u,v,z,_ in L):continue
                    labels[j]=[(u,v,z,w) for u,v,z,w in L if not(nt<=u and nc<=v and nq<=z)]
                    labels[j].append((nt,nc,nq,steps+((path,d,g,f,pre+span),)))
        if show:return labels
        return min(((FIXED+c,ops) for t,c,q,ops in labels[-1]),default=(math.inf,()))
    def cost(self, routes, air):
        return sum(self.evaluate(route, air)[0] for route in routes)

    def insert(self, routes, point, air, noisy, rng):
        choices = []
        for idx, route in enumerate(routes):
            if len(route) >= MAX_STOPS or sum(self.kg[i] for i in route)+self.kg[point] > CAPACITY:
                continue
            row = (0,*route,0)
            for j,(a,b) in enumerate(zip(row,row[1:])):
                delta = self.time[a][point]+self.time[point][b]-self.time[a][b]
                choices.append((delta,idx,j))
        # Screen by road detour before evaluating the more expensive joint DP.
        options = [(self.evaluate((point,),air)[0],len(routes),(point,))]
        for _,idx,j in sorted(choices)[:5 if air else 12]:
            route = routes[idx]
            candidate = route[:j]+(point,)+route[j:]
            diff = self.evaluate(candidate,air)[0]-self.evaluate(route,air)[0]
            options.append((diff + (rng.uniform(-4,4) if noisy else 0),idx,candidate))
        delta,idx,chosen = min(options)
        if not math.isfinite(delta):
            raise ValueError(f'Order {point} cannot be scheduled')
        routes[idx:idx+1] = [chosen]

    def audit(self, routes, n, air):
        served = []
        fleet = []
        for seq in routes:
            cost, ops = self.evaluate(seq,air)
            clock = 0
            at = 0
            flights = 0
            verify = [];rd=fd=0
            for path,d,drive,fly,duration in ops:
                assert path[0] == at
                elapsed = 0
                if d:
                    swap=SWAP*bool(flights)
                    fd+=self.dist[at][d]+self.dist[d][path[-1]]
                    assert air and self.kg[d] <= self.payload
                    assert clock+swap+HANDLING+self.flight[at][d]+AIR_SERVICE <= deadline(d)+1e-6
                    check_air = self.flight[at][d]+AIR_SERVICE+self.flight[d][path[-1]]
                    assert abs(fly-check_air)<1e-6 and duration-swap<=self.limit+1e-6
                    verify.append(d)
                    flights += 1
                for a,b in zip(path,path[1:]):
                    rd+=self.road[a][b]
                    elapsed += self.time[a][b] + (TRUCK_SERVICE if b else 0)
                    if b:
                        assert clock+elapsed+(HANDLING+swap if d else 0)<=deadline(b)+1e-6
                        verify.append(b)
                assert abs(elapsed-drive)<1e-6
                assert abs(max(elapsed,fly)+(HANDLING+swap if d else 0)-duration)<1e-6
                clock += duration
                at = path[-1]
            kg = sum(self.kg[p] for p in verify)
            assert at==0 and clock<=SHIFT+1e-6 and kg<=CAPACITY and len(verify)<=MAX_STOPS
            assert sorted(verify)==sorted(seq) and abs(cost-(FIXED+clock*HOURLY/3600+flights*FLIGHT_FEE+rd*ROAD_RATE+fd*AIR_RATE))<1e-6
            served.extend(verify)
            assert flights<=self.batteries
            fleet.append(dict(road=rd,fly=fd,sequence=seq,ops=ops,kg=kg,cost=cost,time=clock,flights=flights))
        assert sorted(served)==list(range(1,n+1))
        return fleet


