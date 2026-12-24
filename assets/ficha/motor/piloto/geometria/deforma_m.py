"""Deformacao por vista (campo suave por peca, no plano da tela, poucos pontos de controle) e exportacao para saida/<nome>.
uso: deforma_m.py <nome> --de estado --saida estado [--n 110] [--max 2.2]   |   deforma_m.py <nome> --de estado --exporta [pasta]"""
import argparse,os
from ajuste_m import *
def centros(P,ell):
    """pontos de controle espalhados (o mais longe primeiro)"""
    i=[int(np.argmin(((P-P.mean(0))**2).sum(1)))]; d=np.linalg.norm(P-P[i[0]],axis=1)
    while d.max()>ell and len(i)<150: j=int(d.argmax()); i.append(j); d=np.minimum(d,np.linalg.norm(P-P[j],axis=1))
    return P[i]
def pesos_rbf(X,Q,ell): d=((X[:,None]-Q[None])**2).sum(-1)/(2*(ell*.8)**2); w=np.exp(-(d-d.min(1,keepdims=True))); return w/w.sum(1,keepdims=True)
def pares(s):
    """vertices correspondentes das pecas espelhadas (o molde _d e copia espelhada do _e)"""
    b={(i,q):(a,z) for i,q,a,z in s.C.bloco}; e=[np.arange(*b[k]) for k in b if k[1]==0 and (k[0],1) in b]; d=[np.arange(*b[(k[0],1)]) for k in b if k[1]==0 and (k[0],1) in b]; return np.concatenate(e),np.concatenate(d)
E_=np.array([-1,1,1.])
def bainhas(s,X):
    """barras de roupa (corpo, saia, canos): perto da beira o deslocamento so pode ser uma curva de baixa ordem no azimute, igual em toda a volta -> barra sem onda (menos onde um cinto cobre a barra: ali as pecas tem de andar juntas). Devolve [(indices, peso, base)]"""
    h=.075*s.cfg['A_px']; O=[]; A_=lambda m:float(m.get('barra_lado',0))
    for i,q,a,b in s.C.bloco:
        m=s.C.M[i]; L=[]
        if m['t'] in ('casaco','aneis') and m.get('fecha')!='redondo' and 'nome' in m and not any(x['t']=='faixa' and not x['peca'].startswith('gola') and min(x['inf'])<m['y'][0]+h and max(x['sup'])>m['y'][0]-h for x in s.C.M): L=[(np.arange(a,b),1 if 'barra_lado' in m else 2)]
        elif m['t']=='calca': n=(b-a-(m['nr']+8)*m['nt']-2)//2; L=[(np.arange(b-2*n,b-n),1),(np.arange(b-n,b),1)]
        elif m['t']=='calca_inteira': v=np.arange(a,b); v=v[X[v,1]<X[v,1].min()+3*h]; L=[(v[X[v,0]<0],1),(v[X[v,0]>0],1)]
        for v,o in L:
            y=X[v,1]; v=v[y<y.min()+1.3*h+A_(m)]; t=(X[v,1]-X[v,1].min())/h; w=np.clip(1.3-t,0,1); w=w*w*(3-2*w); c=X[v].mean(0); z=np.arctan2(X[v,0]-c[0],X[v,2]-c[2]); B=np.stack([np.ones(len(v))]+[f(k*z) for k in range(1,o+1) for f in (np.cos,np.sin)],1); O.append((v,w[:,None],B,np.linalg.pinv(B)))
    return O
