import cv2, numpy as np, sys
D="C:/Users/maurizio.MAVIDA/Claude/experiments/leonardo-altalena/render/wt/flow/render/flow/"
def carica(p): return [cv2.imread(f"{D}{p}_{i:02d}.png").astype(np.float32) for i in range(12)]
for p in sys.argv[1:]:
    A=carica(p); h,w=A[0].shape[:2]
    pila=np.stack(A); lum=pila.mean(-1)
    # figura: riquadro spazzato da altalena e corde; fuori la camera ferma non deve cambiare nulla
    fig=np.zeros((h,w),bool); fig[:, int(w*.36):int(w*.82)]=True
    std=lum.std(0)
    fuori=~fig
    print(p,"fuori: std media %.3f, 99,9%% %.2f, max %.2f livelli"%(std[fuori].mean(),np.percentile(std[fuori],99.9),std[fuori].max()))
    res=[]; 
    for a,b in zip(A[:-1],A[1:]):
        ga,gb=[cv2.cvtColor(x.astype(np.uint8),cv2.COLOR_BGR2GRAY) for x in (a,b)]
        dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
        f=dis.calc(gb,ga,None)
        x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
        wa=cv2.remap(a,x+f[...,0],y+f[...,1],cv2.INTER_CUBIC)
        r=np.abs(wa-b).mean(-1)
        m=(np.hypot(f[...,0],f[...,1])>.4)&fig
        m=cv2.erode(m.astype(np.uint8),np.ones((7,7)))>0     # senza i bordi, dove il fondale si scopre
        res.append((r[m].mean(),np.percentile(r[m],99),(r[m]>12).mean()*100, np.hypot(f[...,0],f[...,1])[m].mean()))
    print("   dentro, per coppia (residuo medio, 99%, % pixel >12, moto px):"); [print("   %.2f  %.1f  %.2f  %.1f"%t) for t in res]
    print("   media",np.mean(res,0).round(2))
