"""Ajuste dos moldes parametricos (moldes.py): a forca de borda exata (ajuste.Cena.forcas) desce para os parametros por J^T, com J por diferencas finitas (refeito a cada 'cada' passos).
uso: ajuste_m.py <nome> --saida estado [--de estado] [--n 120] [--sig 1.2,4] [--sem vista] [--sem_cam] [--prior .15]"""
import argparse,pickle,sys
from ajuste import *
from moldes import Corpo
class CenaM(Cena):
    def __init__(s,nome,vistas=VISTAS,ss=2,cfg=None):
        s.cfg=cfg or config(nome); s.ss=ss; s.vistas=list(vistas); s.C=Corpo(s.cfg); C=s.C; s.P=C.P; s.K=len(s.P); s.F,s.pv,s.pf,s.cv=C.F,C.pv,C.pf,C.cv; s.th=C.th0.copy(); s.phi=None; s.masc=[]; s.fm=np.zeros(len(s.F),bool); s.fixo={'frente','costas'}; s.T={};s.M={};s.Tc={}
        for v in VISTAS: L,M=alvo(s.cfg,v); s.M[v]=M; s.Tc[v]=L; s.T[v]=alvo_liso(s.funde(L),ss)
        s.T1={v:s.funde(s.Tc[v]) for v in VISTAS}; s.cam={v:np.array([c[0],s.cfg['inclinacao'],1.0,c[1],c[2]],float) for v,c in s.cfg['cameras'].items()}
        V=C.monta(s.th); s.grp=[]; s.chao=[]; s.sap=np.isin(s.pv,[i for i,p in enumerate(s.P) if p.startswith('sapato')]); s.g0={v:c[0] for v,c in s.cam.items()}      # pe no chao: a pose nao levanta nem estica calcado
        for g in s.cfg.get('pose_grupos',[]):
            q=lambda l:np.isin(s.pv,[i for i,p in enumerate(s.P) if any(p.startswith(x) for x in g) and p.endswith(l)]); e,d=q('_e'),q('_d'); m=e|d; s.grp.append((e,d,V[m,1].max(),V[m,1].min())); s.chao.append(any(x.startswith('sapato') for x in g))
        s.pose=np.array(s.cfg.get('pose_inicial') or np.zeros((len(s.grp),3,3)),float)
    def funde(s,L):
        L=L.copy()
        for a,b in s.cfg.get('junta',{}).items(): L[L==s.P.index(a)]=s.P.index(b)
        return L
    def base(s,V,g): e,d,y1,y0=g; u=np.where(s.sap,1.,np.clip((V[:,1]-y1)/(y0-y1),0,1)); return np.c_[np.ones(len(u)),u,u*u]
    def X(s,th=None):
        V=s.C.monta(s.th if th is None else th); D=np.zeros_like(V)
        for g,c in zip(s.grp,s.pose): B=s.base(V,g); D[g[1]]+=B[g[1]]@c; D[g[0]]+=(B[g[0]]@c)*[1,-1,-1]
        s.V=V; return V+D
    def grad_pose(s,G): return np.array([(lambda B:B[g[1]].T@G[g[1]]+B[g[0]].T@(G[g[0]]*[1,-1,-1]))(s.base(s.V,g)) for g in s.grp])
def teto_pose(s):
    """config 'pose_teto': deslocamento maximo (px, por eixo) da pose assimetrica de cada grupo"""
    U=np.array([[1,u,u*u] for u in np.linspace(0,1,9)])
    for i,c in enumerate(s.chao):
        if c: s.pose[i][:,1]=0
    for i,t in enumerate(s.cfg.get('pose_teto',[])): m=np.abs(U@s.pose[i]).max(0); s.pose[i]*=np.minimum(1,t/np.maximum(m,1e-9))
def teto_guinada(s):
    """a guinada fica a ate 'teto_guinada' graus da vista nominal (0, 28, 90, 127, 180): alem disso ela so compensa forma errada"""
    t=s.cfg.get('teto_guinada',7.); N={'34frente':28.,'perfil':90.,'34costas':127.,'frente':0.,'costas':180.}
    for v,c in s.cam.items(): n=N[v]*(-1 if v=='34frente' and s.g0[v]<0 else 1); c[0]=np.clip(c[0],n-t,n+t)
def suaviza(s,u):
    """gradiente de soma (desvio[i]-desvio[i+1])^2 ao longo de cada vetor de parametros: deixa transladar, segura ondulacao"""
    g=np.zeros_like(u)
    for i,k,sh,a,b in s.C.ix:
        if len(sh)<1 or sh[0]<3 or k.startswith('borda'): continue
        q=u[a:b].reshape(sh[0],-1); e=(s.C.esc[a:b].reshape(sh[0],-1)>0).astype(float); d=np.diff(q,axis=0)*e[1:]*e[:-1]; h=np.zeros_like(q); h[:-1]-=d; h[1:]+=d; g[a:b]=h.ravel()
    return g
