# confronto: pennellate di erba e chiome ancorate al ciuffo oppure alla cella fissa del prato
import sys,glob,cv2,numpy as np; sys.path.insert(0,'src'); import finitura_pittorica as f
q=sorted(glob.glob('render/pittorico/mov_vento_[0-9][0-9].npz')); tar={}
A,B,R,M=[],[],[],[]
for p in q:
    T=f.Tavola(p); a=f.dipingi(T,tar); T.vento=0; b=f.dipingi(T,tar)
    s=lambda x:cv2.resize(x,(T.w//2,T.h//2),interpolation=3)
    A.append(s(a)); B.append(s(b)); R.append(s(f.vista(T.su(T.C),T.espo))); M.append(s(T.di('erba','foglie','fiori').astype(np.float32))>.9)
    cv2.imwrite(p.replace('.npz','.png'),(A[-1][...,::-1]*255).astype(np.uint8))
D=cv2.DISOpticalFlow_create(2); h,w=M[0].shape; yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
for i in range(1,len(q)):
    m=M[i]&M[i-1]; g=lambda X:np.abs(X[i]-X[i-1]).mean(-1)[m]*255
    e=lambda X:np.percentile(g(X),99)
    print(i,'medio: ciuffo %.2f cella %.2f render %.2f'%(g(A).mean(),g(B).mean(),g(R).mean()),'| 99o percentile: %.1f %.1f %.1f'%(e(A),e(B),e(R)))