class Campo:
    def __init__(s,cena,X,sime=False,chao=0):
        """sola: no campo comum (chao=0) nao sobe nem desce; no campo de cada vista (chao=1) so translada em bloco. Nunca inclina nem ondula"""
        s.c=cena; c=cena.cfg; P=cena.P; s.ba=bainhas(cena,X) if c.get('bainha_reta',1) else []; s.gr=[]; usados=set(); ju=c.get('deforma_juntos',[])
        for g in ju+[[p] for p in P if not any(p in q for q in ju)]:
            iv=np.where(np.isin(cena.pv,[P.index(p) for p in g]))[0]
            if not len(iv): continue
            s.afim=[(np.searchsorted(iv,np.arange(a,b)),np.linalg.pinv(np.c_[np.ones(b-a),X[a:b]-X[a:b].mean(0)]),np.c_[np.ones(b-a),X[a:b]-X[a:b].mean(0)]) for i,q,a,b in cena.C.bloco if cena.C.M[i]['t'] in('coque','mecha') and cena.pv[a]==cena.pv[iv[0]]]      # coque e mecha solta: massa unica, so transformacao afim
            ell=next((e for k,e in c.get('deforma_ell',{}).items() if g[0].startswith(k)),14.); Q=centros(X[iv],ell); W=s.reta(pesos_rbf(X[iv],Q,ell),iv); s.gr.append(dict(p=g,afim=s.afim,iv=iv,Q=Q,ell=ell,W=W,Wy=s.sola(W,iv,X,chao),sim=None if not(sime and g[0] in c.get('simetrico',[])) else s.reta(pesos_rbf(X[iv]*[-1,1,1],Q,ell),iv)))
    def sola(s,W,iv,X,chao):
        Y=W; H=s.c.cfg['A_px']
        for i,p in enumerate(s.c.P):
            j=np.where(s.c.pv[iv]==i)[0] if p.startswith('sapato') else []
            if len(j): y=X[iv[j],1]; k=np.clip(1-(y-y.min()-.03*H)/(.03*H),0,1); k=(k*k*(3-2*k))[:,None]; Y=Y.copy() if Y is W else Y; b=W[j][y<y.min()+.02*H].mean(0)*chao; Y[j]=W[j]*(1-k)+b*k
        return Y
    def reta(s,W,iv):
        for j,I,B in s.afim: W[j]=B@(I@W[j])
        for v,w,B,I in s.ba:
            if np.isin(v[:1],iv)[0]: j=np.searchsorted(iv,v); W[j]+=w*(B@(I@W[j])-W[j])
        return W
    def D(s,C,n):
        D=np.zeros((n,3))
        for g,c in zip(s.gr,C):
            D[g['iv']]=g['W']@c if g['sim'] is None else .5*(g['W']@c+(g['sim']@c)*[-1,1,1])
            if g['Wy'] is not g['W']: D[g['iv'],1]=g['Wy']@c[:,1]
        return D
    def espelho(s,C,X):
        """campo da vista espelhada: D'(x) = E D(E x), com a peca do outro lado"""
        E=np.array([-1,1,1.]); D=np.zeros_like(X); tr=lambda p:p[:-2]+('_d' if p[-2:]=='_e' else '_e') if p[-2:] in ('_e','_d') else p
        for g in s.gr:
            k=next(i for i,h in enumerate(s.gr) if set(h['p'])=={tr(p) for p in g['p']}); h=s.gr[k]; s.afim=g['afim']; D[g['iv']]=(s.reta(pesos_rbf(X[g['iv']]*E,h['Q'],h['ell']),g['iv'])@C[k])*E
        e,d=pares(s.c); D[d]=0; D[e]=0; O=s.D(C,len(X)); D[d]=O[e]*E; D[e]=O[d]*E; return D
