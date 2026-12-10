import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from pathlib import Path
from model import MIB, adaptive_k, k_opt_real, k_security_bound, K_PIPELINE_W
plt.rcParams.update({"font.family":"serif","font.serif":["DejaVu Serif"],"font.size":8,
 "axes.labelsize":8,"legend.fontsize":6.5,"xtick.labelsize":7,"ytick.labelsize":7,
 "axes.linewidth":0.6,"xtick.major.width":0.6,"ytick.major.width":0.6,"legend.frameon":False,
 "pdf.fonttype":42,"savefig.bbox":"tight","savefig.pad_inches":0.02})
W=K_PIPELINE_W
fig,axes=plt.subplots(2,1,figsize=(3.35,4.6))
def _clean(ax):
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
ax=axes[0]
sizes=np.logspace(np.log10(0.05),np.log10(200),160)
kap=np.array([k_opt_real(100,s*MIB) for s in sizes])
kk=np.array([adaptive_k(100,int(s*MIB)) for s in sizes])
ax.plot(sizes,kap,color="#0072B2",lw=1.1,ls=(0,(3,2)),label=r"$\kappa(S)$ (unconstrained)")
ax.plot(sizes,kk,color="#009E73",lw=1.6,label=r"$k=\min(\kappa,k_{\rm sec})$")
ax.axhline(k_security_bound(100),color="#D55E00",lw=0.9,ls="-.",label=r"$k_{\rm sec}(100)$")
ax.axvline(0.22,color="#888888",lw=0.6,ls=":")
ax.text(0.24,6,r"$S^{*}\!\approx\!0.22$ MiB",fontsize=6.5,color="#555555")
ax.set_xscale("log"); ax.set_xlim(0.05,200); ax.set_ylim(0,70)
ax.set_ylabel("Data shards $k$"); _clean(ax); ax.legend(loc="upper left",handlelength=1.8); ax.set_title("(a)",loc="left",fontsize=8,color="#555555",pad=2.0)
ax=axes[1]
ratios=[(0.5,"0.50"),(0.1,"0.10"),(0.05,"0.05"),(0.02,"0.02")]
colors=["#009E73","#56B4E9","#0072B2","#6A3D9A"]
sec=k_security_bound(100); grid=np.logspace(np.log10(0.01),np.log10(20),200)
for (r,lab),col in zip(ratios,colors):
    vals=[]
    for s in grid:
        a=r*100*s; d=1.5*s/(1e9/8)
        v=W*(a-d)
        kappa=np.sqrt(max(v,0)/(1.5*0.1)) if v>0 else np.inf
        vals.append(min(sec,max(1,round(kappa if np.isfinite(kappa) else sec))))
    ax.plot(grid,vals,color=col,lw=1.3,label=r"$C_A/C_B=$"+lab)
ax.axhline(sec,color="#D55E00",lw=0.9,ls="-.",label=r"$k_{\rm sec}(100)$")
ax.set_xscale("log"); ax.set_xlim(0.01,20); ax.set_ylim(0,48)
ax.set_ylabel("Data shards $k$"); _clean(ax); ax.legend(loc="upper left",handlelength=1.6,ncol=2,columnspacing=0.8,labelspacing=0.35,fontsize=6.2); ax.set_title("(b)",loc="left",fontsize=8,color="#555555",pad=2.0)
fig.supxlabel(r"Object size $S$ (MiB), $n=100$",fontsize=8)
fig.tight_layout(h_pad=1.0)
fig.savefig("figures/Fig6.pdf"); fig.savefig("figures/Fig6.png",dpi=400); print("ok")






