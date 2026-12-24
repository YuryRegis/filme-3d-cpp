"""mao.py: molde geral da mao: ossos (punho, 4 dedos de 2 falanges, polegar) -> campo de distancia com uniao suave -> uma malha fechada. Sem furo nem dobra por construcao."""
from oculos import *
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
MM=json.load(open(OM/'medidas_maos.json'))
def cone(X,a,b,ra,rb):
    d=b-a; t=np.clip((X-a)@d/(d@d+1e-9),0,1); return np.linalg.norm(X-a-t[:,None]*d,axis=1)-(ra+(rb-ra)*t)
def smin(a,b,k): h=np.maximum(k-np.abs(a-b),0)/k; return np.minimum(a,b)-h*h*k/4
def dedo(X,P,r,n=9):
    """cadeia de cones numa curva suave pelas juntas: sem no de osso"""
    from scipy.interpolate import CubicSpline,PchipInterpolator
    P=np.array(P); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,u[-1],n); C=CubicSpline(u,P,bc_type='natural')(t); R=PchipInterpolator(u,r)(t); d=np.full(len(X),99.)
    for i in range(n-1): d=np.minimum(d,cone(X,C[i],C[i+1],R[i],R[i+1]))
    return d
def ossos(s):
    m=MM[s.base]; c0,c1=s.c['frente'],s.c['perfil']; R=s.B['perfil'][0]; p=lambda q:np.array([q[0]-c0['cx'],c0['cy']-q[1],(q[2]-c1['cx']-R[0]*(q[0]-c0['cx']))/R[2]])
    return dict(punho=[p(q) for q in m['punho']['c']],mz=m['punho']['meio_z'],rp=m['punho']['r'],dedos=[[p(q) for q in d] for d in m['dedos']],rd=m['r'],pol=[p(q) for q in m['polegar']],rpol=m['rp'])
def malha_mao(o,h=.4):
    P=np.vstack([o['punho'],np.vstack(o['dedos']),o['pol']]); lo,hi=P.min(0)-8,P.max(0)+8; g=[np.arange(a,b,h) for a,b in zip(lo,hi)]; X=np.stack(np.meshgrid(*g,indexing='ij'),-1).reshape(-1,3); w0,w1=o['punho']; ez=np.array([0,0,1.])
    pa=np.full(len(X),99.)
    for k in(-1,-.33,.33,1): pa=smin(pa,cone(X,w0+k*.6*o['mz']*ez,w1+k*o['mz']*ez,o['rp'][0]*(1-.18*abs(k)),o['rp'][1]*(1-.18*abs(k))),2.)
    for i,(d,r) in enumerate(zip(o['dedos'],o['rd'])):       # metacarpos: do punho ate o no de cada dedo
        k=-1+2*i/3; pa=smin(pa,cone(X,w1+k*o['mz']*ez,d[0],o['rp'][1]*(1-.18*abs(k))*.95,r[0]*.97),3.5)
    t,rt=o['pol'],o['rpol']; pa=smin(pa,dedo(X,t,rt,12),3.)
    de=np.full(len(X),99.)
    for d,r in zip(o['dedos'],o['rd']): de=smin(de,dedo(X,d,r),.35)
    f=smin(pa,de,2.4).reshape([len(a) for a in g]); f=gaussian_filter(f,.9); V,F,_,_=marching_cubes(f,0.,spacing=(h,)*3); return V+lo,F.astype(np.int32)
def tampa(Vm):
    """fundo de pele: copia do fundo interno da manga (aneis 69..71 + centro), 0,5 px abaixo e um pouco menor; devolve indices para herdar a deformacao"""
    n=72; i=np.r_[np.arange(69*n,72*n),72*n+1]; X=Vm[i]; c=X[-1]; eixo=Vm[i[-1]]-Vm[60*n:61*n].mean(0); eixo/=np.linalg.norm(eixo); Y=c+(X-c)*.965+eixo*.5; F=[]
    for r in(0,1):
        for k in range(n): l=(k+1)%n; F+=[(r*n+k,r*n+l,(r+1)*n+k),(r*n+l,(r+1)*n+l,(r+1)*n+k)]
    F+=[(2*n+k,2*n+(k+1)%n,3*n) for k in range(n)]; F=np.array(F); N=np.cross(Y[F[:,1]]-Y[F[:,0]],Y[F[:,2]]-Y[F[:,0]]).sum(0); return Y,(F if N@eixo>0 else F[:,::-1]),i