def deforma(s,X,n=110,mx=2.2,peso=.05,log=print,pico=1.7):
    F=Campo(s,X,chao=1); lim=mx/100*s.cfg['A_px']; out={}; t0=time.time()
    for v in s.vistas:
        C=[np.zeros((len(g['Q']),3)) for g in F.gr]; m1=[c*0 for c in C]; m2=[0.]*len(C); it0=0; teto=lim*.9
        for sig,lr,k in (((1.,3.),.25,n//2),((.6,1.8),.12,n)):
            for it in range(k):
                D=F.D(C,len(X)); E,G,_,_=s.forcas(X+D,v,sig); q=min(1,(k-it)/(.35*k)); it0+=1
                if it0>25:                                 # teto dinamico: sobe ate 'pico' so enquanto o p95 (contorno e malha) fica abaixo de 'mx'
                    r=np.linalg.norm(D,axis=1); b=np.abs(G).sum(1)>1e-3; pp=max(np.percentile(r,95),np.percentile(r[b],95) if b.sum()>50 else 0); teto=np.clip(teto*(1.02 if pp<.93*lim else .975),.9*lim,pico/100*s.cfg['A_px'])
                for i,g in enumerate(F.gr):
                    a=g['W'].T@G[g['iv']]
                    if g['Wy'] is not g['W']: a[:,1]=g['Wy'].T@G[g['iv'],1]
                    a=a/(g['W'].sum(0)[:,None]**.5+1e-6)*6+peso*len(g['iv'])**.0*C[i]; m1[i]=.9*m1[i]+.1*a; m2[i]=.97*m2[i]+.03*max((a**2).sum(1).max(),1e-2); C[i]=C[i]-lr*q*(m1[i]/(1-.9**it0))/(np.sqrt(m2[i]/(1-.97**it0))+1e-2); r=np.linalg.norm(C[i],axis=1,keepdims=True); C[i]*=np.minimum(1,teto/np.maximum(r,1e-9))
        out[v]=C; D=F.D(C,len(X)); vs=s.vistas; s.vistas=[v]; r=np.linalg.norm(D,axis=1)/s.cfg['A_px']*100; log(f'{time.time()-t0:.0f}s {v} rigido {s.ious(X)[v]} def {s.ious(X+D)[v]} p95/max %A {np.percentile(r,95):.2f}/{r.max():.2f}',flush=True); s.vistas=vs
    return F,out
def comum(s,X,n=120,lim=7.,liso=.06,peso=.01,pbg=1.5,ell_x=1.3,log=print,livre_cam=True):
    """residuo RIGIDO: um unico campo suave por peca, igual para todas as vistas (corrige o molde sem mexer nos detalhes finos)"""
    s.cfg=dict(s.cfg); s.cfg['deforma_ell']={k:e*ell_x for k,e in {**{'':14.},**s.cfg.get('deforma_ell',{})}.items()}; s.cfg['deforma_ell']=dict(sorted(s.cfg['deforma_ell'].items(),key=lambda t:-len(t[0]))); F=Campo(s,X,True); C=[np.zeros((len(g['Q']),3)) for g in F.gr]; m1=[c*0 for c in C]; m2=[0.]*len(C); t0=time.time(); c1={v:np.zeros(4) for v in s.vistas}; c2={v:np.zeros(4) for v in s.vistas}; K=[]
    for g in F.gr: K.append(g['W'].T@g['W']/(g['W'].sum(0)[:,None]+1e-9))      # media dos vizinhos
    it0=0; pe,pd=pares(s); p1=np.zeros_like(s.pose); p2=np.zeros((len(s.pose),1,1)); pose0=s.pose.copy(); B=[(g[0],g[1],s.base(s.V,g)) for g in s.grp]; X0=X
    def anda():
        Y=X0.copy()
        for (e,d,b),c in zip(B,s.pose-pose0): Y[d]+=b[d]@c; Y[e]+=(b[e]@c)*[1,-1,-1]
        return Y
    pv=dict(s.cfg.get('peso_vista',{}))
    for sig,lr,k in (((1.2,4.),.25,n//2),((.7,2.2),.12,n)):
        for it in range(k):
            D=F.D(C,len(X)); D[pd]=D[pe]*E_; X=anda(); G=np.zeros_like(X); E=0; it0+=1; q=min(1,(k-it)/(.35*k)); dp=0
            for v in s.vistas:
                e,g,_,gc=s.forcas(X+D,v,sig,pbg); E+=e; G+=g*pv.get(v,1.)
                if livre_cam: c1[v]=.9*c1[v]+.1*gc; c2[v]=.98*c2[v]+.02*gc**2; st=np.array([.05,.02,.05,.05])*q*(c1[v]/(1-.9**it0))/(np.sqrt(c2[v]/(1-.98**it0))+1e-9); s.cam[v][[0,3,4]]-=st[[0,2,3]]*[v not in s.fixo,1,1]; dp+=st[1]/len(s.vistas)
            if livre_cam:
                for v in s.cam: s.cam[v][1]-=dp
                teto_guinada(s)
            gq=s.grad_pose(G); p1=.9*p1+.1*gq; p2=.97*p2+.03*(gq**2).max((1,2),keepdims=True); s.pose-=.2*q*(p1/(1-.9**it0))/(np.sqrt(p2/(1-.97**it0))+1e-3); teto_pose(s); G[pe]+=G[pd]*E_; G[pd]=0
            for i,g in enumerate(F.gr):
                a=g['W'].T@G[g['iv']] if g['sim'] is None else .5*(g['W'].T@G[g['iv']]+g['sim'].T@(G[g['iv']]*[-1,1,1]))
                if g['Wy'] is not g['W']: a[:,1]=g['Wy'].T@G[g['iv'],1]
                a=a/(g['W'].sum(0)[:,None]**.5+1e-6)*6+peso*C[i]+liso*(C[i]-K[i]@C[i]); m1[i]=.9*m1[i]+.1*a; m2[i]=.97*m2[i]+.03*max((a**2).sum(1).max(),1e-2); C[i]=C[i]-lr*q*(m1[i]/(1-.9**it0))/(np.sqrt(m2[i]/(1-.97**it0))+1e-2); r=np.linalg.norm(C[i],axis=1,keepdims=True); C[i]*=np.minimum(1,lim/np.maximum(r,1e-9))
            if it%30==0 or it==k-1: log(f'{time.time()-t0:.0f}s it={it} E={E:.0f} desl max {max(np.linalg.norm(c,axis=1).max() for c in C):.1f}px cam {[round(float(s.cam[v][0]),1) for v in s.vistas]} p={s.cam["frente"][1]:.2f}',flush=True)
    D=F.D(C,len(X)); D[pd]=D[pe]*E_; X=anda(); log(json.dumps(s.ious(X+D)),flush=True); return D
def exporta(s,X,nome,F=None,Cv=None,pasta=None):
    A=s.cfg['A_px']; sai=Path(pasta) if pasta else AQ/'saida'/nome; sai.mkdir(parents=True,exist_ok=True); cam={}
    for v in VISTAS: g,p,e,cx,cy=s.cam[v]; H,W=s.M[v].shape; cam[v]=dict(yaw=round(g%360,3),pitch=round(p,3),escala_px=round(e*A,4),cx=round(cx,3),cy=round(cy,3),largura=W,altura=H)
    pp=[p for i,p in enumerate(s.P) if (s.pv==i).any()]; M={'pecas':np.array(pp)}; D={'chaves_yaw':np.array([]),'pecas':np.array(pp)}; ch=[];Ds=[]
    if Cv:
        for v in VISTAS:
            if v in Cv: ch.append(s.cam[v][0]); Ds.append(F.D(Cv[v],len(X)))
        for v in ('34frente','perfil','34costas'):
            if v in Cv: ch.append(-s.cam[v][0]); Ds.append(F.espelho(Cv[v],X))
        D['chaves_yaw']=np.array([((k+180)%360)-180 for k in ch])
    for p in pp:
        i=s.P.index(p); iv=np.where(s.pv==i)[0]; m=np.full(len(X),-1); m[iv]=np.arange(len(iv)); M[p+'_v']=(X[iv]/A).astype(np.float32); M[p+'_f']=m[s.F[s.pf==i]].astype(np.int32)
        if Cv: D[p]=(np.stack([d[iv] for d in Ds],1)/A).astype(np.float32)
    def sv(n,d):
        t=sai/(n+'.tmp')
        with open(t,'wb') as h: np.savez_compressed(h,**d)
        return t
    ts=[(sv('malhas.npz',M),'malhas.npz'),(sv('deforma.npz',D),'deforma.npz')]; t=sai/'cameras.json.tmp'; t.write_text(json.dumps(cam,indent=1)); ts.append((t,'cameras.json'))
    for t,n in ts: os.replace(t,sai/n)
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('nome'); a.add_argument('--de'); a.add_argument('--saida'); a.add_argument('--n',type=int,default=110); a.add_argument('--max',type=float,default=2.2); a.add_argument('--peso',type=float,default=.05); a.add_argument('--comum',action='store_true'); a.add_argument('--liso',type=float,default=.06); a.add_argument('--ellx',type=float,default=1.3); a.add_argument('--exporta',nargs='?',const='',default=None); a=a.parse_args(); s,d=carrega(a.de); s.cfg={**s.cfg,**{k:v for k,v in config(a.nome).items() if k.startswith('deforma') or k in ('simetrico','peso_vista','pose_teto')}}; D0=d.get('D0',0); X=s.X()+D0
    if a.comum: cf=s.cfg; D0=comum(s,s.X(),a.n,liso=a.liso,ell_x=a.ellx); s.cfg=cf; guarda(s,a.saida,D0=D0)
    elif a.exporta is None: F,C=deforma(s,X,a.n,a.max,a.peso); guarda(s,a.saida,C=C,D0=D0)
    else: C=d.get('C'); F=Campo(s,X,chao=1) if C else None; exporta(s,X,a.nome,F,C,a.exporta or None)
