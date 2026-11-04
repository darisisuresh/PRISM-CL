"""Regenerate reporting tables, screening metrics, resource intervals and site plots."""
from pathlib import Path
import csv,json,math
import numpy as np
from scipy.stats import t as student_t
import os
os.environ.setdefault('MPLCONFIGDIR',str(Path(__file__).parent/'.mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).parent
rows=list(csv.DictReader((R/'results_v4.csv').open()));saved=json.loads((R/'summary_v4.json').read_text())
# Recompute reporting statistics directly from seed-level CSV, checking saved summaries.
summary=[]
for z in saved:
 keys=['suite','method','scenario','attack','quorum','heterogeneity','dim','budget','limit']
 rr=[row for row in rows if all(str(row[k])==str(z[k]) for k in keys)]
 assert len(rr)==z['n']
 y={k:z[k] for k in keys};y['n']=len(rr)
 for metric in [key[:-5] for key in z if key.endswith('_mean')]:
  arr=np.array([float(row[metric]) for row in rr]);valid=arr[np.isfinite(arr)]
  y[metric+'_mean']=float(valid.mean()) if len(valid) else None
  y[metric+'_sd']=float(valid.std(ddof=1)) if len(valid)>1 else None
  y[metric+'_n']=len(valid)
  y[metric+'_ci95']=None
  if len(valid)>1:
   half=float(student_t.ppf(.975,len(valid)-1)*valid.std(ddof=1)/np.sqrt(len(valid)))
   y[metric+'_ci95']=[float(valid.mean()-half),float(valid.mean()+half)]
   if metric in ['completion','attack_detection','honest_rejection','precision','recall','fpr','fnr']:
    rngci=np.random.default_rng(20261104)
    boot=rngci.choice(valid,size=(10000,len(valid)),replace=True).mean(axis=1)
    y[metric+'_ci95']=[float(a) for a in np.quantile(boot,[.025,.975])]
  for suffix in ['_mean','_sd','_ci95']:
   a,b=y[metric+suffix],z[metric+suffix]
   assert (a is None and b is None) or np.allclose(a,b,atol=1e-12,rtol=1e-12),metric+suffix
 summary.append(y)

def get(suite,method='PRISM-v2',**kw):
 return next(x for x in summary if x['suite']==suite and x['method']==method and all(x[k]==v for k,v in kw.items()))
def f(x,k,n=3):return f"{x[k+'_mean']:.{n}f}"
def ms(x,k,n=3):return f"{x[k+'_mean']:.{n}f}±{x[k+'_sd']:.{n}f}"
tables={}
tables['II']={'headers':['Run','AUROC','AUPRC','Brier','Rounds'],'rows':[]}
for scenario,label in [('nominal','N'),('poison','P'),('combined','C')]:
 for method,short in [('FedAvg','FA'),('ClippedMean','CM'),('PRISM-v2','PS')]:
  x=get('core',method,scenario=scenario);tables['II']['rows'].append([label+'/'+short,ms(x,'auroc'),f(x,'auprc'),f(x,'brier'),f(x,'commits',2)])
tables['III']={'headers':['Budget','Alg.','AUROC','Rounds','Time*'],'rows':[]}
for budget,label in [('commits','10 commits'),('bytes','13,248 B'),('time','4.75 s*')]:
 for method,short in [('FedAvg','FA'),('ClippedMean','CM'),('PRISM-v2','PS')]:
  x=get('budget',method,budget=budget);tables['III']['rows'].append([label,short,f(x,'auroc'),f(x,'commits',2),f(x,'modeled_seconds',2)])
tables['IV']={'headers':['Policy','AUROC','Rounds','kB'],'rows':[]}
for method,label in [('Clip-only','Clip only'),('Screen-only','Screen only'),('Quant-only','Fixed Q'),('DynamicQuant-only','Dynamic Q'),('Quorum-only','Quorum only'),('No-clip','No clip'),('No-screen','No screen'),('No-quant','No quant'),('No-quorum','No post-q')]:
 x=get('ablation',method);tables['IV']['rows'].append([label,f(x,'auroc'),f(x,'commits',2),f'{x["bytes_sent_mean"]/1000:.2f}'])
x=get('core',scenario='combined');tables['IV']['rows'].append(['Full PS',f(x,'auroc'),f(x,'commits',2),f'{x["bytes_sent_mean"]/1000:.2f}'])
tables['V']={'headers':['Attack','FA','CM','PS','PS recall'],'rows':[]}
tables['VI']={'headers':['Attack','Prec.','Recall','FPR','FNR'],'rows':[]}
for attack,label in [('fixed','Fixed'),('signflip','Sign flip'),('replacement','Replace'),('adaptive','Adaptive'),('backdoor','Backdoor')]:
 suite='core' if attack=='fixed' else 'attacks'
 more={'scenario':'combined'} if suite=='core' else {'attack':attack}
 zz=[get(suite,method,**more) for method in ['FedAvg','ClippedMean','PRISM-v2']]
 if attack!='fixed':tables['V']['rows'].append([label]+[f(x,'auroc') for x in zz]+[f'{zz[2]["recall_mean"]*100:.1f}%'])
 tables['VI']['rows'].append([label]+[f'{zz[2][k+"_mean"]*100:.2f}' for k in ['precision','recall','fpr','fnr']])
# Independently verify every screening ratio using raw confusion counts.
for row in rows:
 tp,fp,bad,good=[int(row[k]) for k in ['bad_rejected','good_rejected','bad_received','good_received']]
 expected={'precision':tp/(tp+fp) if tp+fp else math.nan,'recall':tp/bad if bad else math.nan,'fpr':fp/good if good else math.nan,'fnr':(bad-tp)/bad if bad else math.nan}
 for k,v in expected.items():
  a=float(row[k]);assert (math.isnan(a) and math.isnan(v)) or abs(a-v)<1e-12
# Paired attack-induced trigger changes are computed per seed, then summarized.
asr=[]
for method in ['FedAvg','ClippedMean','PRISM-v2']:
 attacked={int(x['seed']):float(x['trigger_asr']) for x in rows if x['suite']=='attacks' and x['attack']=='backdoor' and x['method']==method}
 control={int(x['seed']):float(x['trigger_asr']) for x in rows if x['suite']=='clean-control' and x['method']==method}
 delta=np.array([attacked[i]-control[i] for i in range(20)])*100
 half=float(student_t.ppf(.975,19)*delta.std(ddof=1)/np.sqrt(20))
 asr.append({'method':method,'change_pp_mean':float(delta.mean()),'ci95':[float(delta.mean()-half),float(delta.mean()+half)]})
out={'tables':tables,'backdoor_changes':asr,'intervals':[x for x in summary if (x['suite']=='budget' and x['budget']=='commits') or (x['suite']=='core' and x['scenario']=='combined')]}
(R/'reporting_v4.json').write_text(json.dumps(out,indent=2))
with (R/'paper_tables_v4.csv').open('w',newline='') as file:
 writer=csv.writer(file)
 for key,tab in tables.items():
  writer.writerow(['Table '+key]);writer.writerow(tab['headers']);writer.writerows(tab['rows']);writer.writerow([])
site=list(csv.DictReader((R/'site_metrics_v4.csv').open()))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7.5,'svg.fonttype':'none'})
fig,axes=plt.subplots(2,1,figsize=(5.1,5.4),layout='constrained')
from matplotlib.patches import Patch
for method,offset,color in [('ClippedMean',-.16,'#a8a8a8'),('PRISM-v2',.16,'#d8e4ed')]:
 values=[]
 for h in range(8):
  vals=np.array([float(x['auroc']) for x in site if x['suite']=='core' and x['scenario']=='combined' and x['method']==method and int(x['site'])==h])
  assert len(vals)==20;values.append(vals)
 boxes=axes[0].boxplot(values,positions=np.arange(8)+offset,widths=.27,patch_artist=True,manage_ticks=False,showfliers=True,
  medianprops=dict(color='black'),flierprops=dict(marker='.',markersize=2))
 for patch in boxes['boxes']:patch.set_facecolor(color)
