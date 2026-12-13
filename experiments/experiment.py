"""PRISM-Sim v2: synthetic stress tests; no clinical/cryptographic/DP guarantee."""
from pathlib import Path
from dataclasses import dataclass,asdict
from functools import lru_cache
import numpy as np
import csv,json,time,hashlib,platform,sys
from scipy.stats import t as student_t
ROOT=Path(__file__).resolve().parent
@dataclass(frozen=True)
class Config:
 seed:int=0
 method:str='PRISM-v2'
 scenario:str='combined'
 attack:str='fixed'
 quorum:int=4
 heterogeneity:float=1.
 dim:int=12
 budget:str='rounds'
 limit:float=25
 max_attempts:int=300

METHODS={
 'FedAvg':(False,False,False,1,False),
 'ClippedMean':(True,False,False,1,False),
 'PRISM-v1':(True,True,True,4,True),
 'PRISM-v2':(True,True,True,4,False),
 'Clip-only':(True,False,False,1,False),
 'Screen-only':(False,False,True,1,False),
 'Quant-only':(False,True,False,1,False),
 'DynamicQuant-only':(False,True,False,1,False),
 'Quorum-only':(False,False,False,4,False),
 'No-clip':(False,True,True,4,False),
 'No-screen':(True,True,False,4,False),
 'No-quant':(True,False,True,4,False),
 'No-quorum':(True,True,True,1,False)
}
def sigmoid(z):return 1/(1+np.exp(-np.clip(z,-30,30)))
def clip(v,bound=.2):return v*min(1.,bound/max(np.linalg.norm(v),1e-12))
def prepare(v,clipping,quant,bound=.2):
 if clipping:v=clip(v,bound)
 if quant:v=np.rint(np.clip(v,-.2,.2)/.2*32767)/32767*.2
 return v
def dynamic_quantize(v):
 # One float64 scale per vector; no L2 clipping or fixed-range saturation.
 scale=float(np.max(np.abs(v)))
 if scale==0:return np.zeros_like(v)
 return np.rint(v/scale*32767)/32767*scale

def detection_metrics(tp,fp,fn,tn):
 return dict(precision=tp/(tp+fp) if tp+fp else float('nan'),
  recall=tp/(tp+fn) if tp+fn else float('nan'),
  fpr=fp/(fp+tn) if fp+tn else float('nan'),
  fnr=fn/(tp+fn) if tp+fn else float('nan'))

def screen(vectors,enabled=True,legacy=False,mad=1.5):
 """Indices retained. v2 never restores a rejected vector."""
 n=len(vectors)
 if not enabled:return np.arange(n)
 if n<4:return np.arange(n)  # screening unavailable; caller aborts in v2
 arr=np.array(vectors);center=np.median(arr,axis=0)
 d=np.linalg.norm(arr-center,axis=1);md=np.median(d)
 keep=np.flatnonzero(d<=md+mad*np.median(np.abs(d-md))+1e-8)
 if legacy and len(keep)<3:return np.arange(n)
 return keep

@lru_cache(maxsize=128)
def make(seed,dim=12,heterogeneity=1.,records=400):
 rng=np.random.default_rng(10000+seed);truth=rng.normal(size=dim);truth/=np.linalg.norm(truth)
 sites=[];testsites=[]
 for h in range(8):
  x=rng.normal(loc=(h-3.5)*.115*heterogeneity,size=(records,dim))
  y=rng.binomial(1,sigmoid(x@truth*1.8+(h%3-1)*.36*heterogeneity))
  sites.append((x[:int(.8*records)],y[:int(.8*records)]));testsites.append((x[int(.8*records):],y[int(.8*records):]))
 xv=rng.normal(size=(2400,dim));yv=rng.binomial(1,sigmoid(xv@truth*1.8))
 return sites,xv,yv,testsites

def local_delta(w,x,y,rate=.23):
 v=w.copy()
 for _ in range(2):v-=rate*(x.T@(sigmoid(x@v)-y)/len(y)+.002*v)
 return v-w
