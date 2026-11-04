"""Column-sized grayscale workflow and quorum plot, using the current result summary."""
from pathlib import Path
import os,json
os.environ.setdefault('MPLCONFIGDIR',str(Path(__file__).parent/'.mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
R=Path(__file__).parent
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':7.2,'svg.fonttype':'none'})
fig,ax=plt.subplots(figsize=(3.476,4.7));fig.subplots_adjust(0,0,1,1)
ax.set(xlim=(0,3.476),ylim=(0,4.7));ax.axis('off');labels=[];nodes=[]
def node(x,y,w,h,text,implemented=False,font=7.2):
 patch=FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.01',facecolor='#eeeeee' if implemented else 'white',edgecolor='#222222',linewidth=.8,linestyle='-' if implemented else '--')
 ax.add_patch(patch);t=ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=font);labels.append(t);nodes.append((patch,t))
def arrow(a,b):
 ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',lw=.8,linestyle='--',color='black'))
steps=[
 (4.15,.34,'P: identity / schema / consent',False),
 (3.57,.34,'P: reserve and persist budget',False),
 (2.99,.36,'I: local learning and upload',True),
 (2.34,.42,'I: admission / clip / quantize\nScreening: ≥4 arrivals; ≥q survive',True),
 (1.69,.40,'P: private verification\nPersist disclosure status',False),
 (1.03,.40,'P: checkpoint / ledger commit',False),
 (.43,.38,'I: in-memory model update\nP: signed model publication',True)]
for y,h,text,kind in steps:node(.08,y,2.17,h,text,kind,7.0)
for a,b in zip(steps,steps[1:]):arrow((1.165,a[0]),(1.165,b[0]+b[1]))
for y,h,text,kind in [steps[0],steps[1],steps[3],steps[4]]:
 node(2.66,y,.71,h,'Abort /\ndefer',font=6.8)
 arrow((2.27,y+h/2),(2.64,y+h/2))
 ax.text(2.45,y+h/2+.11,'Fail',ha='center',fontsize=6.4)
node(2.62,.88,.79,.65,'P: restart\nRead last\ncheckpoint',font=6.5)
arrow((2.27,1.23),(2.60,1.23))
ax.text(2.44,1.39,'Crash',ha='center',fontsize=6.3)
ax.text(.1,.21,'I: simulator functions. P: proposed services.',fontsize=6.6)
ax.text(.1,.06,'Dashed arrows: integration not executed; SQLite tests are separate.',fontsize=6.0)
fig.canvas.draw();renderer=fig.canvas.get_renderer()
for patch,text in nodes:
 bounds=patch.get_window_extent(renderer);tb=text.get_window_extent(renderer)
 assert bounds.contains(*tb.get_points()[0]) and bounds.contains(*tb.get_points()[1]),text.get_text()
for i,text in enumerate(labels):
 for other in labels[i+1:]:assert not text.get_window_extent(renderer).overlaps(other.get_window_extent(renderer))
for ext in ['png','svg']:fig.savefig(R/('workflow_v4.'+ext),dpi=450)
plt.close(fig)
s=json.loads((R.parent/'experiments'/'summary_v4.json').read_text());q=sorted([x for x in s if x['suite']=='quorum'],key=lambda x:x['quorum'])
fig,axes=plt.subplots(2,1,figsize=(3.476,3.2),sharex=True,layout='constrained')
for ax,key,label,scale,yl in [(axes[0],'auroc','Holdout AUROC',1,(.45,.90)),(axes[1],'completion','Completed rounds (%)',100,(-3,100))]:
 xx=[x['quorum'] for x in q];yy=[x[key+'_mean']*scale for x in q]
 low=[(x[key+'_mean']-x[key+'_ci95'][0])*scale for x in q];hi=[(x[key+'_ci95'][1]-x[key+'_mean'])*scale for x in q]
 ax.errorbar(xx,yy,yerr=[low,hi],marker='o',color='black',capsize=3,lw=1,ms=3.5)
 ax.set_ylabel(label,fontsize=7.2);ax.set_ylim(*yl);ax.grid(alpha=.2);ax.tick_params(labelsize=7)
axes[1].set_xlabel('Post-screen quorum threshold (q)',fontsize=7.2);axes[1].set_xticks(range(3,9))
for ext in ['png','svg']:fig.savefig(R/('quorum_tradeoff_v4.'+ext),dpi=450)
plt.close(fig)
print('Workflow labels fit; workflow and quorum figure regenerated in grayscale.')
