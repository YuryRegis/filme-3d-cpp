"""semeia.py: mapa de regioes a partir de poucos pontos por peca (sementes), cor e traco.
Cada peca cresce a partir dos seus pontos por caminho de menor custo; atravessar linha escura, degrau de cor ou cor estranha a peca custa caro. Fica com o pixel quem chega mais barato.
sementes: {vista: {peca: [traco, ...]}}, traco = lista de pontos [x,y] (px da ficha) ligados por reta; um ponto so e valido."""
import json,sys,numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd
from skimage.color import rgb2lab
from skimage.graph import MCP_Geometric
from skimage.draw import line
AQ=Path(__file__).resolve().parent; FUND=AQ.parents[1]/'fundacao'; Z=3
PAR=dict(linha=.3,grad=.5,cor=.06,tol=9.,teto=30.,base=.015)
def prepara(nome,v,z=Z):
    im=Image.open(FUND/'vistas'/nome/f'{v}.png').convert('RGBA'); a=np.asarray(im).astype(float)/255; M=a[...,3]>.5; i=nd.distance_transform_edt(~M,return_distances=False,return_indices=True); rgb=a[i[0],i[1],:3]; W,H=im.size
    g=np.stack([np.asarray(Image.fromarray((rgb[...,k]*255).astype(np.uint8)).resize((W*z,H*z),Image.BICUBIC)) for k in range(3)],-1)/255.; lab=rgb2lab(g); lab=np.stack([nd.gaussian_filter(lab[...,k],.8) for k in range(3)],-1); L=lab[...,0]
    Ln=nd.black_tophat(L,footprint=_disco(2*z)); gr=np.sqrt(sum(nd.gaussian_gradient_magnitude(lab[...,k],.9)**2*w for k,w in enumerate((.35,1.5,1.5))))
    return dict(lab=lab,linha=Ln,grad=gr,M=M,Mz=np.kron(M,np.ones((z,z)))>0,z=z)
def _disco(r): y,x=np.mgrid[-r:r+1,-r:r+1]; return x*x+y*y<=r*r
def pixels(tr,z,sh):
    P=[]; q=[(min(max(int(y*z),0),sh[0]-1),min(max(int(x*z),0),sh[1]-1)) for x,y in tr]
    for a,b in zip(q,q[1:] or q): r,c=line(*a,*b); P+=list(zip(r,c))
    return P or q
def segmenta(d,sem,pecas,par=PAR):
    """sem {peca:[tracos]} -> rotulo por pixel da ficha (-1 fora)"""
    z=d['z']; sh=d['Mz'].shape; fixo=par['base']+par['linha']*np.clip(d['linha']-2,0,None)+par['grad']*d['grad']; C=np.full((len(pecas),)+sh,1e9,np.float32); w=np.array([.3,1.4,1.4])**.5
    for p,T in sem.items():
        s=sorted({q for t in T for q in pixels(t,z,sh)}); s=[q for q in s if d['Mz'][q]] or s; c=np.array([d['lab'][q] for q in s]); 
        if len(c)>24: c=c[np.linspace(0,len(c)-1,24).astype(int)]
        dc=np.min([np.sqrt(((d['lab']-x)**2*w**2).sum(-1)) for x in c],0); u=np.clip(dc-par['tol'],0,par['teto'])*par['cor']; cu=np.where(d['Mz'],fixo+u+(d['guia'][p] if 'guia' in d else 0),-1.); D,_=MCP_Geometric(cu).find_costs(s); k=pecas.index(p); C[k]=np.minimum(C[k],D)
    L=C.argmin(0); H,W=d['M'].shape; V=np.stack([(L==k).reshape(H,z,W,z).sum((1,3)) for k in range(len(pecas))]); R=V.argmax(0)
    for k in range(len(pecas)):                                  # ilhas sem semente voltam para o vizinho
        l,n=nd.label(R==k)
        if n>1: a=nd.sum(R==k,l,range(1,n+1)); R[np.isin(l,1+np.where(a<max(6,.03*a.max()))[0])]=-1
    R[~d['M']]=-1; m=(R<0); i=nd.distance_transform_edt(m,return_distances=False,return_indices=True); R=np.where(m&d['M'],R[i[0],i[1]],R); R[~d['M']]=-1; return R
