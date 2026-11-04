"""Column-sized architecture diagram with explicit, non-overlapping trust boundaries."""
import os
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR',str(Path(__file__).parent/'.mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,Rectangle
W=Path(__file__).parent
plt.rcParams.update({'font.family':'DejaVu Sans','svg.fonttype':'none'})
fig,ax=plt.subplots(figsize=(3.476,5.05))
fig.subplots_adjust(0,0,1,1)
ax.set_xlim(0,3.476);ax.set_ylim(0,5.05);ax.axis('off')
texts=[];boxes=[]
def boundary(x,y,w,h,title):
 ax.add_patch(Rectangle((x,y),w,h,fill=False,edgecolor='#62717e',linewidth=.8))
 texts.append(ax.text(x+.08,y+h-.11,title,fontsize=7.1,weight='bold',ha='left',va='center'))
def box(x,y,w,h,text,implemented=False,font=6.6):
 patch=FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.012',edgecolor='#344f63',facecolor='#edf4f8' if implemented else '#fcfcfc',linewidth=.75,linestyle='-' if implemented else (0,(3,2)))
 ax.add_patch(patch)
 t=ax.text(x+w/2,y+h/2,text,fontsize=font,ha='center',va='center',linespacing=1.2)
 boxes.append((patch,t));texts.append(t)
def arrow(x1,y1,x2,y2,planned=False):
 ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',linewidth=.75,color='#344f63',linestyle='--' if planned else '-',shrinkA=1,shrinkB=1))
boundary(.06,4.00,3.356,.96,'SITE TRUST BOUNDARY')
box(.18,4.20,1.34,.45,'P: governance\nSchema / consent')
box(1.93,4.20,1.30,.45,'I: generated data\nLocal learning',True)
arrow(1.54,4.425,1.90,4.425,True)
# Label lies in the dedicated inter-boundary gutter; data arrow stays to its right.
texts.append(ax.text(.2,3.79,'P: authenticated transport',fontsize=6.6,ha='left',va='center'))
ax.plot([2.58,2.58,3.45,3.45],[4.18,3.84,3.84,2.58],color='#344f63',lw=.75,ls='--')
boundary(.06,.50,3.356,3.08,'COORDINATOR TRUST BOUNDARY')
box(.20,2.98,3.06,.34,'P: eligibility / scheduler / privacy accountant')
arrow(1.73,2.97,1.73,2.78,True)
box(.20,2.40,3.06,.36,'I: deadline-based upload admission',True)
arrow(3.45,2.58,3.28,2.58,True)
box(.20,1.55,1.40,.57,'I: Mode 1\nClip / quantize\nClear-update filter',True)
box(1.86,1.55,1.40,.57,'P: alternatives\nMode 2: secure sum\nMode 3: private checks')
arrow(.90,2.39,.90,2.13)
arrow(2.56,2.39,2.56,2.13,True)
box(.20,1.01,3.06,.32,'I: quorum and in-memory model update',True)
arrow(.90,1.54,.90,1.34)
arrow(2.56,1.54,2.56,1.34,True)
box(.20,.62,3.06,.25,'P: model registry / signed publication',font=6.5)
arrow(1.73,1.00,1.73,.88,True)
texts.append(ax.text(.10,.29,'Solid blue I: simulator. Dashed P: proposed.',fontsize=6.1,va='center'))
texts.append(ax.text(.10,.13,'I*: SQLite ledger tested separately; not on training path.',fontsize=6.1,va='center'))
# Geometric validation in rendered coordinates: every node label fits its box,
# and text labels do not overlap one another.
fig.canvas.draw();renderer=fig.canvas.get_renderer()
for patch,t in boxes:
 assert patch.get_window_extent(renderer).contains(*t.get_window_extent(renderer).get_points()[0]),t.get_text()
 assert patch.get_window_extent(renderer).contains(*t.get_window_extent(renderer).get_points()[1]),t.get_text()
for i,t in enumerate(texts):
 for u in texts[i+1:]:
  assert not t.get_window_extent(renderer).overlaps(u.get_window_extent(renderer)),(t.get_text(),u.get_text())
for ext in ['png','svg']:
 fig.savefig(W/('architecture_v3.'+ext),dpi=450)
print('Architecture labels fit their boxes; no text-label overlaps.')
