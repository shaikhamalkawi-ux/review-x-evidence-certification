from pathlib import Path
import csv,json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.ticker import MaxNLocator

ROOT=Path(__file__).resolve().parent
D=json.loads((ROOT/'figure_data.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':9,'axes.titlesize':10,'xtick.labelsize':8.4,'ytick.labelsize':8.4,'axes.edgecolor':'#20262c','axes.linewidth':1.1,'axes.labelcolor':'#20262c','xtick.color':'#20262c','ytick.color':'#20262c','text.color':'#20262c','xtick.major.width':1.0,'ytick.major.width':1.0,'savefig.facecolor':'white'})
navy='#264b63'; teal='#16756a'; amber='#9a5e10'; grey='#62676b'; light='#eaf0f3'; paper='#f6f7f8'
# Preserve prior axes for comparison. R57 replaces the former Jupyter bound interval with its exact certified cost; other series are unchanged.
AXES_LOCK=json.loads((ROOT/'axes_lock.json').read_text())
def save(fig,name):
    for ax, locked in zip(fig.axes, AXES_LOCK[name]):
        if not ax.axison:
            continue
        ax.set_xticks(locked['xticks'])
        ax.set_yticks(locked['yticks'])
        ax.set_xlim(locked['xlim'])
        ax.set_ylim(locked['ylim'])
        for label in ax.get_xticklabels()+ax.get_yticklabels():
            label.set_color('#20262c')
        for spine in ('bottom','left'):
            ax.spines[spine].set_color('#20262c')
            ax.spines[spine].set_linewidth(1.1)
            ax.spines[spine].set_visible(True)
        ax.tick_params(axis='both',color='#20262c',width=1.0)
        ax.xaxis.label.set_fontweight('medium')
        ax.yaxis.label.set_fontweight('medium')
    fig.savefig(ROOT/(name+'.pdf'),bbox_inches='tight',pad_inches=.06); plt.close(fig)

# Figure 2: distinct within-archive axes; no interpolation beyond observed budgets.
f=D['frontier']; k=np.array(f['k']); fig,axs=plt.subplots(2,2,figsize=(7.5,4.9),gridspec_kw={'height_ratios':[1.2,1]},layout='constrained')
for ax,title in zip(axs[0],['A  PFAL','B  Jupyter']): ax.set_title(title,loc='left',fontweight='bold'); ax.set_ylabel('Minimum disclosed values');ax.set_xticks(k);ax.grid(axis='y',alpha=.2)
axs[0,0].plot(k,f['pfal_cost'],'o-',color=navy,lw=2.0,ms=4.4,label='Exact minimum')
axs[0,1].plot(k,f['jup_cost'],'o-',color=navy,lw=2.0,ms=4.4,label='Exact minimum')
for ax,title,vals,n in zip(axs[1],['C  PFAL','D  Jupyter'],[f['pfal_protected'],f['jup_protected']],[6,15]):
    ax.set_title(title,loc='left',fontweight='bold');ax.plot(k,vals,'D-',color=teal,lw=1.9,ms=4.4);ax.set_ylim(0,n+1);ax.set_yticks([0,n//2,n]);ax.set_ylabel(f'Protected claims (of {n})');ax.set_xlabel('Requested block-withdrawal budget $k$');ax.set_xticks(k);ax.grid(axis='y',alpha=.2)
    for x,v in zip(k,vals): ax.annotate(str(v),(x,v),xytext=(0,5),textcoords='offset points',ha='center',fontsize=8.4)
save(fig,'frontier')

