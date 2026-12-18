"""Run from repository root. Rebuild portfolio figures from the bundled data."""
from planner import DATA, Planner, ROOT, base
import json
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

out = ROOT
out.mkdir(exist_ok=True)
orders = map(json.loads, (ROOT/'data/orders.jsonl').read_text().splitlines())
order = next(o for o in orders if o['case']==15000)
ids = order['points']
cost, steps = Planner(order).evaluate((2,4,1), True)
blue, orange, ink = '#006d77', '#cf510c', '#102c42'
plt.rcParams.update({'text.color':ink, 'axes.spines.top':False,'axes.spines.right':False})
fig, ax = plt.subplots(figsize=(11,5))
nodes = DATA['nodes']
ax.add_collection(LineCollection([(nodes[a],nodes[b]) for a,b in DATA['edges']],colors='#dce4eb',linewidths=.55))
for path,d,*_ in steps:
    for a,b in zip(path,path[1:]):
        ax.plot(*zip(*(nodes[i] for i in DATA['paths'][ids[a]][ids[b]])),color=blue,lw=2.4)
    if d:
        ax.plot(*zip(*(base[ids[i]]['xy'] for i in (path[0],d,path[-1]))),'--',color=orange,lw=2.4)
for i,label in [(0,'Depot'),(2,'2  Launch'),(4,'4  Drone delivery'),(1,'1  Rendezvous')]:
    x,y = base[ids[i]]['xy']
    c = orange if i==4 else blue
    ax.scatter(x,y,s=85,c=c,edgecolors='white',zorder=4)
    ax.annotate(label,(x,y),xytext=(10,6),textcoords='offset points',color=c,weight='bold',bbox=dict(fc='white',ec='none',alpha=.92))
ax.set(xlim=(1700,10000),ylim=(5100,9150),aspect='equal')
ax.axis('off')
ax.set_title('Guangzhou    /    Truck + drone dispatch    •    Case 15000, three-order subset',loc='left',weight='bold')
fig.text(.14,.065,'Solid: truck     /     Dashed: drone                                    Road network © OpenStreetMap contributors',fontsize=9)
fig.savefig(out/'route.png',dpi=155,bbox_inches='tight')
s = pd.read_csv(ROOT/'results/summary.csv')
fig,(a,b)=plt.subplots(1,2,figsize=(11,3.8),layout='constrained')
for m,c in [('GA','#8899aa'),('SA','#9c79a4'),('ALNS',orange),('IALNS',blue)]:
    v=s[(s.method==m)&(s.budget!='calls')]
    a.plot(v.budget.astype(float),v.cost,'o-',label=m,color=c)
a.legend(frameon=False,ncol=2)
a.set(xlabel='CPU seconds',ylabel='Mean simulated cost (CNY)',title='27 cases   /   seed 42')
v=s[(s.budget=='calls')&s.method.isin(['GA','SA','ALNS','Base','IE'])]
b.barh(v.method,v.gain,color=blue)
for i,x in enumerate(v.gain): b.text(x+.09,i,f'{x:.2f}%',va='center')
b.set(xlim=(0,6.2),xlabel='Mean paired cost reduction (%)',title='IALNS vs. baseline   /   3,000 requests')
fig.savefig(out/'bench.png',dpi=150)
