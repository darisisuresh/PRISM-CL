"""Reproducible synthetic cross-silo logistic-learning systems experiment.
No patient records, formal DP guarantee, cryptographic secure aggregation, or hospital deployment.
"""
import numpy as np, csv, json, hashlib
from pathlib import Path
OUT=Path(__file__).resolve().parent
N=8; D=12; ROUNDS=25; SEEDS=list(range(20)); METHODS=('FedAvg','ClippedMean','PRISM-Sim'); SCENARIOS=('nominal','attack','attack_outage_lowbw')
def sigmoid(x):return 1/(1+np.exp(-np.clip(x,-30,30)))
def auc(y,s):
 order=np.argsort(s,kind='mergesort'); ranks=np.empty(len(y),float); ranks[order]=np.arange(1,len(y)+1)
 n1=int(y.sum());n0=len(y)-n1
 return float((ranks[y==1].sum()-n1*(n1+1)/2)/(n1*n0)) if n1*n0 else float('nan')
def make(seed):
 rng=np.random.default_rng(10000+seed);truth=rng.normal(size=D);truth/=np.linalg.norm(truth)
 sites=[]
 for h in range(N):
  x=rng.normal(loc=(h-3.5)*0.115,size=(400,D)); p=sigmoid(x@truth*1.8+(h%3-1)*.36);y=rng.binomial(1,p)
  sites.append((x[:320],y[:320]));
 xv=rng.normal(size=(2400,D));yv=rng.binomial(1,sigmoid(xv@truth*1.8))
 return sites,xv,yv

def run(seed,method,scenario):
 sites,xv,yv=make(seed);rng=np.random.default_rng(seed*1009+47)
 w=np.zeros(D);spent=0.; bytes_total=0;failed=0;accepted_rounds=0; accepted_updates=0; attacked_updates=0
 # Capped vector norm and fixed simulated single-wire payload sizes; no measured network sockets
 for r in range(ROUNDS):
  updates=[];weights=[]; links=[]
  for h,(x,y) in enumerate(sites):
   is_outage=(scenario=='attack_outage_lowbw' and rng.random()<.25)
   if is_outage:continue
   # local full-batch logistic gradient, two gradient steps
   local=w.copy()
   for _ in range(2): local-=.23*(x.T@(sigmoid(x@local)-y)/len(y)+.002*local)
   delta=local-w
   if scenario!='nominal' and h in (0,1):
    delta=-4*delta+np.ones(D)*.32 # deterministic, known attacker for synthetic trial
    attacked_updates+=1
   bw=(0.14 if scenario=='attack_outage_lowbw' else 1.8)*(0.7+0.6*rng.random()) # Mbps
   # fixed 90 ms RTT, each client consumes a transmission deadline of 180 ms
   size= D*8 if method!='PRISM-Sim' else D*2
   latency=.09+size*8/(bw*1e6)
   if scenario=='attack_outage_lowbw' and bw<.12:latency+=.12
   bytes_total+=size+64 # simplistic fixed metadata accounting; not actual physical packets
   if latency>.18:continue
   if method!='FedAvg':
    norm=np.linalg.norm(delta);delta=delta*min(1.,.20/max(norm,1e-12))
   if method=='PRISM-Sim':
    # 16-bit signed quantization after clipping, no cryptographic hiding or DP noise
    delta=np.rint(np.clip(delta,-.20,.20)/.20*32767)/32767*.20
   updates.append(delta); weights.append(len(y)); links.append(bw)
  # simulated robust filter only for PRISM-Sim (coordinate-wise centered distance)
  if method=='PRISM-Sim' and len(updates)>=4:
   arr=np.stack(updates);center=np.median(arr,axis=0);distance=np.linalg.norm(arr-center,axis=1)
   threshold=np.median(distance)+1.5*np.median(np.abs(distance-np.median(distance)))+1e-8
   keep=distance<=threshold
   if keep.sum()>=3: updates=list(arr[keep]);weights=list(np.array(weights)[keep])
  quorum=4 if method=='PRISM-Sim' else 1
  if len(updates)<quorum:failed+=1;continue
  w+=np.average(np.stack(updates),axis=0,weights=weights)
  accepted_rounds+=1;accepted_updates+=len(updates)
 return dict(seed=seed,method=method,scenario=scenario,auroc=auc(yv,sigmoid(xv@w)),logloss=float(-np.mean(yv*np.log(np.clip(sigmoid(xv@w),1e-9,1))+(1-yv)*np.log(np.clip(1-sigmoid(xv@w),1e-9,1)))),bytes_sent=bytes_total,committed_rounds=accepted_rounds,aborted_rounds=failed,accepted_updates=accepted_updates,attacker_attempts=attacked_updates)
rows=[run(seed,m,s) for s in SCENARIOS for m in METHODS for seed in SEEDS]
with open(OUT/'results.csv','w',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(rows[0]));wr.writeheader();wr.writerows(rows)
summary=[]
for s in SCENARIOS:
 for m in METHODS:
  arr=[r for r in rows if r['scenario']==s and r['method']==m]
  z={'scenario':s,'method':m}
  for key in ('auroc','logloss','bytes_sent','committed_rounds','aborted_rounds','accepted_updates'):
   vals=np.array([r[key] for r in arr]);z[key+'_mean']=float(vals.mean());z[key+'_sd']=float(vals.std(ddof=1))
  summary.append(z)
(OUT/'summary.json').write_text(json.dumps({'protocol':{'sites':N,'features':D,'records_per_site':400,'train_records_per_site':320,'heldout_records':2400,'rounds':ROUNDS,'seeds':SEEDS,'methods':METHODS,'scenarios':SCENARIOS,'note':'Synthetic system emulation only. Neither privacy DP, secure aggregation, real networking, nor clinical utility is validated.'},'summary':summary},indent=2))
print(json.dumps(summary,indent=2))
