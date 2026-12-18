from experiment import *
import pandas as pd,numpy as np
from scipy.stats import wilcoxon
D=ROOT/'results'
raw=pd.read_csv(D/'runs.csv')
assert len(raw)==1400 and not raw.duplicated(['case','seed','budget','method']).any()
assert (raw[raw.budget=='calls'].calls==EVAL_BUDGET).all()
data=raw[raw.n>7]
out=[];curves=[]
names=['NN','Greedy','GA','SA','ALNS','Base','IE','IALNS']
for b in ['calls']+[str(i) for i in CHECKPOINTS]:
    g=data[data.budget.isin(['once',b])]
    C=g.groupby(['case','method']).cost.mean().unstack()
    assert C.shape==(27,8) and not C.isna().any().any()
    for m in names:
        diff=C[m]-C.IALNS;delta=100*diff/C[m]
        a=g[g.method==m]
        pr=wilcoxon(diff.round(8),method='approx').pvalue if any(abs(diff)>1e-7) else 1
        out.append(dict(budget=b,method=m,cost=C[m].mean(),gain=delta.mean(),wins=sum(diff>1e-7),ties=sum(abs(diff)<1e-7),p=pr,sd=a.groupby('case').cost.std().mean(),best=a.groupby('case').cost.min().mean(),cpu=a.cpu.mean(),calls=a.calls.mean(),misses=a.misses.mean(),trucks=a.trucks.mean(),flights=a.flights.mean()))
    for k in ['mixed','cluster','heavy',50,100,150]:
        sel=g.loc[(g.kind==k)|(g.n==k),'case'].unique()
        curves.append([b,k,100*(1-C.IALNS.loc[sel]/C.ALNS.loc[sel]).mean()])
s=pd.DataFrame(out);s['adjusted']=1.
ix=s[s.method!='IALNS'].sort_values('p').index
s.loc[ix,'adjusted']=np.minimum(1,np.maximum.accumulate(s.loc[ix,'p'].values*np.arange(len(ix),0,-1)))
s.to_csv(D/'summary.csv',index=False)
pd.DataFrame(curves,columns=['budget','group','gain']).to_csv(D/'groups.csv',index=False)
print(s[(s.method=='ALNS')|(s.budget=='5')|(s.budget=='calls')][['budget','method','cost','gain','wins','adjusted']].round(4).to_string(index=False))
a=pd.read_csv(D/'sensitivity.csv')
assert len(a)==162 and (a.max_flights<=a.batteries).all()
sens=a.groupby(['batteries','detour']).mean(numeric_only=True).reset_index()
print(sens)
x=json.load(open(D/'check.json'))['example']
o=next(o for o in ORDERS if o['case']==x['case'])
model=Planner(o)
def demo(key):
 t,c,q,ops=x[key]
 rd=sum(model.road[a][b] for path,*_ in ops for a,b in zip(path,path[1:]))/1000
 fd=sum(model.dist[path[0]][d]+model.dist[d][path[-1]] for path,d,*_ in ops if d)/1000
 assert abs(c-(t*HOURLY/3600+FLIGHT_FEE*q+ROAD_RATE*rd*1000+AIR_RATE*fd*1000))<1e-5
 return [key.upper(),str(next(d for path,d,*_ in ops if d)),f'{rd:.3f}',f'{fd:.3f}',f'{t:.2f}',f'{c:.3f}']
def table(h,rows):
 return '<div><table><thead><tr>'+''.join('<th>'+i+'</th>' for i in h.split())+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in r)+'</tr>' for r in rows)+'</tbody></table></div>'
def results(b):
 return table('方法 平均元 平均车数 平均架次 相对降幅 胜/平/负 校正p',[[r.method+'-DP',f'{r.cost:.2f}',f'{r.trucks:.2f}',f'{r.flights:.2f}',*([f'{r.gain:+.2f}%',f'{r.wins}/{r.ties}/{27-r.wins-r.ties}',f'{r.adjusted:.4f}'] if r.method!='IALNS' else ['—']*3)] for r in s[s.budget==b].itertuples()])
html=(ROOT/'template.txt').read_text(encoding='utf8')
for key,val in [('DEMO',table('标签 飞行客户 车程km 航程km 时间秒 变动费元',[demo(i) for i in 'ab'])),('CALLS',results('calls')),('TIME',results('5')),('CURVE',table('秒 ALNS成本 IALNS成本 降幅 胜出组数 校正p',[[b,f'{r.cost:.2f}',f'{s[(s.budget==b)&(s.method=="IALNS")].cost.iloc[0]:.2f}',f'{r.gain:+.2f}%',r.wins,f'{r.adjusted:.4f}'] for b in map(str,CHECKPOINTS) for r in s[(s.method=='ALNS')&(s.budget==b)].itertuples()])),('SENS',table('每车满电池 绕行 平均成本 平均出动架次',[[r.batteries,'允许' if r.detour else '禁止',f'{r.cost:.2f}',f'{r.flights:.2f}'] for r in sens.itertuples()]))]:
 html=html.replace('@@'+key,val)
(ROOT/'车机协同配送_模型与实验.html').write_text(html,encoding='utf8')