def cliques(L,k,n=2,rng=None,treme=1.):
    """simula os pontos que uma pessoa daria: meio da peca (e o ponto mais distante dentro dela), com erro de mao de 'treme' px, em cada pedaco visivel"""
    O=[]; l,c=nd.label(L==k); a=nd.sum(L==k,l,range(1,c+1)) if c else []
    for i in range(c):
        if a[i]<max(12,.08*max(a)): continue
        m=l==i+1; d=nd.distance_transform_edt(np.pad(m,1))[1:-1,1:-1]; P=[np.unravel_index(d.argmax(),d.shape)]; nn=int(np.clip(round(np.sqrt(a[i])/11),1,4)) if n==0 else n     # n=0: conforme o tamanho
        for _ in range(nn-1):
            yy,xx=np.where(d>=min(d.max()*.5,3)); 
            if len(yy)<20: break
            e=np.min([np.hypot(yy-p[0],xx-p[1]) for p in P],0); j=e.argmax()
            if e[j]<9: break
            P.append((yy[j],xx[j]))
        Q=[]
        for y,x in P:
            t=rng.normal(0,treme,2) if rng is not None else (0,0); q=(x+.5+t[0],y+.5+t[1]); yi,xi=int(np.clip(q[1],0,L.shape[0]-1)),int(np.clip(q[0],0,L.shape[1]-1)); Q.append([round(float(q[0]),1),round(float(q[1]),1)] if m[yi,xi] else [x+.5,y+.5])
        T=[Q[:1]]
        for p in Q[1:]:                                       # liga em traco quando a reta fica dentro da peca
            j=min(range(len(T)),key=lambda i:min(np.hypot(p[0]-q[0],p[1]-q[1]) for q in T[i])); o=T[j]; r=lambda e:np.mean([m[y,x] for y,x in pixels([e,p],1,L.shape)])>.97
            if r(o[-1]): o.append(p)
            elif r(o[0]): o.insert(0,p)
            else: T.append([p])
        O+=T
    return O
def iou(A,B,k): a,b=A==k,B==k; u=(a|b).sum(); return (a&b).sum()/u if u else np.nan
def main(nome,n):
    from rotulos import config,alvo,VISTAS
    c=config(nome); P=c['pecas_lista']; r=np.random.default_rng(0); T={}; tot=0; S={}
    for v in VISTAS:
        L,M=alvo(c,v); d=prepara(nome,v); S[v]={p:q for k,p in enumerate(P) if (q:=cliques(L,k,n,r))}; tot+=sum(len(t) for q in S[v].values() for t in q); R=segmenta(d,S[v],P); ok=L>=0; T[v]=(L,R); print(v,f'acerto de pixel {(R==L)[ok].mean()*100:.1f}',flush=True)
    print('pontos',tot); g={}
    for k,p in enumerate(P): i=sum(((a==k)&(b==k)).sum() for a,b in T.values()); u=sum((((a==k)|(b==k))&(a!=-2)).sum() for a,b in T.values()); g[p]=i/u
    print(' '.join(f'{p}={x*100:.0f}' for p,x in g.items()),'media',round(np.mean(list(g.values()))*100,1)); return S,T,P
def varre():
    import itertools
    from rotulos import config,alvo,VISTAS
    D=[]
    for nome in ('boy','girl'):
        c=config(nome); P=c['pecas_lista']; r=np.random.default_rng(0)
        for v in VISTAS: L,M=alvo(c,v); D.append((nome,L,prepara(nome,v),{p:q for k,p in enumerate(P) if (q:=cliques(L,k,3,r))},P))
    def nota(par):
        g={}
        for nome,L,d,S,P in D:
            R=segmenta(d,S,P,par); ok=L!=-2
            for k,p in enumerate(P): u=g.setdefault((nome,p),[0,0]); u[0]+=((R==k)&(L==k)).sum(); u[1]+=(((R==k)|(L==k))&ok).sum()
        q={n:np.mean([a/b for (m,_),(a,b) in g.items() if m==n]) for n in ('boy','girl')}; return q
    par=dict(PAR); best=sum(nota(par).values()); print(par,best,flush=True)
    for k,f in [('base',.3),('linha',2),('grad',2),('cor',2),('tol',1.5),('teto',1.7),('base',.3),('linha',2),('grad',2)]:
        for s in (f,1/f):
            q=dict(par); q[k]*=s; n=nota(q); 
            if sum(n.values())>best: best=sum(n.values()); par=q; print(par,n,flush=True)
if __name__=='__main__' and sys.argv[1]=='varre': varre()
elif __name__=='__main__': main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 0)
