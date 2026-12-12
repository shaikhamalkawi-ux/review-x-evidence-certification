"""Render the existing R58 optimum-family results; no optimisation or new claims.
Reproduces Fig. 3 from frozen aggregate CSV/JSON (SHA checked)."""
from pathlib import Path
import csv,json,hashlib,math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
R=Path(__file__).resolve().parent
D=json.loads((R/'optimum_family_plot_data.json').read_text())
p=R/'JUPYTER_OPTIMUM_FAMILY_ALL_BUDGETS.csv'
assert hashlib.sha256(p.read_bytes()).hexdigest()==D['source_sha256'][p.name]
rows=list(csv.DictReader(p.open()))
assert len(rows)==147 and [int(r['budget']) for r in rows]==list(range(147))
for r in rows:
    m,o,a,c,n=(int(r[x]) for x in ('mandatory','optional','never_in_optimum','exact_cost','optimal_witness_count'))
    assert m+o+a==422 and a==0 and m<=c<=m+o and n>=1
    assert math.isclose(math.log10(n),float(r['log10_count']),abs_tol=1e-12)
assert all(int(r['exact_cost'])==int(r['mandatory'])==422 and int(r['optimal_witness_count'])==1 for r in rows[21:])
assert D['jupyter']==[{x:int(r[x]) for x in ('budget','mandatory','optional','never_in_optimum')} for r in rows[:25]]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.1,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':9.2,'axes.titlesize':10.1,'xtick.labelsize':8.8,'ytick.labelsize':8.8,'axes.edgecolor':'#20262c','axes.linewidth':1.1,'axes.labelcolor':'#20262c','xtick.color':'#20262c','ytick.color':'#20262c','text.color':'#20262c','xtick.major.width':1.0,'ytick.major.width':1.0,'savefig.facecolor':'white'})
navy='#264b63'; optional='#c7d8e2'; absent='#f5f5f5'; edge='#20262c'; teal='#16756a'; amber='#9a5e10'
fig=plt.figure(figsize=(7.4,4.75))
gs=fig.add_gridspec(3,2,height_ratios=[1,1.75,1.1],left=.115,right=.98,bottom=.025,top=.94,hspace=.78,wspace=.39)
a=fig.add_subplot(gs[0,:]);a.set_title('A  Nominal membership across all minimum witnesses',loc='left',fontweight='bold',pad=9)
a.set_xlim(0,1);a.set_ylim(-.55,1.85);a.set_yticks([1,0],['PFAL (1,378)','Jupyter (422)']);a.set_xticks([]);a.tick_params(axis='y',length=0,pad=5);a.spines[['left','bottom']].set_visible(False)
keys=['mandatory','optional','never_in_optimum'];labels=['Every','Some, not all','None'];cols=[navy,optional,absent];xs=[.66,.785,.91]
for x,l in zip(xs,labels):a.text(x,1.52,l,ha='center',va='center',fontsize=8.7,fontweight='medium')
for y,row in zip([1,0],D['nominal']):
    total=sum(row[k] for k in keys);left=0
    for key,col,x in zip(keys,cols,xs):
        v=row[key];w=.55*v/total
        if v:a.barh(y,w,left=left,height=.52,color=col,edgecolor=edge,linewidth=.6,hatch='///' if key=='never_in_optimum' else '',zorder=2)
        left+=w;a.text(x,y,f'{v:,}',ha='center',va='center',fontsize=9.1)
# Keep B's original displayed budgets, values, axes and category mapping.
subset=rows[:25];k=np.array([int(r['budget']) for r in subset]);m=np.array([int(r['mandatory']) for r in subset]);o=np.array([int(r['optional']) for r in subset]);cost=np.array([int(r['exact_cost']) for r in subset]);log=np.array([float(r['log10_count']) for r in subset]);
b=fig.add_subplot(gs[1,0]);b.set_title('B  Jupyter: membership and cost',loc='left',fontweight='bold',pad=7)
b.fill_between(k,0,m,step='post',color=navy);b.fill_between(k,m,m+o,step='post',color=optional);b.step(k,m,where='post',color=edge,lw=1.15);b.plot(k,m,'o',ms=2.8,color=edge,clip_on=False)
b.plot(k,cost,'--s',color='#101010',lw=1.35,ms=2.8,mfc='white',mec='#101010',label='One minimum witness: size',zorder=5)
b.set_xlim(-.4,24.4);b.set_ylim(0,445);b.set_xticks([0,5,10,15,21,24]);b.set_yticks([0,200,422]);b.set_xlabel('Requested budget $k$');b.set_ylabel('Determinate values');b.grid(axis='y',alpha=.18);b.set_axisbelow(True)
b.text(11,83,'Mandatory',color='white',ha='center',va='center',fontsize=9,fontweight='medium');b.text(7,405,'Optional',color=edge,ha='center',va='center',fontsize=8.7)
# Place a short legend below panel title without masking series. Use an external caption for line meaning.
c=fig.add_subplot(gs[1,1]);c.set_title('C  Jupyter: number of minima',loc='left',fontweight='bold',pad=7)
c.plot(k,log,'o-',color=navy,lw=1.7,ms=3.3);c.set_xlim(-.4,24.4);c.set_ylim(-.8,28);c.set_xticks([0,5,10,15,21,24]);c.set_yticks([0,10,20]);c.set_xlabel('Requested budget $k$');c.set_ylabel(r'$\log_{10}$ (witness count)');c.grid(axis='y',alpha=.2);c.set_axisbelow(True)
c.text(9.6,4.2,'One witness from $k=21$',ha='center',fontsize=8.7)
# D: preserve the exact example, use two side-by-side rows, separated from titles.
d=fig.add_subplot(gs[2,:]);d.set_xlim(0,1);d.set_ylim(0,1);d.axis('off');d.set_title('D  Same-cost replacement: 19 of 21 full options required',loc='left',fontweight='bold',pad=8)
for start,case in zip([0,.525],D['replacement_cases']):
    available=case['available'];excluded=case['excluded'];w=.455/21
    d.text(start,.85,f'{excluded} barred; {available} available',ha='left',va='center',fontsize=8.9)
    for i in range(D['replacement_capacity']):
        d.add_patch(Rectangle((start+i*w,.40),w*.89,.27,facecolor=teal if i<available else absent,edgecolor=edge,linewidth=.5,hatch='' if i<available else '///'))
    quota=D['replacement_quota'];x=start+quota*w;d.plot([x,x],[.36,.7],color=edge,lw=1.3,ls='--')
    d.text(start,.20,'Same minimum cost feasible' if available>=quota else 'No witness at original minimum cost',ha='left',va='center',fontsize=8.7,fontweight='medium',color=teal if available>=quota else amber)
fig.savefig(R.parent/'source/main/figures/optimum_families.pdf',bbox_inches='tight',pad_inches=.05)
plt.close(fig)