axes[0].set(xlabel='Generated site index',ylabel='Site-holdout AUROC',xticks=range(8),ylim=(.5,1))
axes[0].legend(handles=[Patch(facecolor='#a8a8a8',label='ClippedMean'),Patch(facecolor='#d8e4ed',label='PRISM-v2')],fontsize=7)
axes[0].grid(alpha=.2)
for method,marker,color in [('ClippedMean','s','#666666'),('PRISM-v2','o','#204b70')]:
 for metric,linestyle,label in [('auroc','-','centered'),('pooled_auroc','--','hospital mixture')]:
  xx=[];yy=[]
  for h in [0.,1.,2.,4.]:
   z=get('core' if h==1 else 'shift',method,**({'scenario':'combined'} if h==1 else {'heterogeneity':h}))
   xx.append(h);yy.append(z[metric+'_mean'])
  axes[1].plot(xx,yy,marker=marker,ls=linestyle,color=color,label=method+' / '+label,ms=4)
axes[1].set(xlabel='Site heterogeneity multiplier κ',ylabel='AUROC',xticks=[0,1,2,4]);axes[1].grid(alpha=.2);axes[1].legend(fontsize=6.5,ncol=1)
for ext in ['png','svg']:fig.savefig((R.parent/'figures')/('site_distributions_S1.'+ext),dpi=350,bbox_inches='tight')
plt.close(fig)
print('Regenerated Tables II–VI, screening ratios, paired ASR changes and site distributions.')
print(json.dumps(asr,indent=2))
