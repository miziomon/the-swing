import sys, glob, pickle, numpy as np
sys.path.insert(0,"src")
import leonardo, sorriso, espressioni as E
with open(glob.glob("../cinque-anni/render/.cache/cinque/testa_*.pkl")[0],"rb") as h: stato,_=pickle.load(h)
t=leonardo.Testa.__new__(leonardo.Testa); t.__dict__.update(stato); t._orecchie()
print({k:t.p[k] for k in ("bocca_l","bocca_z","occhio","ciglio_sx","apertura_sx")}, sorriso._tappe(t))
K=sorriso.bocche(t)
I,th=t.toppe["bocca",0]
for b in sorriso.BOCCHE:
    D=K[f"bocca_{b}_sx"]+K[f"bocca_{b}_dx"]; R=(t.V+D)[I[16]]
    print(b,"bocca x",R[:,0].min().round(2),R[:,0].max().round(2),"z",R[:,2].min().round(2),R[:,2].max().round(2),"max",np.abs(D).max().round(2))
    for n,V,F,o,S in sorriso.pezzi(t):
        P=V+S[f"bocca_{b}_sx"]-V+S[f"bocca_{b}_dx"]-V
        print("  ",n,P.min(0).round(2),P.max(0).round(2),"dentro la pelle:",round(float(-t._volto(P,True).max()),2))