def metrics(y,p):
 order=np.argsort(p,kind='mergesort');ranks=np.empty(len(y),float);ranks[order]=np.arange(1,len(y)+1)
 # Average ranks for ties, including an untrained constant prediction.
 _,inv,count=np.unique(p,return_inverse=True,return_counts=True)
 rank_sum=np.bincount(inv,weights=ranks);ranks=rank_sum[inv]/count[inv]
 n1=int(y.sum());n0=len(y)-n1
 auroc=float((ranks[y==1].sum()-n1*(n1+1)/2)/(n1*n0)) if n1*n0 else float('nan')
 # AP groups identical score thresholds; no arbitrary tie-order advantage.
 idx=np.argsort(-p,kind='mergesort');yy=y[idx];pp=p[idx]
 ends=np.r_[np.flatnonzero(np.diff(pp)!=0),len(p)-1]
 tp=np.cumsum(yy)[ends];precision=tp/(ends+1);recall=tp/max(n1,1)
 ap=float(np.sum(precision*np.diff(np.r_[0,recall])))
 loss=float(-np.mean(y*np.log(np.clip(p,1e-9,1))+(1-y)*np.log(np.clip(1-p,1e-9,1))))
 brier=float(np.mean((y-p)**2));bins=np.minimum((p*10).astype(int),9)
 ece=sum(np.mean(bins==b)*abs(float(y[bins==b].mean()-p[bins==b].mean())) for b in range(10) if np.any(bins==b))
 sens=float(np.mean(p[y==1]>=.5)) if n1 else float('nan')
 spec=float(np.mean(p[y==0]<.5)) if n0 else float('nan')
 return dict(auroc=auroc,auprc=ap,logloss=loss,brier=brier,ece=float(ece),sensitivity=sens,specificity=spec)

