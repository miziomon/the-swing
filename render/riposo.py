import sys,numpy as np
sys.path.insert(0,"src")
import leonardo, sorriso
t,_=leonardo.testa_pronta()
f=lambda P:-t._volto(P,True)
for n,V,F,o,S in sorriso.pezzi(t):
    r=[("riposo",V)]+[(b,V+S[f"bocca_{b}_sx"]+S[f"bocca_{b}_dx"]-2*V) for b in ("scoperta","felice","risata","gioia")]
    print(n,{k:(round(float(f(P).min()),2), P[f(P).argmin()].round(1).tolist()) for k,P in r})
