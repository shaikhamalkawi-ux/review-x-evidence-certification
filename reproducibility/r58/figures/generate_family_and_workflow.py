"""Render the R58 locked optimum-family result and a source-faithful workflow.
Only aggregate plotting data are used; no source records, new science, or solver.
Run from any directory with Python, Matplotlib and NumPy.
"""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Patch
R=Path(__file__).resolve().parent
D=json.loads((R/'optimum_family_plot_data.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':9,'axes.titlesize':10,'xtick.labelsize':8.4,'ytick.labelsize':8.4,'axes.edgecolor':'#20262c','axes.linewidth':1.1,'axes.labelcolor':'#20262c','xtick.color':'#20262c','ytick.color':'#20262c','text.color':'#20262c','xtick.major.width':1.0,'ytick.major.width':1.0,'savefig.facecolor':'white'})
navy='#264b63'; teal='#16756a'; amber='#9a5e10'; grey='#62676b'; light='#eaf0f3'; optional='#c7d8e2'; absent='#f5f5f5'; edge='#20262c'
out=R.parent/'source/main/figures'
# Workflow: original branches retained; dashed optional exact-family analysis is not a prerequisite.
fig=plt.figure(figsize=(7.0,4.4));ax=fig.add_axes([0.02,0.015,.96,.97]);ax.set_xlim(0,100);ax.set_ylim(0,100);ax.axis('off')
def box(x,y,w,h,t,fc=light,ec=navy,ls='-',fs=8.7):
    p=FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.25,rounding_size=1.1',facecolor=fc,edgecolor=ec,linewidth=1.35,linestyle=ls);ax.add_patch(p);ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=fs,linespacing=1.17);return (x,y,w,h)
def arrow(x1,y1,x2,y2,style='-',color=grey):ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle='-|>',mutation_scale=10,lw=1.25,color=color,linestyle=style,shrinkA=0,shrinkB=0))
ax.text(24,97,'Claim verification',ha='center',va='center',fontsize=11.0,fontweight='bold',color=navy)
ax.text(75,97,'Post-hoc disclosure and resilience',ha='center',va='center',fontsize=10.0,fontweight='bold',color=navy)
ax.plot([49,49],[12,93],color='#b2bbc1',lw=.8,ls=':')
box(1,79,46,13,'Declare claim, scope, unit, coding rule,\nsource and admissible completions')
box(1,61,29,12,'Defensible inputs?')
box(35,61,12,12,'Not\nevaluated',fc='#f5f6f7',ec=grey,fs=8.5)
arrow(24,79,15.5,73);arrow(30,67,35,67);ax.text(32.5,70.7,'No',ha='center',fontsize=8.2)
box(1,43,29,12,'Compute bounds\nand T / F / U')
arrow(15.5,61,15.5,55);ax.text(17.5,57.8,'Yes',ha='left',fontsize=8.2)
box(1,23,13,13,'T / F:\nreport state',fc='#e5f0ed',ec=teal,fs=8.4)
box(17,23,25,13,'U: check membership,\nthen relevant fields',fc='#fbf2df',ec=amber,fs=8.2)
arrow(9,43,7.5,36);arrow(23,43,29.5,36)
# Route the loop around words; only a new evidence event triggers recomputation.
ax.plot([42.3,46,46],[29.5,29.5,49],lw=1.25,color=grey);arrow(46,49,30.3,49)
ax.text(45,42,'New\nevidence',ha='right',va='center',fontsize=7.9,color=grey)
ax.text(29.5,19,'If still U: narrow or withhold claim',ha='center',va='center',fontsize=8.0,color=amber)
box(51,79,48,13,'Examined register and fixed\nnominal state / endpoint target')
box(51,61,48,12,'Find feasible disclosure witness;\ncheck minimum or cost bounds')
box(51,43,48,12,'Declare blocks and withdrawal budget;\ncompare with full-register protection')
box(51,25,48,12,'Preserve attainable protection; report\narchive limits and checked cost bounds',fc='#e5f0ed',ec=teal,fs=8.5)
for a,b in [(79,73),(61,55),(43,37)]:arrow(75,a,75,b)
box(51,10,48,10,'Where an exact optimum family is known:\ncheck mandatory cells and same-cost alternatives',fc='#f6f8fa',ec=navy,ls='--',fs=8.1)
arrow(75,25,75,20,style='--');
box(1,0.6,98,7.2,'All paths: retain the full register and continue mandatory substantive review duties.',fc='#f5f6f7',ec=grey,fs=8.5)
fig.savefig(out/'workflow.pdf',bbox_inches='tight',pad_inches=.045);plt.close(fig)
# New quantitative figure. All values come from frozen aggregate results.
fig=plt.figure(figsize=(7.0,3.50));gs=fig.add_gridspec(2,2,height_ratios=[1.0,1.45],width_ratios=[1.1,1],left=.13,right=.975,bottom=.135,top=.91,wspace=.38,hspace=.63)
a=fig.add_subplot(gs[0,:]); a.set_title('A  Nominal optimum-family membership',loc='left',fontweight='bold',pad=9)
a.set_xlim(0,1.0);a.set_ylim(-.6,1.9);a.set_yticks([1,0],['PFAL (1,378)','Jupyter (422)']);a.set_xticks([]);a.tick_params(axis='y',length=0,pad=7);a.spines[['left','bottom']].set_visible(False)
keys=['mandatory','optional','never_in_optimum'];labels=['Mandatory','Optional','Absent'];cols=[navy,optional,absent];xs=[.73,.85,.96]
for x,lab in zip(xs,labels):a.text(x,1.55,lab,ha='center',va='center',fontsize=8.2,fontweight='medium')
for y,row in zip([1,0],D['nominal']):
    total=sum(row[k] for k in keys);left=0
    for key,col,x in zip(keys,cols,xs):
        v=row[key];w=.63*v/total
        if v:a.barh(y,w,left=left,height=.52,color=col,edgecolor=edge,linewidth=.6,hatch='///' if key=='never_in_optimum' else '',zorder=2)
        left+=w;a.text(x,y,f'{v:,}',ha='center',va='center',fontsize=9)
    a.plot([0,.63],[y-.27,y-.27],alpha=0) # no decorative data series