def pele(base,v):
    a=np.asarray(Image.open(F+f'{base}/{v}.png').convert('RGBA')).astype(float); r,g,b=a[...,0],a[...,1],a[...,2]; return (a[...,3]>128)&(r>150)&(g>95)&(r-b>45)&(r-b<150)&(g-b>15)
def maos(s,M,D,P,z=3):
    A=s.A; o=ossos(s); Ve,Fe=malha_mao(o); esp=np.array([-1,1,1]); por={}; Rf={}
    for l in'ed':
        V,Fc=(Ve,Fe) if l=='e' else (Ve*esp,Fe[:,::-1]); Vm,Dm=M['manga_'+l+'_v'].astype(float)*A,D['manga_'+l]*A; T,Ft,it=tampa(Vm); por[l]=(orienta_m(V,Fc),V,T,Ft,Dm[it])
    y0=Ve[:,1].min(); topo=o['punho'][1][1]; caixas=MM[s.base]['boca']; off={'e':{},'d':{}}
    for v in VISTAS:      # casa cada mao com a pele da ficha, so translacao na tela
        k=VISTAS.index(v); lado='e' if v in('34frente','frente','perfil') else 'd' if v=='costas' else 'e'; sk=pele(s.base,v); H,W=sk.shape
        for l in'ed':
            V=por[l][1]; Dm=por[l][4][:,k].mean(0); R,U,N=s.B[v]; U0=s.tela(V+Dm,v); 
            b=caixas.get(v) if (l=='e')==(lado=='e') else None
            if v=='costas' and l=='d': b=None
            if v=='costas' and l=='e': b=caixas['costas']
            if b is None: off[l][v]=(Dm,None); continue
            m=np.zeros_like(sk); m[b[1]:b[3],b[0]:b[2]]=sk[b[1]:b[3],b[0]:b[2]]; m=np.kron(m,np.ones((z,z),bool)); G=np.zeros((H*z,W*z),bool); ou,_,_=gb.raster(np.c_[(U0)*z,(V+Dm)@N*z],por[l][0],W*z,H*z); G=ou>=0; G[:int(b[1]*z)]=False; me=(-1,0,0)
            for dx in range(-9,10):
                for dy in range(-9,10):
                    S=np.roll(np.roll(G,dx,1),dy,0); S[:int(b[1]*z)]=False; i=(S&m).sum()/(S|m).sum(); i-=.0008*np.hypot(dx,dy); me=max(me,(i,dx,dy))
            off[l][v]=(Dm+(me[1]*R-me[2]*U)/z,me)
    ch=[(v,1) for v in VISTAS]+[(v,-1) for v in('34frente','perfil','34costas')]; print('  maos: IoU com a pele da ficha',{l+' '+v:(round(x[1][0],3),x[1][1]/z,x[1][2]/z) for l in off for v,x in off[l].items() if x[1]})
    med={v:off['e'][v][0] for v in VISTAS}
    for l in'ed':
        Fc,V,T,Ft,Dt=por[l]; Z=np.zeros((len(V),8,3)); w=np.clip((topo+1-V[:,1])/5,0,1)[:,None]
        for k,(v,sg) in enumerate(ch):      # mao e: medida nas chaves positivas; mao d nas chaves negativas (espelho); a chave sem medida fica com a manga
            if v=='frente': d=med[v]*(1 if l=='e' else esp)
            elif v=='costas': d=med[v]*(1 if l=='e' else esp)
            elif (l=='e')==(sg==1): d=med[v]*(1 if l=='e' else esp)
            else: d=Dt[:,k].mean(0)
            Z[:,k]=d*w+Dt[:,k].mean(0)*(1-w)
        n=len(V); M['braco_'+l+'_v']=(np.vstack([V,T])/A).astype(np.float32); M['braco_'+l+'_f']=np.vstack([Fc,Ft+n]).astype(np.int32); D['braco_'+l]=(np.concatenate([Z,Dt])/A).astype(np.float32); print('  braco_'+l,n,'vertices; amplitude',np.linalg.norm(Z,axis=2).max(0).round(1))
def orienta_m(V,F):
    v=V-V.mean(0); vol=np.einsum('ij,ij->i',v[F[:,0]],np.cross(v[F[:,1]],v[F[:,2]])).sum(); return F if vol>0 else F[:,::-1]