def run(c, *, mad=1.5, records=400, faulty=2, rate=.23, bound=.2, checkpoint=None):
 if not 0<=faulty<=8 or records<10 or min(rate,bound)<=0 or mad<0:raise ValueError("invalid sweep")
 roster=range(faulty)
 started=time.perf_counter()
 clipping,quant,screening,q,legacy=METHODS[c.method]
 if c.method=='PRISM-v2':q=c.quorum
 sites,xv,yv,testsites=make(c.seed,c.dim,c.heterogeneity,records)
 rng=np.random.default_rng(c.seed*1009+47)
 # Full per-round/per-site draws maintain pairing across all algorithms.
 outage=rng.random((c.max_attempts,8));links=rng.random((c.max_attempts,8))
 burst=rng.random(c.max_attempts)
 w=np.zeros(c.dim);attempts=commits=totalbytes=accepted_updates=0;seconds=0.
 received_bad=received_good=reject_bad=reject_good=committed_bad=0
 for t in range(c.max_attempts):
  if c.budget=='rounds' and attempts>=c.limit:break
  if c.budget=='commits' and commits>=c.limit:break
  stress=c.scenario in ('combined','correlated')
  active=np.ones(8,bool)
  if stress:active=outage[t]>=.25
  if c.scenario=='correlated' and burst[t]<.25:active[:4]=False
  bw=(.14 if stress else 1.8)*(.7+.6*links[t])
  size=c.dim*(2 if quant else 8)+(8 if c.method=='DynamicQuant-only' else 0);latency=.09+size*8/(bw*1e6)
  if stress:latency=latency+np.where(bw<.12,.12,0)
  cost=int(active.sum())*(size+64)
  # Parallel local computation/upload; fixed 10 ms local compute is a model input.
  duration=.01+(min(.18,float(latency[active].max())) if active.any() else .18)
  if c.budget=='bytes' and totalbytes+cost>c.limit:break
  if c.budget=='time' and seconds+duration>c.limit:break
  attempts+=1;seconds+=duration;totalbytes+=cost
  ids=np.flatnonzero(active & (latency<=.18))
  legit={h:local_delta(w,*sites[h],rate) for h in ids}
  updates=[]
  do_attack=c.scenario!='nominal' and c.attack!='none'
  for h in ids:
   delta=legit[h].copy()
   if do_attack and h in roster:
    if c.attack=='fixed':delta=-4*delta+np.ones(c.dim)*.32
    elif c.attack=='signflip':delta=-4*delta
    elif c.attack=='replacement':
     target=np.zeros(c.dim);target[:2]=2.;delta=8*(target-w)
    elif c.attack=='backdoor':
     x,y=sites[h];x=x.copy();y=y.copy();n=int(.3*len(y));x[:n,:2]=5.;y[:n]=1
     delta=4*local_delta(w,x,y,rate)
   updates.append(dynamic_quantize(delta) if c.method=='DynamicQuant-only' else prepare(delta,clipping,quant,bound))
  if do_attack and c.attack=='adaptive' and any(h in roster for h in ids):
   # Omniscient same-round update attacker. No holdout labels are used.
   good=[updates[j] for j,h in enumerate(ids) if h not in roster]
   if good:
    g=np.mean([legit[h] for h in ids if h not in roster],axis=0)
    center=np.median(np.array(good),axis=0)
    direction=-g/max(np.linalg.norm(g),1e-12)
    best=None;bestscore=-np.inf
    for scale in np.linspace(0,.2,17):
     candidate=prepare(center+scale*direction,clipping,quant,bound)
     trial=[candidate if h in roster else v for h,v in zip(ids,updates)]
     keep=screen(trial,screening,legacy,mad)
     if len(keep)<q:continue
     value=-float(np.dot(np.mean(np.array(trial)[keep],axis=0),g))
     if value>bestscore:bestscore=value;best=candidate
    if best is not None:updates=[best if h in roster else v for h,v in zip(ids,updates)]
  bad=np.array([do_attack and h in roster for h in ids],bool)
  received_bad+=int(bad.sum());received_good+=int((~bad).sum())
  keep=screen(updates,screening,legacy,mad)
  rejected=np.ones(len(ids),bool);rejected[keep]=False
  reject_bad+=int((bad & rejected).sum());reject_good+=int((~bad & rejected).sum())
  if len(keep)<q or (screening and not legacy and len(updates)<4):continue
  next_w=w+np.mean(np.array(updates)[keep],axis=0)
  if checkpoint:
   next_w=checkpoint(t,w,ids[keep],np.array(updates)[keep],next_w,q)
  w=next_w;commits+=1
  committed_bad+=int(bad[keep].sum());accepted_updates+=len(keep)
 out={**asdict(c),**metrics(yv,sigmoid(xv@w))}
 group=[metrics(y,sigmoid(x@w)) for x,y in testsites]
 for site,values in enumerate(group):
  for key,value in values.items():out[f'site{site}_{key}']=value
 pooled=metrics(np.concatenate([y for x,y in testsites]),sigmoid(np.concatenate([x for x,y in testsites])@w))
 out.update({'pooled_'+key:value for key,value in pooled.items()})
 out.update(detection_metrics(reject_bad,reject_good,received_bad-reject_bad,received_good-reject_good))
 out.update(accepted_updates=accepted_updates,updates_per_commit=accepted_updates/commits if commits else float('nan'),actual_quorum=q)
 aucs=[z['auroc'] for z in group];sens=[z['sensitivity'] for z in group]
 trigger=xv[yv==0].copy();trigger[:,:2]=5
 out.update(attempts=attempts,commits=commits,bytes_sent=totalbytes,modeled_seconds=seconds,
  completion=commits/max(attempts,1),budget_reached=(commits>=c.limit if c.budget=='commits' else True),
  bad_received=received_bad,good_received=received_good,bad_rejected=reject_bad,good_rejected=reject_good,
  bad_committed=committed_bad,attack_detection=reject_bad/received_bad if received_bad else float('nan'),
  honest_rejection=reject_good/received_good if received_good else float('nan'),
  site_auroc_min=float(np.nanmin(aucs)),site_auroc_gap=float(np.nanmax(aucs)-np.nanmin(aucs)),
  site_sensitivity_gap=float(np.nanmax(sens)-np.nanmin(sens)),
  trigger_asr=float(np.mean(sigmoid(trigger@w)>=.5)),cpu_seconds=time.perf_counter()-started)
 return out

