"""Ajuste das pecas contra os mapas de regioes das vistas.
Energia: E = soma_k |G*(R_k - T_k)|^2 (R, T: rotulos da peca k no render e no alvo; G: gaussiana). O gradiente de forma e exato na borda visivel:
em cada par de pixels vizinhos com pecas diferentes a (na frente) e b, mover a borda de a para fora muda E em f = B_a - B_b, com B = G*G*(R-T). f vai para os vertices do triangulo da frente (e, na mascara do cabelo, para phi).
Passo: Adam uniforme por componente sobre deslocamento pre-condicionado por (I + lam L)^-1, simetrizado."""
import sys,json,time,numpy as np,scipy.sparse as sp
from scipy.sparse.linalg import splu
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from nucleo import *
from rotulos import config,alvo,VISTAS
SS=2
def alvo_liso(L,k,s=.55):
    """rotulos em k x a resolucao, com contorno sem degraus (vota com gaussiana)"""
    ids=np.unique(L); H,W=L.shape; best=np.full((H*k,W*k),-1.); out=np.zeros((H*k,W*k),int); P=2
    for i in ids:
        m=np.pad((L==i).astype(np.float32),P,mode='edge'); u=nd.gaussian_filter(np.kron(m,np.ones((k,k),np.float32)),s*k)[P*k:-P*k,P*k:-P*k]; w=u>best; best[w]=u[w]; out[w]=i
    return out
def laplaciano(n,F):
    i=np.r_[F[:,0],F[:,1],F[:,2]]; j=np.r_[F[:,1],F[:,2],F[:,0]]; A=sp.coo_matrix((np.ones(len(i)),(i,j)),(n,n)).tocsr(); A=((A+A.T)>0).astype(float); d=np.asarray(A.sum(1)).ravel(); return (sp.diags(np.ones(n))-sp.diags(1/d)@A).tocsc(),A