def ajusta(s,n,sig,lr=1.,prior=.15,suave=2.,livre_cam=True,cada=8,log=print,pbg=1.):
    esc,t0,C=s.C.esc,time.time(),s.C; ref=C.th0; m1=np.zeros_like(s.th);m2=np.zeros_like(s.th);p1=np.zeros_like(s.pose);p2=np.zeros((len(s.pose),1,1));c1={v:np.zeros(4) for v in s.vistas};c2={v:np.zeros(4) for v in s.vistas};b=.9
    for it in range(n):
        X=s.X(); G=np.zeros_like(X); E=0; q=min(1,(n-it)/(.35*n)); dp=0
        for v in s.vistas:
            e,gx,_,gc=s.forcas(X,v,sig,pbg); E+=e; G+=gx
            if livre_cam:
                c1[v]=b*c1[v]+(1-b)*gc; c2[v]=.98*c2[v]+.02*gc**2; st=np.array([.05,.02,.05,.05])*q*(c1[v]/(1-b**(it+1)))/(np.sqrt(c2[v]/(1-.98**(it+1)))+1e-9); s.cam[v][[0,3,4]]-=st[[0,2,3]]*[v not in s.fixo,1,1]; dp+=st[1]/len(s.vistas)
        if livre_cam:
            for v in s.cam: s.cam[v][1]-=dp
            teto_guinada(s)
        g=C.jac(s.th,G) if it%cada==0 else C.usa(G); u=(s.th-ref)/np.maximum(esc,1e-6)*(esc>0); g=g*esc+prior*u+suave*suaviza(s,u)
        m1=b*m1+(1-b)*g; m2=.97*m2+.03*g*g; mh=m2/(1-.97**(it+1)); mx=np.zeros(len(C.M)); np.maximum.at(mx,C.dono,mh); s.th=s.th-.35*lr*q*esc*(m1/(1-b**(it+1)))/(np.sqrt(mh+.03*mx[C.dono]+1e-2))
        if len(s.pose): gq=s.grad_pose(G); p1=b*p1+(1-b)*gq; p2=.97*p2+.03*(gq**2).max((1,2),keepdims=True); s.pose-=.3*lr*q*(p1/(1-b**(it+1)))/(np.sqrt(p2/(1-.97**(it+1)))+1e-3); teto_pose(s)
        if it%20==0 or it==n-1: log(f'{time.time()-t0:.0f}s it={it} E={E:.0f} desvio={np.abs((s.th-ref)/np.maximum(esc,1e-6)).max():.1f} cam '+' '.join(f'{s.cam[v][0]:.1f}' for v in s.vistas)+f' p={s.cam["frente"][1]:.2f}',flush=True)
    return E
def guarda(s,nome,**k): t=AQ/'estado'/(nome+'.tmp'); pickle.dump(dict(th=s.th,pose=s.pose,cam=s.cam,vistas=s.vistas,cfg=s.cfg,X=s.X(),chaves=[(i,k_,s.C.M[i]['peca'],s.C.M[i]['t']) for i,k_,*_ in s.C.ix],**k),open(t,'wb')); t.rename(t.with_suffix('.pkl'))
def carrega(nome,novo_cfg=None):
    """le o estado; com novo_cfg, aproveita os parametros de mesmo molde e formato"""
    d=pickle.load(open(AQ/'estado'/f'{nome}.pkl','rb')); s=CenaM(d['cfg']['nome'],d['vistas'],cfg=novo_cfg or d['cfg']); s.cam=d['cam']; s.pose=d['pose']
    if novo_cfg is None: s.th=d['th']
    else:
        A_=Corpo(d['cfg']); ch=lambda C:{(C.M[i]['peca'],C.M[i]['t'],sum(1 for x in C.M[:i] if (x['peca'],x['t'])==(C.M[i]['peca'],C.M[i]['t'])),k,sh):(a,b,i) for i,k,sh,a,b in C.ix}; o,n=ch(A_),ch(s.C)
        for q,(a,b,i) in n.items():
            if q in o and np.allclose(A_.th0[o[q][0]:o[q][1]],s.C.th0[a:b]): s.th[a:b]=d['th'][o[q][0]:o[q][1]]
    s.X(); return s,d
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('nome'); a.add_argument('--saida'); a.add_argument('--de'); a.add_argument('--cfg_nova',action='store_true'); a.add_argument('--n',type=int,default=120); a.add_argument('--sig',default='1.2,4'); a.add_argument('--sem',default=''); a.add_argument('--sem_cam',action='store_true'); a.add_argument('--prior',type=float,default=.15); a.add_argument('--lr',type=float,default=1.); a.add_argument('--suave',type=float,default=2.); a.add_argument('--ss',type=int,default=2); a=a.parse_args()
    if a.de: s,_=carrega(a.de,config(a.nome) if a.cfg_nova else None)
    else:
        s=CenaM(a.nome,[v for v in VISTAS if v not in a.sem.split(',')])
        for v,c in s.cfg.get('camera_inicial',{}).items(): s.cam[v]=np.array(c,float)
    print(json.dumps(s.ious(s.X()))); ajusta(s,a.n,tuple(map(float,a.sig.split(','))),a.lr,a.prior,a.suave,not a.sem_cam); print(json.dumps(s.ious(s.X()))); guarda(s,a.saida or a.nome)