def matrix():
 jobs=[]
 def add(suite,**kwargs):
  for seed in range(20):jobs.append((suite,Config(seed=seed,**kwargs)))
 for scenario in ['nominal','poison','combined']:
  for method in ['FedAvg','ClippedMean','PRISM-v1','PRISM-v2']:add('core',method=method,scenario=scenario)
 for method in ['Clip-only','Screen-only','Quant-only','DynamicQuant-only','Quorum-only','No-clip','No-screen','No-quant','No-quorum']:
  add('ablation',method=method)
 for method in ['FedAvg','ClippedMean','PRISM-v2']:add('clean-control',method=method,attack='none')
 for attack in ['signflip','replacement','adaptive','backdoor']:
  for method in ['FedAvg','ClippedMean','PRISM-v2']:add('attacks',method=method,attack=attack)
 for q in range(3,9):add('quorum',quorum=q)
 for h in [0.,2.,4.]:
  for method in ['FedAvg','ClippedMean','PRISM-v2']:add('shift',heterogeneity=h,method=method)
 for method in ['FedAvg','ClippedMean','PRISM-v2']:add('dimension',method=method,dim=48)
 for method in ['FedAvg','ClippedMean','PRISM-v2']:add('correlated',method=method,scenario='correlated')
 for budget,limit in [('commits',10),('bytes',13248),('time',4.75)]:
  for method in ['FedAvg','ClippedMean','PRISM-v2']:add('budget',method=method,budget=budget,limit=limit)
 return jobs
def main():
 jobs=matrix();rows=[];start=time.perf_counter()
 for i,(suite,c) in enumerate(jobs):
  rows.append({'suite':suite,**run(c)})
  if (i+1)%100==0:print(f'{i+1}/{len(jobs)} {time.perf_counter()-start:.1f}s',flush=True)
 with (ROOT/'results_v4.csv').open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
 groups={}
 for r in rows:
  key=tuple((k,r[k]) for k in ['suite','method','scenario','attack','quorum','heterogeneity','dim','budget','limit'])
  groups.setdefault(key,[]).append(r)
 summary=[]
 for key,rr in groups.items():
  v=dict(key);v['n']=len(rr)
  for k in ['auroc','auprc','logloss','brier','ece','sensitivity','specificity','commits','attempts','bytes_sent','modeled_seconds','completion','attack_detection','honest_rejection','site_auroc_min','site_auroc_gap','site_sensitivity_gap','trigger_asr','cpu_seconds','precision','recall','fpr','fnr','accepted_updates','updates_per_commit','pooled_auroc','pooled_auprc','pooled_brier']:
   vals=np.array([r[k] for r in rr]);valid=vals[np.isfinite(vals)]
   v[k+'_mean']=float(valid.mean()) if len(valid) else None
   v[k+'_sd']=float(valid.std(ddof=1)) if len(valid)>1 else None
   v[k+'_n']=len(valid)
   if len(valid)>1:
    half=float(student_t.ppf(.975,len(valid)-1)*valid.std(ddof=1)/np.sqrt(len(valid)))
    v[k+'_ci95']=[float(valid.mean()-half),float(valid.mean()+half)]
    if k in ['completion','attack_detection','honest_rejection','precision','recall','fpr','fnr']:
     rngci=np.random.default_rng(20261104)
     boot=rngci.choice(valid,size=(10000,len(valid)),replace=True).mean(axis=1)
     v[k+'_ci95']=[float(x) for x in np.quantile(boot,[.025,.975])]
   else:v[k+'_ci95']=None
  v['target_successes']=sum(r['budget_reached'] for r in rr)
  summary.append(v)
 site_rows=[]
 for row in rows:
  for site in range(8):
   item={k:row[k] for k in ['suite','seed','method','scenario','attack','quorum','heterogeneity','dim','budget','limit']}
   item['site']=site
   for metric in ['auroc','auprc','logloss','brier','ece','sensitivity','specificity']:item[metric]=row[f'site{site}_{metric}']
   site_rows.append(item)
 with (ROOT/'site_metrics_v4.csv').open('w',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(site_rows[0]));wr.writeheader();wr.writerows(site_rows)
 (ROOT/'summary_v4.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
 (ROOT/'environment_v4.json').write_text(json.dumps({'python':sys.version,'numpy':np.__version__,'platform':platform.platform(),'runs':len(rows),'seed_range':[0,19],'elapsed_seconds':time.perf_counter()-start,'note':'CPU runtime measured locally; communication/time are analytical emulation.'},indent=2))
 print('Complete',len(rows),time.perf_counter()-start,flush=True)
if __name__=='__main__':main()