# Panel B uses the stored integer budgets, with saturation noted at k=21.
b=fig.add_subplot(gs[1,0]);b.set_title('B  Jupyter: membership by budget',loc='left',fontweight='bold',pad=8)
k=np.array([r['budget'] for r in D['jupyter']]);m=np.array([r['mandatory'] for r in D['jupyter']]);o=np.array([r['optional'] for r in D['jupyter']]);
b.fill_between(k,0,m,step='post',color=navy,alpha=1);b.fill_between(k,m,m+o,step='post',color=optional);b.step(k,m,where='post',color=edge,lw=1.1);b.plot(k,m,'o',ms=2.5,color=edge,clip_on=False);b.set_xlim(-.4,24.4);b.set_ylim(0,445);b.set_xticks([0,5,10,15,21,24]);b.set_yticks([0,200,422]);b.set_xlabel('Requested withdrawal budget $k$');b.set_ylabel('Determinate values');b.grid(axis='y',alpha=.20);b.set_axisbelow(True)
b.text(10.6,90,'Mandatory',color='white',ha='center',va='center',fontsize=8.6,fontweight='medium');b.text(8.5,373,'Optional',color=edge,ha='center',va='center',fontsize=8.5);# final value is marked by the y-axis tick and plotted point
# Panel C uses only the exact 19-of-21 example from S16, not invented study identities.
c=fig.add_subplot(gs[1,1]);c.set_title('C  Same-cost replacement',loc='left',fontweight='bold',pad=8);c.set_xlim(-.2,21.2);c.set_ylim(-.25,3.32);c.axis('off')
for y,case in zip([1.90,.55],D['replacement_cases']):
    available=case['available'];excluded=case['excluded'];
    c.text(0,y+.65,f'{excluded} options barred; {available} available',ha='left',va='center',fontsize=8.3)
    for i in range(D['replacement_capacity']):c.add_patch(Rectangle((i+.065,y),.87,.42,facecolor=teal if i<available else absent,edgecolor=edge,linewidth=.55,hatch='' if i<available else '///'))
    c.text(0,y-.12,'Same-cost witness exists' if available>=D['replacement_quota'] else 'No witness at the original minimum cost',ha='left',va='top',fontsize=8.3,fontweight='medium',color=teal if available>=D['replacement_quota'] else amber)
for y in [1.90,.55]: c.plot([19,19],[y-.025,y+.445],color=edge,lw=1.2,ls='--')
c.text(0,3.15,'Nominal quota: 19 of 21 full options',ha='left',va='top',fontsize=8.3,color=edge)
# EP2 historical preview only; the current figure is generated by generate_optimum_family_ep3.py.
fig.savefig(R/'optimum_families_EP2.pdf',bbox_inches='tight',pad_inches=.06);plt.close(fig)
