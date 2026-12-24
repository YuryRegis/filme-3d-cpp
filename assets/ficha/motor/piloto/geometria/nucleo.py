"""Nucleo: rasterizador (C, z-buffer), camera ortografica e malhas-modelo por peca.
Camera: xr = x cos g + z sin g ; zr = -x sin g + z cos g ; tela x = cx + s*xr ; tela y = cy - s*(y cos p - zr sin p) ; perto = zr cos p + y sin p (p>0 = olhando de cima)."""
import ctypes,subprocess,json,numpy as np
from pathlib import Path
AQ=Path(__file__).resolve().parent
def _lib():
    so=AQ/'raster.dylib'; c=AQ/'raster.c'
    if not so.exists() or so.stat().st_mtime<c.stat().st_mtime: subprocess.run(['clang','-O3','-ffast-math','-shared','-fPIC',str(c),'-o',str(so)],check=True)
    L=ctypes.CDLL(str(so)); return L
_L=_lib(); _p=lambda a,t:a.ctypes.data_as(ctypes.POINTER(t))
def raster(U,F,W,H,phi=None):
    U=np.ascontiguousarray(U,np.float64); F=np.ascontiguousarray(F,np.int32); tri=np.empty(W*H,np.int32); bar=np.zeros((W*H,3),np.float32); dep=np.empty(W*H,np.float32)
    ph=None if phi is None else np.ascontiguousarray(phi,np.float64)
    _L.raster(_p(U,ctypes.c_double),_p(F,ctypes.c_int),len(F),None if ph is None else _p(ph,ctypes.c_double),W,H,_p(tri,ctypes.c_int),_p(bar,ctypes.c_float),_p(dep,ctypes.c_float))
    return tri.reshape(H,W),bar.reshape(H,W,3),dep.reshape(H,W)
def base_camera(g,p):
    """linhas: direita, cima, para a camera (no espaco do corpo)"""
    g,p=np.radians(g),np.radians(p); c,s,C,S=np.cos(g),np.sin(g),np.cos(p),np.sin(p)
    return np.array([[c,0,s],[s*S,C,-c*S],[-s*C,S,c*C]])
def projeta(X,g,p,s,cx,cy):
    Q=X@base_camera(g,p).T; return np.c_[cx+s*Q[:,0],cy-s*Q[:,1],s*Q[:,2]]
# ---------- malhas-modelo (px da vista de frente; x = x_img - eixo, y = sola - y_img, z = frente)
def ico(n):
    t=(1+5**.5)/2; V=[(-1,t,0),(1,t,0),(-1,-t,0),(1,-t,0),(0,-1,t),(0,1,t),(0,-1,-t),(0,1,-t),(t,0,-1),(t,0,1),(-t,0,-1),(-t,0,1)]
    F=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
    V=[np.array(v)/np.linalg.norm(v) for v in V]
    for _ in range(n):
        m={}; G=[]
        def mid(a,b):
            k=(min(a,b),max(a,b))
            if k not in m: q=V[a]+V[b]; V.append(q/np.linalg.norm(q)); m[k]=len(V)-1
            return m[k]
        for a,b,c in F: x,y,z=mid(a,b),mid(b,c),mid(c,a); G+=[(a,x,z),(b,y,x),(c,z,y),(x,y,z)]
        F=G
    return np.array(V),np.array(F)
def _interp(K,n):
    from scipy.interpolate import PchipInterpolator as P
    K=np.array(K,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K[:,:3],axis=0),axis=1))]+np.arange(len(K))*1e-6; return P(d,K)(np.linspace(0,d[-1],n))
