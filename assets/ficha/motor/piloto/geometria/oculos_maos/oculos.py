"""oculos.py: molde geral de oculos (dois aros, ponte, hastes ate a orelha), em px do corpo. medidas lidas na ficha -> ajuste 3D -> correcao por vista com teto."""
from ver import *
import json
from scipy.optimize import least_squares
AQ=gb.AQ; OM=AQ/'oculos_maos'; MED=json.load(open(OM/'medidas_oculos.json')); V4=['34frente','frente','perfil','34costas']
def tubo(C,r,nt,fecha=False,tampa=True):
    C=np.asarray(C,float); n=len(C); r=np.broadcast_to(r,n); T=(np.roll(C,-1,0)-np.roll(C,1,0)) if fecha else np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; ref=np.array([0,0,1.]) if abs(T[:,2]).max()<.9 else np.array([0,1.,0]); a=np.arange(nt)*2*np.pi/nt
    A=np.cross(T,ref); A/=np.linalg.norm(A,axis=1)[:,None]; B=np.cross(T,A); V=(C[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*A[:,None]+np.sin(a)[None,:,None]*B[:,None])).reshape(-1,3); F=[]
    for i in range(n if fecha else n-1):
        j=(i+1)%n
        for k in range(nt): l=(k+1)%nt; F+=[(i*nt+k,i*nt+l,j*nt+k),(i*nt+l,j*nt+l,j*nt+k)]
    if not fecha and tampa: V=np.vstack([V,C[0]-T[0]*r[0]*.6,C[-1]+T[-1]*r[-1]*.6]); a0,a1=n*nt,n*nt+1; F+=[(a0,(k+1)%nt,k) for k in range(nt)]+[(a1,(n-1)*nt+k,(n-1)*nt+(k+1)%nt) for k in range(nt)]
    return V,np.array(F)
