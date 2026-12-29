import sys, glob, cv2, numpy as np
sys.path.insert(0,'src'); import finitura_pittorica as f
pre=sys.argv[1]
S=[];R=[];M=[]
for p in sorted(glob.glob(f'render/pittorico/{pre}_[0-9][0-9].npz')):
    T=f.Tavola(p); h,w=T.h//2,T.w//2
    R.append(cv2.resize(f.vista(T.C,T.espo),(w,h)))
    m=T.di('pelle','felpa','ricci','pantaloni','scarpe','unghie','occhio','bocca','ciglia','corda')
    sed=np.zeros_like(m)
    M.append(cv2.resize(m.astype(np.uint8),(w,h),interpolation=0)>0)
    S.append(cv2.imread(p.replace('.npz','.png')).astype(np.float32)[...,::-1]/255)
D=cv2.DISOpticalFlow_create(2)
O=[]
for r in R:
    # confronto: filtro a pennellate ancorate allo schermo, uguale per tutti i pixel
    O.append(cv2.stylization((r*255).astype(np.uint8),sigma_s=40,sigma_r=.35).astype(np.float32)/255)
tot=[]
yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
for i in range(1,len(S)):
    fuori=~(cv2.dilate((M[i]|M[i-1]).astype(np.uint8),np.ones((25,25)))>0)
    fl=D.calc((R[i].mean(-1)*255).astype(np.uint8),(R[i-1].mean(-1)*255).astype(np.uint8),None)
    w1=lambda x:cv2.remap(x,xx+fl[...,0],yy+fl[...,1],1)
    d=cv2.erode((M[i]&(w1(M[i-1].astype(np.float32))>.9)).astype(np.uint8),np.ones((3,3)))>0
    g=lambda a,b,q:np.abs(a-b).mean(-1)[q].mean()*255
    tot.append([g(X[i],X[i-1],fuori) for X in (S,R,O)]+[g(X[i],w1(X[i-1]),d) for X in (S,R,O)])
    print(i, 'spost %.1f px'%np.hypot(fl[...,0],fl[...,1])[M[i]].mean(), 'fondo: dipinto %.2f render %.2f'%(g(S[i],S[i-1],fuori),g(R[i],R[i-1],fuori)), 'figura compensata: dipinto %.2f render %.2f'%(g(S[i],w1(S[i-1]),d),g(R[i],w1(R[i-1]),d)))

print('medie: fondo dipinto/render/filtro, figura dipinto/render/filtro', np.round(np.mean(tot,0),2))
