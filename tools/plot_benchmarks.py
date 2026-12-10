"""Draw the four Chapter IV performance charts from results/final/*.csv.

    pip install matplotlib==3.11.2
    python tools/plot_benchmarks.py

Plotting only: matplotlib never touches the algorithms under test.
"""
import csv, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
R=str(ROOT/"results"/"final")+"/"
OUT=str(ROOT/"results"/"final"/"figures")+"/"
C={"BAL":"#257de0","CAT":"#f47230","POLY":"#00b894"}
M={"BAL":"o","CAT":"s","POLY":"^"}
NAMES={"BAL":"balanced","CAT":"caterpillar","POLY":"polytomy"}
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,"axes.spines.top":False,"axes.spines.right":False,
  "axes.edgecolor":"#888","axes.labelcolor":"#222","xtick.color":"#444","ytick.color":"#444","axes.grid":True,
  "grid.color":"#e6e6e6","grid.linewidth":0.6})
def rows(f): return list(csv.DictReader(open(R+f)))
def label_end(ax,x,y,text,color="#222",dy=0):
    ax.annotate(text,(x,y),xytext=(6,dy),textcoords="offset points",va="center",fontsize=8.5,color="#222")

# A parse
fig,ax=plt.subplots(figsize=(6.3,3.3))
d=rows("parse_timing.csv")
for s in C:
    pts=[(int(r["tokens"]),float(r["parse_s"])*1000) for r in d if r["shape"]==s]
    ax.plot([p[0] for p in pts],[p[1] for p in pts],color=C[s],marker=M[s],lw=2,ms=6,label=NAMES[s])
    label_end(ax,*pts[-1],NAMES[s],dy={"BAL":-7,"CAT":7,"POLY":0}[s])
ax.set_xscale("log");ax.set_yscale("log")
ax.set_xlabel("input length (tokens)");ax.set_ylabel("parse time (ms, median of 3)")
ax.set_title("Parsing time against input length, generated trees",loc="left",fontsize=10)
ax.legend(frameon=False,loc="upper left");ax.set_xlim(right=3e5)
fig.tight_layout();fig.savefig(OUT+"fig-parse.png",dpi=200);plt.close(fig)

# B TM vs RAM
fig,ax=plt.subplots(figsize=(6.3,3.3))
d=rows("turing_vs_ram.csv")
for s in C:
    pts=[(int(r["tape_length"]),int(r["tm_steps"])) for r in d if r["shape"]==s]
    ax.plot([p[0] for p in pts],[p[1] for p in pts],color=C[s],marker=M[s],lw=2,ms=6,label="TM, "+NAMES[s])
    label_end(ax,*pts[-1],"TM, "+NAMES[s],dy=(-9 if s=="POLY" else 0))
pts=[(int(r["tape_length"]),int(r["ram_ops"])) for r in d if r["shape"]=="CAT"]
ax.plot([p[0] for p in pts],[p[1] for p in pts],color="#555",ls="--",marker="D",lw=1.6,ms=5,label="RAM, caterpillar")
label_end(ax,*pts[-1],"RAM, caterpillar")
ax.set_xscale("log");ax.set_yscale("log");ax.set_xlim(right=6e4)
ax.set_xlabel("tape length n (bracket skeleton symbols)");ax.set_ylabel("steps / unit operations")
ax.set_title("Turing-machine steps against RAM operations for the same traversal",loc="left",fontsize=10)
ax.legend(frameon=False,loc="upper left",fontsize=8)
fig.tight_layout();fig.savefig(OUT+"fig-turing.png",dpi=200);plt.close(fig)

# C MAST
fig,ax=plt.subplots(figsize=(6.3,3.3))
d=rows("mast_timing.csv")
x=[int(r["leaves"]) for r in d]; y=[float(r["time_s"]) for r in d]
ax.plot(x,y,color=C["BAL"],marker="o",lw=2,ms=6,label="measured")
k=y[-1]/x[-1]**2
ax.plot(x,[k*v*v for v in x],color="#888",ls="--",lw=1.4,label="c·n² through the last point")
ax.set_xscale("log");ax.set_yscale("log")
label_end(ax,x[-1],y[-1],"measured")
ax.set_xlabel("leaves n (balanced vs caterpillar)");ax.set_ylabel("time (s)")
ax.set_title("Two-tree MAST running time against number of leaves",loc="left",fontsize=10)
ax.legend(frameon=False,loc="upper left");ax.set_xlim(right=4000)
fig.tight_layout();fig.savefig(OUT+"fig-mast.png",dpi=200);plt.close(fig)

# D exhaustive
fig,ax=plt.subplots(figsize=(6.3,3.3))
d=rows("exhaustive_search.csv")
for kk,col,mk in (("2",C["BAL"],"o"),("3",C["CAT"],"s")):
    pts=[(int(r["leaves"]),int(r["subsets_examined"])) for r in d if r["trees"]==kk]
    ax.plot([p[0] for p in pts],[p[1] for p in pts],color=col,marker=mk,lw=2,ms=6,label=f"{kk} trees, exhaustive")
    label_end(ax,*pts[-1],f"{kk} trees",dy=7 if kk=="3" else -7)
xs=list(range(6,17)); ax.plot(xs,[2**v for v in xs],color="#888",ls="--",lw=1.4,label="2ⁿ")
ax.set_yscale("log");ax.set_xlabel("leaves n");ax.set_ylabel("leaf subsets examined")
ax.set_title("Exhaustive agreement search: subsets examined against leaves",loc="left",fontsize=10)
ax.legend(frameon=False,loc="upper left");ax.set_xlim(right=17.6)
fig.tight_layout();fig.savefig(OUT+"fig-exhaustive.png",dpi=200);plt.close(fig)
print("ok")