def orienta(V,F): t=V[F]-V.mean(0); return F if np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()>0 else F[:,::-1]
class Oculos:
    def __init__(s,base,modelo):
        s.m=MED[base]; s.base=base; s.nome=modelo; s.c=gb.cameras(modelo); s.A=s.c['frente']['escala_px']; s.P,V,s.F,s.pf,s.D,s.K=gb.modelo(modelo); s.V=V; s.V0=V.copy()
        s.B={v:gb.base_camera(s.c[v]['yaw'],s.c[v]['pitch']) for v in VISTAS}
    def tela(s,X,v): Q=X@s.B[v].T; return np.c_[s.c[v]['cx']+Q[:,0],s.c[v]['cy']-Q[:,1]]
    def aro3(s,q,lado,n=96):
        a,y,z,r,psi,til=q; sg=-1 if lado=='e' else 1; h=np.array([1,0,-sg*np.tan(psi)]); h/=np.linalg.norm(h); u=np.array([0,np.cos(til),np.sin(til)]); t=np.arange(n)*2*np.pi/n; return np.array([sg*a,y,z])+r*np.cos(t)[:,None]*h+r*np.sin(t)[:,None]*u
    def caixa(s,X,v): U=s.tela(X,v); a,b=U.min(0),U.max(0); return np.r_[(a+b)/2,(b-a)/2]
    def ajusta(s):
        f=s.m['aro']['frente']; q0=np.array([(f['d'][0]-f['e'][0])/2,s.c['frente']['cy']-f['e'][1],22.,7.,.3,0.])
        def res(q): return np.concatenate([(s.caixa(s.aro3(q,l),v)-np.array(m))*[1,1,.7,1] for v in V4 for l,m in s.m['aro'][v].items()]+[[2*(q[4]-.3),4*q[5]]])
        o=least_squares(res,q0,loss='soft_l1',bounds=([5,150,5,4,0,-.3],[20,300,45,12,.6,.3])); s.q=o.x; s.q[2]+=np.clip(.25*s.folga(s.q),0,2); return s.q     # avanca um quarto do que entra na cabeca; o resto e recuo do rosto
    def folga(s,q):
        """quanto o aro e a ponte entram na cabeca (px): profundidade da cabeca de frente contra a do aro, no repouso"""
        i=s.P.index('pele_cabeca'); W=H=1200; z=6; t,b,d=gb.raster(gb.projeta(s.V*s.A,0,0,z,W/2,H/2+z*q[1]),s.F[s.pf==i],W,H); d=np.where(t>=0,d/z,-99); s.prof=lambda X:d[np.clip((H/2+z*q[1]-z*X[:,1]).astype(int),0,H-1),np.clip((W/2+z*X[:,0]).astype(int),0,W-1)]
        X=np.vstack([s.aro3(q,'e'),s.ponte(q)]); return float((s.prof(X)-X[:,2]).max())
    def ponte(s,q,n=17):
        a,y,z,r,psi,til=q; E=s.aro3(q,'e',720); f=s.m['ponte']['frente']; k=E[np.argmin(np.hypot(E[:,0]-E[:,0].max(),(E[:,1]-(s.c['frente']['cy']-f[0][1]))))]; alto=max(f[0][1]-min(p[1] for p in f),.6); t=np.linspace(-1,1,n); X=np.c_[-k[0]*t,k[1]+alto*(1-t**4),k[2]+1.2*(1-t**2)]; i=np.unique(s.F[s.pf==s.P.index('pele_cabeca')]); C=s.V0[i]*s.A; C=C[(np.abs(C[:,0])<1)&(np.abs(C[:,1]-X[n//2,1])<1.5)&(C[:,2]>0)]; b=max(C[:,2].max()+.2+s.m['traco']/2-k[2],1.2); X[:,2]=k[2]+b*(1-np.abs(t)**2.5); return X   # contorna a raiz do nariz
    def haste(s,q,n=40):
        E=s.aro3(q,'e',720); yt=q[1]+np.mean([s.m['aro'][v]['e'][1]-s.m['haste'][v][0][1] for v in V4]); k=E[E[:,0]<-q[0]]; k=k[np.abs(k[:,1]-yt).argmin()]; i=np.unique(s.F[s.pf==s.P.index('orelha_e')]); O=s.V[i]*s.A; topo=O[O[:,1]>np.percentile(O[:,1],92)].mean(0); fim=np.array([topo[0]*.5+O[:,0].max()*.5,topo[1]-.5,topo[2]-1.])
        t=np.linspace(0,1,n)[:,None]; C=k+(fim-k)*t; lar=np.interp(C[:,2],[fim[2],k[2]],[fim[0],k[0]]); C[:,0]=lar-1.6*np.sin(np.pi*t[:,0])      # leve arco para fora, como na dobradica
        # contorna a cabeca por fora
        i=np.unique(s.F[s.pf==s.P.index('pele_cabeca')]); X=s.V[i]*s.A
        for j,c in enumerate(C): k_=X[(np.abs(X[:,1]-c[1])<2)&(np.abs(X[:,2]-c[2])<2)]; C[j,0]=min(c[0],k_[:,0].min()-s.m['traco']*.75) if len(k_) else c[0]
        from scipy.ndimage import gaussian_filter1d as gf; C[1:-1,0]=np.minimum(gf(C[:,0],2,mode='nearest'),C[:,0]+.4)[1:-1]; return C
    def monta(s,q):
        rt=s.m['traco']/2; V=[];F=[];g=[];w=[];n=0
        def poe(X,T,grupo,t):
            nonlocal n; T=orienta(X,T); V.append(X);F.append(T+n);g.extend([grupo]*len(X));w.extend(t);n+=len(X)
        ea=s.aro3(q,'e'); X,T=tubo(ea,rt,12,True); H=s.haste(q); Y,U=tubo(H,rt*np.interp(np.linspace(0,1,len(H)),[0,.7,1],[1,1,.8]),12); th=np.r_[np.repeat(np.linspace(0,1,len(H)),12),0,1]; esp=np.array([-1,1,1])
        poe(X,T,0,np.zeros(len(X))); poe(Y,U,0,th); poe(X*esp,T[:,::-1],1,np.zeros(len(X))); poe(Y*esp,U[:,::-1],1,th); Z,W=tubo(s.ponte(q),rt,12); poe(Z,W,2,(Z[:,0]/np.abs(Z[:,0]).max()+1)/2)
        s.Vo,s.Fo,s.g,s.w=np.vstack(V),np.vstack(F).astype(np.int32),np.array(g),np.array(w)
        from scipy.spatial import cKDTree
        dd,s.perm=cKDTree(s.Vo*esp).query(s.Vo); assert dd.max()<1e-3; return s.Vo,s.Fo
    def avanca(s,q,o,Dh,teto=8.5,z=6):
        """por vista, leva cada aro na direcao da camera (invisivel naquela vista) ate sair da cabeca; ponte e raiz da haste acompanham"""
        i=np.unique(s.F[s.pf==s.P.index('pele_cabeca')]); Fc=s.F[s.pf==s.P.index('pele_cabeca')]-i[0]; r={}
        for v in V4[:3]:
            n=B2=s.B[v][2]; W=H=1500; X=s.V[i]*s.A+Dh[:,VISTAS.index(v)]; c=s.tela(np.array([[0,q[1],0]]),v)[0]
            U=lambda X:np.c_[(s.tela(X,v)-c)*z+W/2,X@n*z]
            t,b,d=gb.raster(U(X),Fc,W,H); d=np.where(t>=0,d/z,-99); p={}
            for g in(0,1):
                k0=np.argmax(s.g==g); O=(s.Vo+o[v])[k0:k0+96*12].reshape(96,12,3).mean(1); u=U(O).astype(int); f=d[u[:,1].clip(0,H-1),u[:,0].clip(0,W-1)]-O@n+.25
                if v=='perfil': f=f[np.abs(s.Vo[k0:k0+96*12:12,0])>q[0]-.6*q[3]]
                p[g]=0. if (v=='perfil' and g==1) else float(np.clip(f.max(),0,teto))
            m=np.where(s.g==0,p[0]*(1-s.w)**2,np.where(s.g==1,p[1]*(1-s.w)**2,p[0]*(1-s.w)+p[1]*s.w)); o[v]=o[v]+m[:,None]*n; r[v]=(round(p[0],1),round(p[1],1))
        return r
    def desloca(s,q,Dcab,teto):
        """por vista: cada aro anda (e estreita) ate a ficha, com teto; a haste solta-se ate a orelha, que anda com a cabeca. Dcab(v, X) = deslocamento da cabeca/orelha ali"""
        o={}
        for v in VISTAS:
            R,U=s.B[v][0],s.B[v][1]; M=s.m['aro'].get(v,{}); f={}
            for l in 'ed':
                X=s.aro3(q,l); b=s.caixa(X,v); m=M.get(l)
                if m is None: f[l]=None; continue
                d=np.array([m[0]-b[0],-(m[1]-b[1])]); d*=min(1,teto/(np.hypot(*d)+1e-9)); f[l]=(d,np.clip(m[2]/b[2],.8,1.25),np.clip(m[3]/b[3],.92,1.08),X.mean(0))
            if f['e'] is None and f['d'] is None: f['e']=f['d']=(np.zeros(2),1,1,np.zeros(3)); base=Dcab(v,np.array([[0,q[1],q[2]]]))[0]; f['e']=f['d']=(np.array([base@R,base@U]),1,1,np.zeros(3))
            for a,b in('ed','de'):
                if f[a] is None: f[a]=(f[b][0],1,1,s.aro3(q,a).mean(0))
            def anda(l,X): d,e,h,c=f[l]; Y=X-c; return np.outer(d[0]+(e-1)*(Y@R),R)+np.outer(d[1]+(h-1)*(Y@U),U)
            Z=np.zeros_like(s.Vo)
            for gi,l in((0,'e'),(1,'d')):
                k=s.g==gi; X=s.Vo[k]; w=s.w[k][:,None]; raiz=X[(s.w[k]==0)&(np.arange(k.sum())>=96*12)][:12].mean(0,keepdims=True); aro=np.arange(k.sum())<96*12; w=w*w*(3-2*w); fim=X[s.w[k]>.95].mean(0,keepdims=True); Z[k]=np.where(aro[:,None],anda(l,X),anda(l,raiz)*(1-w)+Dcab(v,fim)*w)
            k=s.g==2; X=s.Vo[k]; w=s.w[k][:,None]; Z[k]=anda('e',X[[0]]*0+X[s.w[k].argmin()])*(1-w)+anda('d',X[[0]]*0+X[s.w[k].argmax()])*w; o[v]=Z
        return o