def tubo(K,nt,nr,eixo='y',exp=2.0,tampa=3):
    """K: [cx,cy,cz,r1,r2,(inclina)] por anel. eixo y: aneis no plano xz (r1=x,r2=z), inclina = dy por unidade de z. eixo z: aneis no plano xy (r1=x,r2=y). eixo 'arco': r1 no plano do arco, r2 fora"""
    K=[list(k)+[0]*(6-len(k)) for k in K]; R=_interp(K,nr); th=np.arange(nt)*2*np.pi/nt; co,si=np.cos(th),np.sin(th); sg=lambda a:np.sign(a)*np.abs(a)**(2/exp); co,si=sg(co),sg(si)
    A=[]
    def anel(r,f):
        c=r[:3]
        if eixo=='y': return np.c_[c[0]+f*r[3]*co,c[1]+f*r[4]*si*r[5],c[2]+f*r[4]*si]
        if eixo=='x': return np.c_[c[0]+0*co,c[1]+f*r[3]*co,c[2]+f*r[4]*si]
        if eixo=='z': return np.c_[c[0]+f*r[3]*co,c[1]+f*r[4]*si,c[2]+0*co]
    if eixo=='arco':
        T=np.gradient(R[:,:3],axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; B=np.array([0,0,1.]); 
        for r,t in zip(R,T): n=np.cross(t,B); n/=np.linalg.norm(n); b=np.cross(n,t); A.append(r[:3]+np.outer(r[3]*co,n)+np.outer(r[4]*si,b))
        c0,c1=R[0,:3],R[-1,:3]; ini=[c0+(A[0]-c0)*f for f in np.linspace(0,1,tampa+1)[1:-1]]; fim=[c1+(A[-1]-c1)*f for f in np.linspace(1,0,tampa+1)[1:-1]]
    else:
        A=[anel(r,1) for r in R]; ini=[anel(R[0],f) for f in np.linspace(0,1,tampa+1)[1:-1]]; fim=[anel(R[-1],f) for f in np.linspace(1,0,tampa+1)[1:-1]]
    G=np.array(ini+A+fim); m=len(G); V=np.vstack([G.reshape(-1,3),R[0,:3],R[-1,:3]]); i0,i1=m*nt,m*nt+1; F=[]
    for a in range(m-1):
        for b in range(nt): p,q=a*nt+b,a*nt+(b+1)%nt; F+=[(p,q,p+nt),(q,q+nt,p+nt)]
    for b in range(nt): F+=[(i0,(b+1)%nt,b),(i1,(m-1)*nt+b,(m-1)*nt+(b+1)%nt)]
    return V,np.array(F)
def orienta(V,F):
    a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; return F if np.einsum('ij,ij->i',a,np.cross(b,c)).sum()>0 else F[:,::-1]
def componente(d):
    if d['t']=='elips':
        V,F=ico(d.get('n',3)); V=V*d['r']
        if 'giro_z' in d: a=np.radians(d['giro_z']); V=V@np.array([[np.cos(a),np.sin(a),0],[-np.sin(a),np.cos(a),0],[0,0,1]])
        V=V+d['c']
        for b in d.get('calombos',[]): c=np.array(b['c']); w=np.exp(-(((V-c)/b['s'])**2).sum(1)); V=V+w[:,None]*np.array(b['d'])
    else: V,F=tubo(d['k'],d['nt'],d['nr'],d['t'],d.get('exp',2.0),d.get('tampa',3))
    return V,orienta(V-V.mean(0),F)
def normais(V,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
    for k in range(3): 
        for j in range(3): N[:,j]+=np.bincount(F[:,k],n[:,j],len(V))
    return N/(np.linalg.norm(N,axis=1)[:,None]+1e-12)
def rigidez(cfg):
    P=cfg['pecas_lista']; o=[]; R=cfg.get('rigidez',{})
    for p in P:
        for d in cfg['formas'].get(p[:-2]+'_e' if p.endswith('_d') else p,[]): o.append(d.get('rig',next((f for k,f in R.items() if p.startswith(k)),1.)))
    return np.array(o,float)
def modelo(cfg):
    """monta todas as pecas (as _d sao o espelho das _e). devolve V,F,peca do vertice,peca da face,comp do vertice,permutacao espelho"""
    from scipy.spatial import cKDTree
    P=cfg['pecas_lista']; Vs,Fs,pv,pf,cv=[],[],[],[],[]; n=0; nc=0
    for i,p in enumerate(P):
        e=p.endswith('_d'); q=p[:-2]+'_e' if e else p
        for d in cfg['formas'].get(q,[]):
            V,F=componente(d)
            if e: V=V*[-1,1,1]; F=F[:,::-1]
            Vs.append(V);Fs.append(F+n);pv+=[i]*len(V);pf+=[i]*len(F);cv+=[nc]*len(V);n+=len(V);nc+=1
    V=np.vstack(Vs);F=np.vstack(Fs).astype(np.int32);pv,pf,cv=map(np.array,(pv,pf,cv))
    esp=[P.index(p[:-2]+('_d' if p.endswith('_e') else '_e')) if p[-2:] in('_e','_d') else i for i,p in enumerate(P)]; perm=np.zeros(n,int); err=0
    for i in range(len(P)):
        a=np.where(pv==i)[0]; b=np.where(pv==esp[i])[0]
        if len(a): d,j=cKDTree(V[b]*[-1,1,1]).query(V[a]); perm[a]=b[j]; err=max(err,d.max())
    assert err<1e-3,('modelo nao simetrico',err); return V,F,pv,pf,cv,perm
