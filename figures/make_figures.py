import os
os.environ.setdefault('MPLCONFIGDIR',str(__import__('pathlib').Path(__file__).resolve().parent/'.mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,Rectangle
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none'})
def box(ax,x,y,w,h,text,kind='P',fontsize=8):
 color='#eaf2f7' if kind=='I' else '#fafafa'
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02',facecolor=color,edgecolor='#263d50',linestyle='-' if kind=='I' else '--',linewidth=1))
 ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=fontsize)
def arrow(ax,a,b,text=None):
 ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',lw=.9,color='#304b60'))
 if text:ax.text((a[0]+b[0])/2,(a[1]+b[1])/2,text,fontsize=6.8,ha='center',backgroundcolor='white')
def save(fig,name):
 for ext in ['png','svg']:fig.savefig(ROOT/(name+'.'+ext),dpi=300,bbox_inches='tight',pad_inches=.04)
 plt.close(fig)
fig,ax=plt.subplots(figsize=(7,7.2));ax.set_xlim(0,10);ax.set_ylim(0,13);ax.axis('off')
steps=[
 (1,11.65,5.5,.7,'P: identity / schema / consent eligibility'),
 (1,10.15,5.5,.8,'P: reserve disclosure budget; persist intent'),
 (1,8.65,5.5,.8,'I: local training; clip; quantize'),
 (1,7.15,5.5,.8,'I: deadline admission; screen updates'),
 (1,5.65,5.5,.8,'I: screening feasible and survivors ≥ q?'),
 (1,4.15,5.5,.8,'P: verify private protocol / release records'),
 (1,2.65,5.5,.8,'I*: atomic checkpoint + commit marker'),
 (1,1.15,5.5,.8,'I: update model; P: publish signed version')]
for i,(x,y,w,h,t) in enumerate(steps):box(ax,x,y,w,h,t,'I' if i in [2,3,4] else 'P')
for a,b in zip(steps,steps[1:]):arrow(ax,(3.75,a[1]),(3.75,b[1]+b[3]))
box(ax,7.05,5.6,2.65,1.05,'ABORT / DEFER\nNo aggregate update','I',7.5)
for yy,reason in [(11.65,'Ineligible'),(10.15,'No budget'),(4.15,'Verification fails')]:
 box(ax,7.05,yy,2.65,.7,'ABORT / DEFER',fontsize=7.2)
 arrow(ax,(6.5,yy+.35),(7.05,yy+.35))
 ax.text(6.77,yy+.76,reason,fontsize=6.5,ha='center')
arrow(ax,(6.5,6.05),(7.05,6.05),'No')
ax.text(3.95,5.35,'Yes',fontsize=7)
box(ax,7.05,2.5,2.65,1.45,'RESTART\nI*: read committed state\nP: reconcile releases',fontsize=7.5)
arrow(ax,(6.5,3.05),(7.05,3.05),'Crash')
arrow(ax,(8.4,3.95),(8.4,5.6),'Uncommitted')
arrow(ax,(7.05,2.7),(6.5,1.55),'Committed')
ax.text(.2,.15,'I = simulator; I* = separate SQLite prototype; P = proposed integrated protocol.\nTimeout, failed verification, or infeasible eligibility/budget causes abort or deferral.\nRestart never refunds an uncertain disclosure or restores screened-out updates.',fontsize=8)
save(fig,'workflow_v2')
s=json.loads((ROOT.parent/'experiments'/'summary_v2.json').read_text())
q=[r for r in s if r['suite']=='quorum'];q.sort(key=lambda r:r['quorum'])
fig,axes=plt.subplots(2,1,figsize=(5.1,4.4),sharex=True,layout='constrained')
axes[0].errorbar([r['quorum'] for r in q],[r['auroc_mean'] for r in q],yerr=[2.093*r['auroc_sd']/20**.5 for r in q],marker='o',color='#225b7d',capsize=3)
axes[0].set_ylabel('Holdout AUROC');axes[0].set_ylim(.45,.9);axes[0].grid(alpha=.2)
axes[1].plot([r['quorum'] for r in q],[r['commits_mean']/25*100 for r in q],marker='s',color='#a6452d')
axes[1].set_ylabel('Rounds committed (%)');axes[1].set_xlabel('Post-screen quorum q (8 sites)');axes[1].set_xticks(range(3,9));axes[1].set_ylim(-3,100);axes[1].grid(alpha=.2)
save(fig,'quorum_tradeoff')