class Cena:
    def __init__(s,nome,vistas=VISTAS,ss=SS,cfg=None):
        s.cfg=cfg or config(nome); s.ss=ss; s.V0,s.F,s.pv,s.pf,s.cv,s.perm=modelo(s.cfg); s.P=s.cfg['pecas_lista']; s.vistas=list(vistas); s.nc=s.cv.max()+1
        s.cam={v:np.array([c[0],s.cfg['inclinacao'],1.0,c[1],c[2]],float) for v,c in s.cfg['cameras'].items()}; s.T={};s.M={}
        for v in VISTAS: L,M=alvo(s.cfg,v); s.M[v]=M; s.Tc=getattr(s,'Tc',{}); s.Tc[v]=L; s.T[v]=alvo_liso(s.funde(L),ss)
        s.masc=[s.P.index(p) for p in s.cfg.get('mascara',{})]; s.phi=np.ones(len(s.V0)); s.fm=np.isin(s.pf,s.masc); s.vm=np.isin(s.pv,s.masc)
        s.esc=rigidez(s.cfg); s.K=len(s.P); s.cp=np.array([s.pv[s.cv==c][0] for c in range(s.nc)])
        i=s.F; A=sp.coo_matrix((np.ones(6*len(i)),(np.r_[i[:,0],i[:,1],i[:,2],i[:,1],i[:,2],i[:,0]],np.r_[i[:,1],i[:,2],i[:,0],i[:,0],i[:,1],i[:,2]])),(len(s.V0),)*2).tocsr(); A.data[:]=1; e=np.array(A.nonzero()).T; l=np.linalg.norm(s.V0[e[:,0]]-s.V0[e[:,1]],axis=1); s.h=np.bincount(s.cv[e[:,0]],l,s.nc)/np.bincount(s.cv[e[:,0]],minlength=s.nc)
        A=sp.coo_matrix((np.clip((s.h[s.cv[e[:,0]]]/l)**2,.2,30),(e[:,0],e[:,1])),A.shape).tocsr(); s.A=A; s.D=np.asarray(A.sum(1)).ravel(); s.L=(sp.diags(s.D)-A).tocsc()   # aresta curta = rigida: suavizacao uniforme em px
        s.fi=np.array([next((f for k,f in s.cfg.get('fino',{}).items() if s.P[c].startswith(k)),1.) for c in s.cp]); s.fixo={'frente','costas'}; s.grp=[]
        for g in s.cfg.get('pose_grupos',[]):             # pose assimetrica: polinomio em y, por membro inteiro (nao muda a forma)
            q=lambda l:np.isin(s.pv,[i for i,p in enumerate(s.P) if any(p.startswith(x) for x in g) and p.endswith(l)]); e,dd=q('_e'),q('_d'); y=s.V0[:,1]; m=e|dd; u=(y-y[m].max())/(y[m].min()-y[m].max()); s.grp.append((e,dd,np.c_[np.ones(len(y)),u,u*u]))
        s.pose=np.zeros((len(s.grp),3,3)); 
        for i,c in enumerate(s.cfg.get('pose_inicial',[])): s.pose[i,0]=c
    def funde(s,L):
        L=L.copy()
        for a,b in s.cfg.get('decalques',{}).items(): L[L==s.P.index(a)]=s.P.index(b[0])
        return L
    def viscoso(s,lam0,dt=.12):
        """amortece ondas do deslocamento menores que lam0 (px)"""
        e=1.5*(2*np.pi*s.h/(lam0*s.fi))**2; e=dt/np.maximum(e,1e-3)**2; Q=s.L@sp.diags(1.0*np.ones(len(s.V0)))@s.L; return splu((sp.identity(len(s.V0))+sp.diags(e[s.cv])@Q).tocsc())
    def precond(s,ell):
        """ell: comprimento de suavizacao em px, por componente ou unico"""
        lam=(ell*s.fi/s.h)**2/2; return splu((sp.identity(len(s.V0))+sp.diags(lam[s.cv])@s.L).tocsc())
    def render(s,X,v,phi=None,ss=None,cam=None,extra=False):
        k=ss or s.ss; H,W=s.M[v].shape; g,p,e,cx,cy=s.cam[v] if cam is None else cam; U=projeta(X,g,p,e,cx,cy)*k; t,b,d=raster(U,s.F,W*k,H*k,s.phi if phi is None else phi); R=np.where(t>=0,s.pf[t],-1)
        return (R,t,b,d,U) if extra else R
    def forcas(s,X,v,sig,pbg=1.0,Xmask=None):
        """devolve E, gradiente em X (n,3) no espaco do corpo, gradiente em phi, gradiente da camera (g,p,cx,cy)"""
        k=s.ss; R,t,b,d,U=s.render(X,v,extra=True); T=s.T[v]; H,W=T.shape; K=s.K+1; ig=T==-2; R1=np.where(R<0,s.K,R); T1=np.where(T<0,s.K,T); T1=np.where(ig,R1,T1); E=0; B={}
        ids=np.unique(np.r_[np.unique(R1),np.unique(T1)]); m=int(4*max(sig)*k)+2
        for i in ids:
            D=(R1==i).astype(np.float32)-(T1==i); y,x=np.nonzero(D); 
            if len(y)==0: B[i]=None; continue
            y0,y1,x0,x1=max(0,y.min()-m),min(H,y.max()+m),max(0,x.min()-m),min(W,x.max()+m); q=D[y0:y1,x0:x1]; w=pbg if i==s.K else 1.; Z=0
            for sg,ws in zip(sig,(1.,.35,.15)): a=nd.gaussian_filter(q,sg*k*1.414,mode='constant',truncate=3); E+=ws*w*float((a*q).sum())/k**2; Z=Z+ws*w*a
            B[i]=(y0,y1,x0,x1,Z)
        BB=np.zeros((K,H,W),np.float32)
        for i,z in B.items():
            if z: BB[i,z[0]:z[1],z[2]:z[3]]=z[4]
        n=len(X); G=np.zeros((n,2)); gphi=np.zeros(n); g,p,e,cx,cy=s.cam[v]; dp=np.where(t>=0,d,-1e9); yy,xx=np.mgrid[:H,:W]
        tm=None
        if len(s.masc):
            Fm=s.F[s.fm]; idf=np.where(s.fm)[0]; tt,bb,dd=raster(U,Fm,W,H); tm=np.where(tt>=0,idf[tt],-1)
        for ax in (0,1):
            a=(slice(None),slice(None,-1)) if ax==0 else (slice(None,-1),slice(None)); c=(slice(None),slice(1,None)) if ax==0 else (slice(1,None),slice(None))
            ra,rc=R1[a],R1[c]; y,x=np.nonzero(ra!=rc); 
            for s1,(P1,P2) in ((1,(a,c)),(-1,(c,a))):       # P1 = lado da frente
                Ya,Xa,Yc,Xc=yy[P1][y,x],xx[P1][y,x],yy[P2][y,x],xx[P2][y,x]; fr=dp[Ya,Xa]>dp[Yc,Xc]; Ya,Xa,Yc,Xc=Ya[fr],Xa[fr],Yc[fr],Xc[fr]
                la,lc=R1[Ya,Xa],R1[Yc,Xc]; f=.5*(BB[la,Ya,Xa]+BB[la,Yc,Xc]-BB[lc,Ya,Xa]-BB[lc,Yc,Xc]); tr=t[Ya,Xa]; w=b[Ya,Xa]
                if tm is not None:                           # borda de recorte: a superficie do cabelo continua do outro lado
                    M=s.fm[tr]&(tm[Yc,Xc]>=0)&(dd[Yc,Xc]>dp[Yc,Xc])
                    if M.any():
                        for j in range(3): gphi+=np.bincount(s.F[tr[M],j],f[M]*w[M,j],n)+np.bincount(s.F[tm[Yc[M],Xc[M]],j],f[M]*bb[Yc[M],Xc[M],j],n)
                    f=np.where(M,0,f)
                for j in range(3): G[:,ax]+=np.bincount(s.F[tr,j],s1*f*w[:,j],n)
        G/=k; gphi/=k; bc=base_camera(g,p); GX=e*(np.outer(G[:,0],bc[0])-np.outer(G[:,1],bc[1]))
        q=X@bc.T; gr=np.radians(1); xr,yr,zz=q.T; cg,sg=np.cos(np.radians(g)),np.sin(np.radians(g)); zr=-X[:,0]*sg+X[:,2]*cg; dx=zr; dy=xr*np.sin(np.radians(p))   # d/dguinada
        gc=np.array([gr*e*((G[:,0]*dx).sum()+(G[:,1]*dy).sum()),gr*e*(G[:,1]*zz).sum(),G[:,0].sum(),G[:,1].sum()]); return E,GX,gphi,gc
    # --- phi inicial por voto das vistas
    def votos(s,X,vistas=None,peso=None):
        for p,c in s.cfg.get('mascara',{}).items():
            i=s.P.index(p); nao=[s.P.index(q) if q else -1 for q in c['nao']]; iv=np.where(s.pv==i)[0]; ff=s.F[s.pf==i]; N=normais(X,ff); S=np.zeros(len(X)); Wt=np.zeros(len(X))+1e-6
            for v in vistas or s.vistas:
                T=s.T[v]; H,W=T.shape; g,pp,e,cx,cy=s.cam[v]; U=projeta(X,g,pp,e,cx,cy)*s.ss; t,b,d=raster(U,ff,W,H); a=T==i; z=np.isin(T,nao); sd=(nd.distance_transform_edt(~z)-nd.distance_transform_edt(~a))/s.ss; sd=np.clip(sd/2,-6,6)   # >0 = cabelo
                x=np.clip(U[iv,0].astype(int),0,W-1); y=np.clip(U[iv,1].astype(int),0,H-1); vis=(d[y,x]<U[iv,2]+1.5*s.ss); w=np.clip(N[iv]@base_camera(g,pp)[2],0,1)**2*vis*(peso or {}).get(v,1); S[iv]+=w*sd[y,x]; Wt[iv]+=w
            f=S/Wt; f[iv]=np.where(Wt[iv]>.02,f[iv],0); w=(Wt>.02).astype(float); w[s.pv!=i]=0; M=(sp.diags(w+1e-4)+.02*s.L@s.L).tocsc(); r=splu(M).solve(w*f+1e-4*3*(s.pv==i)); r=.5*(r+r[s.perm]); s.phi[iv]=r[iv]+1e-3
    def desl_pose(s):
        D=np.zeros_like(s.V0)
        for (e,d,B),c in zip(s.grp,s.pose): D[d]+=B[d]@c; D[e]+=(B[e]@c)*[1,-1,-1]
        return D
    def grad_pose(s,G): return np.array([B[d].T@G[d]+B[e].T@(G[e]*[1,-1,-1]) for e,d,B in s.grp])
    def fora(s,X):
        """empurra a peca de fora para nao entrar na de dentro (margem ao longo da normal de dentro)"""
        G=np.zeros_like(X); 
        for a,b,m in s.cfg.get('fora',[]):
            ia,ib=s.P.index(a),s.P.index(b); va=np.where((s.pv==ia)&(s.phi>-1))[0]; vb=np.where(s.pv==ib)[0]; N=normais(X,s.F[s.pf==ib]); dd,j=cKDTree(X[vb]).query(X[va],distance_upper_bound=12); ok=np.isfinite(dd); va,j=va[ok],vb[j[ok]]
            h=((X[va]-X[j])*N[j]).sum(1); e=np.maximum(m-h,0); e[e>8]=0; G[va]-=e[:,None]*N[j]; Q=.5*e[:,None]*N[j]
            for z in range(3): G[:,z]+=np.bincount(j,Q[:,z],len(X))
        return G
    def ious(s,X,ss=4,phi=None):
        out={}
        for v in s.vistas:
            R=s.render(X,v,phi,ss=ss); H,W=s.M[v].shape; m=s.M[v]; a=(R>=0).reshape(H,ss,W,ss).mean((1,3))>.5; L=s.T1[v]; r=R.reshape(H,ss,W,ss).transpose(0,2,1,3).reshape(H,W,-1); q=np.sort(r,-1)[...,ss*ss//2]; ok=L>=0
            out[v]=[round(100*(a&m).sum()/(a|m).sum(),2),round(100*(q[ok]==L[ok]).mean(),2)]
        return out
def otimiza(s,X,etapas,camlr=(.05,.02,.05,.05),livre_cam=True,tmax=1e9,log=print,asym=0.,salva=None,Xref=None,mu=0.0):
    s.T1={v:s.funde(s.Tc[v]) for v in VISTAS}; Xref=X.copy() if Xref is None else Xref; t0=time.time(); hist=[]
    S=X-s.V0-s.desl_pose()
    for (nit,ell,sig,lr,pbg,visc) in etapas:
        p1=np.zeros_like(s.pose); p2=np.zeros((len(s.pose),1,1)); X=s.V0+S+s.desl_pose()
        M=s.precond(ell); VS=s.viscoso(visc); s.votos(X); m1=np.zeros_like(X); m2=np.zeros(s.nc); c1={v:np.zeros(4) for v in s.vistas}; c2={v:np.zeros(4) for v in s.vistas}; f1=np.zeros(len(X)); f2=0
        for it in range(nit):
            G=np.zeros_like(X); gp=np.zeros(len(X)); E=0; dp=0; q=min(1,(nit-it)/(.3*nit)); b=.9
            for v in s.vistas:
                e,gx,gf,gc=s.forcas(X,v,sig,pbg); E+=e; G+=gx; gp+=gf
                if livre_cam: c1[v]=b*c1[v]+(1-b)*gc; c2[v]=.99*c2[v]+.01*gc**2; st=np.array(camlr)*q*(c1[v]/(1-b**(it+1)))/(np.sqrt(c2[v]/(1-.99**(it+1)))+1e-9); s.cam[v][[0,3,4]]-=st[[0,2,3]]*[v not in s.fixo,1,1]; dp+=st[1]/len(s.vistas)*('pitch' not in s.fixo)
            if livre_cam:
                for v in s.cam: s.cam[v][1]-=dp
            G+=1.2*s.fora(X)
            if len(s.pose): gq=s.grad_pose(G); p1=b*p1+(1-b)*gq; p2=.98*p2+.02*(gq**2).max((1,2),keepdims=True); s.pose-=lr*.6*q*(p1/(1-b**(it+1)))/(np.sqrt(p2/(1-.98**(it+1)))+1e-3)
            if mu: G+=mu*(s.L@S)*s.esc[s.cv][:,None]
            Gm=G[s.perm]*[-1,1,1]; G=.5*(G+Gm)+asym*.5*(G-Gm)
            g=M.solve(M.solve(G)); m1=b*m1+(1-b)*g; n2=np.bincount(s.cv,(g**2).sum(1),s.nc)/np.bincount(s.cv); n2=np.maximum.reduceat(np.r_[(g**2).sum(1)],np.r_[0,np.where(np.diff(s.cv))[0]+1]); m2=.98*m2+.02*np.maximum(n2,.03*n2.max())
            S=S-lr*q*(m1/(1-b**(it+1)))/(np.sqrt(m2/(1-.98**(it+1)))[s.cv][:,None]+1e-3); S=VS.solve(S); X=s.V0+S+s.desl_pose()
            if len(s.masc):
                gp=.5*(gp+gp[s.perm]); gg=Mf(s,gp); f1=b*f1+(1-b)*gg; f2=.98*f2+.02*(gg**2).max(); s.phi=s.phi-.04*q*(f1/(1-b**(it+1)))/(np.sqrt(f2/(1-.98**(it+1)))+1e-3)*s.vm
            hist.append(E)
            if it%25==0 or it==nit-1: log(f'{time.time()-t0:.0f}s ell={np.max(ell)} it={it} E={E:.1f} cam '+' '.join(f'{s.cam[v][0]:.1f}' for v in s.vistas)+f' p={s.cam["frente"][1]:.2f}')
            if salva and it%50==49: salva(X)
        log(json.dumps(s.ious(X)))
        if salva: salva(X)
    return X
_mf={}
def Mf(s,g):
    if id(s) not in _mf: _mf[id(s)]=splu((sp.identity(len(s.V0))+1.0*s.L).tocsc())
    return _mf[id(s)].solve(g)
