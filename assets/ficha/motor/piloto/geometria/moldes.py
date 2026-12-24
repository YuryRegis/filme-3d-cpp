"""Moldes parametricos por peca: cada molde e uma funcao de poucos parametros (px; x = tela, y = altura da sola, z = frente) -> malha fechada de topologia fixa.
Um molde em peca _e e gerado do lado x<0 e espelhado na _d. 'livre' diz quais parametros o ajuste pode mexer e o passo de cada um."""
import functools,numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator,CubicSpline,BSpline
from scipy.spatial import ConvexHull
A=lambda x:np.asarray(x,float)
pch=lambda u,v,t:PchipInterpolator(A(u),A(v),axis=0)(np.clip(t,u[0],u[-1]))
def cub(u,v,t): return CubicSpline(A(u),A(v),axis=0,bc_type='natural')(t)
def per(v,a):
    """interpola periodico valores igualmente espacados em angulo"""
    n=len(v); u=np.arange(n+1)*2*np.pi/n; return CubicSpline(u,np.r_[v,v[:1]],bc_type='periodic')(np.mod(a,2*np.pi))
@functools.lru_cache(None)
def faces(m,n):
    F=[]; i=np.arange(m-1)[:,None]*n; j=np.arange(n); k=(j+1)%n; p,q=(i+j).ravel(),(i+k).ravel(); F=[np.c_[p,q,p+n],np.c_[q,q+n,p+n]]; a,b=m*n,m*n+1
    F+=[np.c_[np.full(n,a),k,j],np.c_[np.full(n,b),(m-1)*n+j,(m-1)*n+k]]; return np.vstack(F)
def grade(G,ini=None,fim=None):
    """G (m,n,3), periodica em n, fechada por um vertice em cada ponta"""
    G=A(G); return np.vstack([G.reshape(-1,3),(G[0].mean(0) if ini is None else ini)[None],(G[-1].mean(0) if fim is None else fim)[None]]),faces(*G.shape[:2])
@functools.lru_cache(None)
def faces_toro(m,n):
    i=np.arange(m)[:,None]*n; i2=((np.arange(m)+1)%m)[:,None]*n; j=np.arange(n); k=(j+1)%n; return np.vstack([np.c_[(i+j).ravel(),(i+k).ravel(),(i2+j).ravel()],np.c_[(i+k).ravel(),(i2+k).ravel(),(i2+j).ravel()]])
sgp=lambda c,e:np.sign(c)*np.abs(c)**e
# ---------------- aneis: corpo de revolucao deformado (cabeca, tronco, saia, pescoco)
class Aneis:
    """y (nos, de baixo para cima), larg, frente, tras (z), meio (z); n = expoente da secao; fecha='redondo' (raio cai a zero nas pontas) ou 'plano'"""
    passo=dict(larg=.6,frente=.6,tras=.6,barra_lado=.4)
    def __init__(s,p): s.p=p; s.y=A(p['y']); s.red=p.get('fecha')=='redondo'
    def raio(s,y):
        p=s.p; Y=s.y; y=np.clip(y,Y[0],Y[-1]); u=lambda t:np.arccos(np.clip(1-2*(t-Y[0])/(Y[-1]-Y[0]),-1,1))/np.pi
        yn=A(p.get('ynos',Y)); un=u(yn); t=u(y); zm=cub(un,p['meio'],t) if s.red else pch(yn,p['meio'],y); mn=A(p['meio'])
        if s.red: k=np.maximum(np.sin(np.pi*un),.06); f=np.sin(np.pi*t); q=lambda v:np.maximum(cub(un,A(v)/k,t),0)*f
        else: q=lambda v:cub(yn,v,y)
        return q(p['larg']),q(A(p['frente'])-mn),q(mn-A(p['tras'])),zm
    def ponto(s,a,y):
        """a: angulo a partir da frente, positivo para x>0"""
        p=s.p; w,f,b,zm=s.raio(y); e=2/np.array(p.get('n',2.2)).item(); S,C=np.sin(a),np.cos(a); x=w*sgp(S,e); z=zm+np.where(C>=0,f,b)*sgp(C,e); y=np.broadcast_to(y,np.shape(x)).copy()
        if 'barra_lado' in p: h=np.clip((s.y[0]+p.get('barra_alt',30.)-y)/p.get('barra_alt',30.),0,1); y=y+A(p['barra_lado']).item()*(1-np.cos(2*a))/2*h**1.5      # barra em curva unica: baixa na frente e atras, alta dos lados
        if 'pregas' in p:
            g=p['pregas']; Y=s.y; h=np.clip((Y[-1]-y)/(Y[-1]-Y[0]),0,1); m=np.clip(h*1.25-.1,0,1)**1.3; am=per(g['amp'],a)*m; o=am*np.cos(g['num']*a+g.get('fase',0)); o=o-am*.35*np.cos(2*(g['num']*a+g.get('fase',0))); r=np.hypot(x,z-zm)+1e-9; x=x*(1+o/r); z=zm+(z-zm)*(1+o/r); y=y-g.get('barra',.5)*o*np.clip((h-.75)*4,0,1)+(per(g['nivel'],a)*np.clip((h-.6)*2.5,0,1) if 'nivel' in g else 0)
        for b in p.get('relevos',[]):                 # nariz, labios, queixo: empurram z na frente
            c,su,sd,sx,am=b['y'],b['cima'],b['baixo'],b['lado'],b['amp']; d=y-c; sxx=sx*(1+b.get('abre',0)*np.clip(-d/ sd,0,1)) ; g=np.where(d>0,np.exp(-(np.abs(d)/su)**b.get('ec',2)),np.exp(-(d/sd)**2))*np.exp(-np.abs(x/sxx)**b.get('ex',2)); z=z+am*g*np.clip(C*3,0,1)
        return np.stack([x,y,z],-1)
    def normal(s,a,y,e=.02):
        da=s.ponto(a+e,y)-s.ponto(a-e,y); dy=s.ponto(a,y+.4)-s.ponto(a,y-.4); n=np.cross(da,dy); return n/(np.linalg.norm(n,axis=-1,keepdims=True)+1e-9)
    def malha(s):
        p=s.p; nr,nt=p['nr'],p['nt']; a=np.arange(nt)*2*np.pi/nt; Y=s.y
        if s.red: t=np.linspace(0,1,nr+2)[1:-1]; y=Y[0]+(Y[-1]-Y[0])*(1-np.cos(np.pi*t))/2; G=list(s.ponto(a[None],y[:,None])); z0=pch([0,1],[p['meio'][0],p['meio'][-1]],A([0,1])); return grade(G,A([0,Y[0],z0[0]]),A([0,Y[-1],z0[1]]))
        y=np.linspace(Y[0],Y[-1],nr); G=list(s.ponto(a[None],y[:,None]))
        def tampa(g,sinal):                              # borda viva e fundo recuado
            c=g.mean(0); o=[]
            for f,d in ((.985,.12),(.95,1.),(.8,3.),(.45,4.)): h=c+(g-c)*f; h[:,1]=g[:,1]*f+c[1]*(1-f)+sinal*d*p.get('oco',1); o.append(h)
            return o
        return grade(tampa(G[0],1)[::-1]+G+tampa(G[-1],-1))
class Pescoco(Aneis):
    """pele do decote ao queixo numa peca so: nasce POR BAIXO da gola, acompanha a roupa ate o alto dela e vira o tubo do pescoco. ang, sup: beirada de cima da gola (vem do molde 'gola'); frente_y: altura do decote na abertura de um casaco"""
    passo=dict(larg=.3,frente=.4,tras=.4,frente_y=.3)
    def malha(s,base):
        p=s.p; nt=p['nt']; a=np.arange(nt)*2*np.pi/nt; aa=np.abs((np.degrees(a)+180)%360-180); yd=np.interp(aa,A(p['ang']),A(p['sup']))-p.get('entra',1.2); fo=p.get('fora',.45)
        if 'frente_y' in p and hasattr(base,'beira'): b=np.degrees(np.abs(base.beira(np.array([A(p['frente_y']).item()]))[0]).max()); k=np.clip((aa-b-4)/14,0,1); k=k*k*(3-2*k); yd=np.minimum(yd,A(p['frente_y']).item()*(1-k)+yd*k)
        if p.get('decote'):                              # decote em V: a pele desce por baixo da gola (minimo da vizinhanca) e sobe reta do peito ao pescoco, sem seguir o ombro da roupa
            q=np.radians(p.get('sob_gola',5.)); U=lambda x:np.interp(np.abs((np.degrees(x)+180)%360-180),A(p['ang']),A(p['sup'])); yd=np.min([U(a+k*q) for k in np.linspace(-1,1,9)],0)-.6; yd=np.maximum(yd,np.interp(aa,A(p['ang_inf']),A(p['inf']))+.6); k=np.arange(nt//2+1); yd=np.fft.irfft(np.fft.rfft(yd)*np.exp(-.5*(k/(nt/9.))**2),nt); top=base.y[-1]+.6; yd=np.minimum(yd,top-1); y0=max(top+1.,s.y[0]); P0=base.ponto(a,yd)+fo*base.normal(a,yd); Pm=base.ponto(a,yd-3)+fo*base.normal(a,yd-3); P1=s.ponto(a,np.full(nt,y0)); G=[base.ponto(a,yd-d)-o*base.normal(a,yd-d) for d,o in((4.,2.5),(2.4,1.2),(1.,.2))]; L=np.linalg.norm(P1-P0,axis=1,keepdims=True); t0=P0-Pm; t0=t0/np.linalg.norm(t0,axis=1,keepdims=True)*L; t1=A([0,1.,0])*L*.9
            for u in np.linspace(0,1,14): G.append((2*u**3-3*u*u+1)*P0+(u**3-2*u*u+u)*t0*.8+(3*u*u-2*u**3)*P1+(u**3-u*u)*t1)
            for u in np.linspace(0,1,p['nr'])[1:]: G.append(s.ponto(a,np.full(nt,y0+(s.y[-1]-y0)*u)))
            G=A(G)
            for _ in range(6): G[5:-1]=.5*G[5:-1]+.25*(G[4:-2]+G[6:])
            return grade(G)
        top=base.y[-1]+.6; yd=np.minimum(yd,top-1); G=[]
        lo=np.interp(aa,A(p.get('ang_inf',p['ang'])),A(p['inf']))+1. if 'inf' in p else -1e9
        for d,o in ((-5.,-2.8),(-3.,-1.4),(-1.2,-.6)): y=np.maximum(np.maximum(yd+d,np.minimum(lo,yd-.2)),base.y[0]+1); G.append(base.ponto(a,y)+o*base.normal(a,y))
        for k in np.linspace(0,1,9): y=yd+(top-yd)*k; G.append(base.ponto(a,y)+fo*base.normal(a,y))
        y0=max(top+2.2,s.y[0]); 
        for k in np.linspace(0,1,p['nr'])**1.15: G.append(s.ponto(a,np.full(nt,y0+(s.y[-1]-y0)*k)))
        G=A(G)
        for _ in range(p.get('liso',10)): G[11:-1]=.5*G[11:-1]+.25*(G[10:-2]+G[12:])          # solda decote e tubo sem degrau
        return grade(G)
class Casaco(Aneis):
    """roupa aberta na frente: casca com espessura. abre (nos x 2): meia abertura em px, lado x<0 e lado x>0, nas alturas y_abre"""
    passo=dict(Aneis.passo,abre=.35)
    def beira(s,y):
        """azimutes (esquerda<0, direita>0) da beira da abertura na altura y"""
        p=s.p; q=np.linspace(0,1.5,60); y=np.atleast_1d(np.asarray(y,float)); x=np.abs(s.ponto(q[None],y[:,None])[...,0]); B=A(p['abre']); yn=A(p['y_abre']); o=np.stack([np.interp(y,yn,B[:,k]) for k in (0,1)],-1); return np.stack([np.array([np.interp(max(o[i,k],.2),np.maximum.accumulate(x[i]),q) for i in range(len(y))]) for k in (0,1)],-1)*[-1,1]
    def malha(s):
        p=s.p; nr,nt,e=p['nr'],p['nt'],p.get('espessura',1.4); y=np.linspace(s.y[0],s.y[-1],nr); return casca_c(lambda a,yy:s.ponto(a,yy),lambda a,yy:s.normal(a,yy),s.beira(y),y,nt,0.,e)
def casca_c(P,N,b,y,nt,fora,dentro):
    """casca em C fechada: vai pela face de fora de uma beira a outra e volta por dentro; as pontas de cima e de baixo colam"""
    m=nt//2; k=np.linspace(0,1,m)[None]; a=b[:,1:]+(2*np.pi+b[:,:1]-b[:,1:])*k; Y=np.repeat(y[:,None],m,1); X=P(a,Y); n=N(a,Y); f=np.minimum(1,np.minimum(k,1-k)*m/2.5+.4)[...,None]; O=X+n*(fora*f); I=X-n*(dentro*f); G=np.concatenate([O,I[:,::-1]],1); mid=(O+I)/2; h=np.concatenate([mid,mid[:,::-1]],1); G=np.concatenate([h[:1],G,h[-1:]],0); M,nn=G.shape[:2]; F=faces(M,nn)[:-2*nn]; return G.reshape(-1,3),F
# ---------------- calota: cabelo como solido fechado, com a linha do cabelo em mechas
class Calota:
    """raios (nth x 2nk): superficie lisa por B-spline na colatitude x cos(k azimute); borda: lista [azimute, altura] so do lado x<0 (espelhada); alem da borda a superficie mergulha no nucleo (cabeca)"""
    passo=dict(raios=.5,seno=.3,borda_y=.35,borda_a=.25,borda_d=.3)
    def __init__(s,p):
        s.p=p; s.c=A(p['centro']); s.nk=A(p['raios']).shape[1]; s.nj=A(p['raios']).shape[0]
    def R(s,th,a):
        P=A(s.p['raios']); u=np.clip(th/np.radians(s.p.get('thmax',165)),0,1-1e-9); n=s.nj; k=np.r_[[0]*3,np.linspace(0,1,n-2),[1]*3]; B=BSpline(k,np.eye(n),3)(u); st=np.sin(th); r=B@P[:,0]
        for q in range(1,s.nk): r=r+(B@P[:,q])*st*np.cos(q*a)
        if 'seno' in s.p:
            Z=A(s.p['seno'])
            for q in range(Z.shape[1]): r=r+(B@Z[:,q])*st*np.sin((q+1)*a)
        return r
    def S(s,th,a): r=s.R(th,a)[...,None]; return s.c+r*np.stack(np.broadcast_arrays(np.sin(th)*np.sin(a),np.cos(th),np.sin(th)*np.cos(a)),-1)
    def borda(s,a):
        aa=np.abs((np.degrees(a)+180)%360-180); y=np.interp(aa,A(s.p['borda_a']),A(s.p['borda_y'])); return y+(np.sin(a)>0)*np.interp(aa,A(s.p['borda_a']),A(s.p['borda_d'])) if 'borda_d' in s.p else y
    def az(s): nt=s.p['nt']; a=np.arange(nt)*2*np.pi/nt; w=s.p.get('concentra',.25); return a-w*np.sin(2*a)*.5 if w else a
    def superficie(s):
        p=s.p; nt,nr=p['nt'],p['nr']; a=s.az(); ye=s.borda(a); T=np.radians(np.linspace(8,p.get('thmax',165),90)); Y=s.S(T[:,None],a[None])[...,1]   # colatitude em que a superficie cruza a altura da borda
        Y=np.minimum.accumulate(Y,0); te=np.array([np.interp(-ye[j],-Y[:,j],T) for j in range(nt)]); g=np.linspace(0,1,nr+1)[1:]; g=1-(1-g)**1.35
        cn=A(p.get('centro_nucleo',s.c)); As,Al=p.get('assenta',[0,5]); G=[]
        for q in g:                                      # perto da borda a mecha assenta na cabeca
            X=s.S(te*q,a); N=A(p['nucleo']); h=np.sqrt(np.clip(1-((X[:,1]-cn[1])/N[1])**2,.02,1)); dx,dz=X[:,0]-cn[0],X[:,2]-cn[2]; L=np.hypot(dx,dz)+1e-6; pele=h/np.sqrt((dx/L/N[0])**2+(dz/L/N[2])**2)+p.get('folga',3.6); w=As*np.exp(-((1-q)*te*np.linalg.norm(X-cn,axis=1)/Al)**2); k=1-w*np.clip(L-pele,0,None)/L; G.append(np.c_[cn[0]+dx*k,X[:,1],cn[2]+dz*k])
        return A(G),te,cn
    def malha(s):
        G,te,cn=s.superficie(); topo=s.S(A(0.),A(0.))
        if 'risca' in s.p:                               # risca: sulco suave da testa ao alto, no plano x=x0
            x0,w,h=s.p['risca']; f=lambda X:h*np.exp(-((X[...,0]-x0)/w)**2)*np.clip((X[...,2]-s.c[2]+.25*s.R(A(0.),A(0.)))/6,0,1)*(X[...,1]>s.c[1]); n=lambda X:(X-s.c)/np.linalg.norm(X-s.c,axis=-1,keepdims=True); G=G-f(G)[...,None]*n(G); topo=topo-f(topo)*n(topo)
        return s.fecha(list(G),te,topo)
    def fecha(s,G,te,topo):
        p=s.p; nt=p['nt']; a=s.az(); cn=A(p.get('centro_nucleo',s.c)); E=G[-1]; th=np.maximum(te-np.radians(p.get('recuo',3)),.02); q=np.stack([np.sin(th)*np.sin(a),np.cos(th),np.sin(th)*np.cos(a)],-1); ri=1/np.sqrt(((q/A(p['nucleo']))**2).sum(1)); I=cn+q*ri[:,None]
        esp=p.get('espessura',1.); D=(I-E); L=np.linalg.norm(D,axis=1,keepdims=True); D=D/np.maximum(L,1e-6); G+=[E+D*np.minimum(esp*.25,L*.3)-A([0,.12,0]),E+(I-E)*.35,I,cn+(I-cn)*.5]
        return grade(G,topo,cn)
# ---------------- cabelo curto: calota com mechas fundidas
class CabeloCurto(Calota):
    """Calota com mechas puxadas da PROPRIA superficie (raiz fundida, ponta curva) e relevo suave no miolo. Serve a qualquer cabelo curto.
    pontas (n,3): ponta de cada mecha; mlarg, comp: meia largura e comprimento; redemoinho: direcao de onde o cabelo sai; relevo: [ondas, altura]"""
    passo=dict(Calota.passo,pontas=.4,mlarg=.25)
    _cb=[None,None,None]; _cm={}
    def base(s):
        p=s.p; ch=hash(tuple(A(p[k]).tobytes() for k in ('raios','seno','borda_a','borda_y','borda_d') if k in p))
        if CabeloCurto._cb[0]!=ch: G,te,cn=s.superficie(); CabeloCurto._cb=[ch,G,te]; CabeloCurto._cm={}
        return CabeloCurto._cb[1:]
    def malha(s):
        p=s.p; G0,te=s.base(); cn=A(p.get('centro_nucleo',s.c)); topo=s.S(A(0.),A(0.)); X=np.vstack([topo[None],G0.reshape(-1,3)]); D=np.zeros_like(X); w=A(p.get('redemoinho',[.2,.95,-.2])); w=w/np.linalg.norm(w); u=(X-s.c); R=np.linalg.norm(u,axis=1); u=u/R[:,None]
        nr,nt=G0.shape[:2]
        if 'relevo' in p:                                # gomos largos que descem do redemoinho, com curva
            k,h=p['relevo']; ck='r'
            if ck not in s._cm: c=u@w; e1=np.cross(w,[0,0,1.]); e1/=np.linalg.norm(e1); e2=np.cross(w,e1); az=np.arctan2(u@e2,u@e1); d=np.arccos(np.clip(c,-1,1)); f=az*k+1.1*np.sin(2*az+1)+1.5*np.sin(d*2.2); g=np.abs(np.sin(f/2)); s._cm[ck]=(h*(g**.8-.62)*np.clip((d-.25)/.5,0,1)*np.clip((2.4-d)/.5,0,1))[:,None]*u
            D=D+s._cm[ck]
        k0=((D**2).sum(1)+1e-9)**2; Nu=D*k0[:,None]; De=k0
        for P,l,c in zip(A(p['pontas']),A(p['mlarg']),A(p['comp'])):
            ck=(tuple(P),float(l),float(c))
            if ck not in s._cm:
                q=P-s.c; q=q/np.linalg.norm(q); ax=np.cross(q,w); ax/=np.linalg.norm(ax)+1e-9; r0=R[np.argmax(u@q)]; g=min(c/r0,.6*np.arccos(np.clip(q@w,-1,1))); b=q*np.cos(g)+np.cross(ax,q)*np.sin(g); j=np.argmax(u@b); B=X[j]; n=b; T=P-B; f=T-(T@n)*n; f/=np.linalg.norm(f)+1e-9; v=np.cross(n,f); d=X-B; tt=np.linalg.norm(T-(T@n)*n); l=max(l,s.p.get('gordura',.42)*np.linalg.norm(T)); La=max(c*.85,l,s.p.get('sem_dobra',1.25)*tt); r=np.sqrt((d@f/La)**2+(d@v/l)**2+(d@n/(1.2*La))**2); i=np.where(r<1)[0]; ph=(1-r[i]**s.p.get('ponta_exp',1.7))**1.7; sag=np.linalg.norm(T)**2/(8*r0)*1.6+.5
                s._cm[ck]=(i,np.outer(ph,T)+np.outer(4*ph*(1-ph)*sag,n)+0*ph[:,None])
                if len(s._cm)>4000: x=s._cm.get('r'); s._cm.clear(); s._cm.update({'r':x} if x is not None else {})
                i,Z=(i,np.outer(ph,T)+np.outer(4*ph*(1-ph)*sag,n))
            else: i,Z=s._cm[ck]
            k=((Z**2).sum(1)+1e-9)**2; Nu[i]+=k[:,None]*Z; De[i]+=k                 # a mecha mais forte manda, com passagem suave: sem somar deslocamentos nem degrau entre vizinhas
        D=Nu/De[:,None]; q=1-(1-np.linspace(0,1,nr+1)[1:])**1.35; bo=np.r_[1.,(np.clip((1-q)[:,None]*te[None]*np.linalg.norm(G0-s.c,axis=2)/s.p.get('beira',7.),0,1)).ravel()]; o=np.clip((D*u).sum(1),0,None); D=D-((1-bo)*o)[:,None]*u          # na beirada a mecha escorre, nao estufa
        g=D[1:].reshape(nr,nt,3); ra=np.maximum(np.linalg.norm(G0-G0.mean(1,keepdims=True),axis=2).mean(1),.5); k=np.arange(nt//2+1)[None]; g=np.fft.irfft(np.fft.rfft(g,axis=1)*np.exp(-.5*(k*s.p.get('alisa',1.2)/ra[:,None])**2)[...,None],nt,axis=1); g=gaussian_filter1d(g,1.1,axis=0,mode='nearest'); D=np.vstack([g[0].mean(0)[None],g.reshape(-1,3)])     # alisa em px (nao em indices): sem vinco entre mechas nem rasgo no alto, onde os meridianos se juntam
        X=X+D; return s.fecha(list(X[1:].reshape(nr,nt,3)),te,X[0])
# ---------------- cabelo preso: coque (elipsoide com espiral)
class Coque:
    """massa unica: centro, raio (3) da bola principal; lobos [[dx,dy,dz,rx,ry,rz]..] presos a ela por uniao suave ('funde' px) e fechados pelo envoltorio convexo, sem cintura; eixo: para onde o no aponta; voltas, sulco: espiral rasa da mecha enrolada"""
    passo=dict(centro=.2,raio=.14,lobos=.14)
    def __init__(s,p): s.p=p
    def malha(s):
        p=s.p; nr,nt=p.get('nr',56),p.get('nt',96); w=A(p['eixo']); w=w/np.linalg.norm(w); e1=np.cross([1.,0,0],w); e1/=np.linalg.norm(e1); e2=np.cross(w,e1); t=np.linspace(0,np.pi,nr+2)[1:-1,None]; a=(np.arange(nt)*2*np.pi/nt)[None]; d=np.cos(t)[...,None]*w+np.sin(t)[...,None]*(np.cos(a)[...,None]*e1+np.sin(a)[...,None]*e2); d=np.vstack([d.reshape(-1,3),w[None],-w[None]]); R=A(p['raio']); q=1/np.sqrt(((d/R)**2).sum(1)); k=p.get('funde',3.); rs=[q]
        for l in [np.r_[l[:3]*f,(R*(1-f)+l[3:]*f)*(1 if f==1 else p.get('cintura',.95))] for l in A(p.get('lobos',np.zeros((0,6)))).reshape(-1,6) for f in(.3,.65,1)]: a2=((d/l[3:])**2).sum(1); b=(d*l[:3]/l[3:]**2).sum(1); h=b*b-a2*(((l[:3]/l[3:])**2).sum()-1); rs.append((b+np.where(h>0,np.sqrt(np.maximum(h,1e-9)),-2*np.sqrt(np.maximum(-h,0))))/a2)      # raio ate a face de fora de cada lobo; fora dele cai depressa
        rs=np.stack(rs); m=rs.max(0); r=m+k*np.log(np.exp((rs-m)/k).sum(0)); H=ConvexHull(d*np.maximum(r,.5)[:,None]).equations; r=1/np.max((d@H[:,:3].T)/np.maximum(-H[:,3],1e-6),1); r=np.minimum(r,60.); g=gaussian_filter1d(gaussian_filter1d(r[:-2].reshape(nr,nt),2.,axis=0,mode='nearest'),2.,axis=1,mode='wrap'); r[-2],r[-1]=g[0].mean(),g[-1].mean(); f=a+2*np.pi*p.get('voltas',1.3)*t/np.pi*1.6; s_=np.abs(np.sin(f/2))**.6; g=g*(1+p.get('sulco',.09)*(s_-1)*np.clip(np.sin(t)*1.6,0,1)); c=A(p['centro']); G=c+d[:-2].reshape(nr,nt,3)*g[...,None]; V,F=grade(G,c+w*r[-2],c-w*r[-1]); o=V[F]-c; vol=np.einsum('ij,ij->i',o[:,0],np.cross(o[:,1],o[:,2])).sum(); return V,(F if vol>0 else F[:,::-1])
# ---------------- mecha: lamina com espessura
class Mecha:
    """cam: pontos 3D da raiz a ponta; larg, esp: por ponto; centro: para onde a lamina da as costas"""
    passo=dict(cam=.35,larg=.2)
    def __init__(s,p): s.p=p
    def malha(s):
        p=s.p; nr,nt=p.get('nr',26),p.get('nt',14); K=A(p['cam']); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))]; u/=u[-1]; t=1-(1-np.linspace(0,1,nr))**1.2; C=cub(u,K,t); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=C-A(p['centro']); N-=(N*T).sum(1)[:,None]*T; N/=np.linalg.norm(N,axis=1)[:,None]; B=np.cross(T,N); w=np.maximum(pch(u,p['larg'],t),.05); e=np.maximum(pch(u,p['esp'],t),.04); a=np.arange(nt)*2*np.pi/nt
        G=[c+np.outer(ww*np.cos(a),b)+np.outer(ee*np.sin(a),n) for c,b,n,ww,ee in zip(C,B,N,w,e)]; return grade(G)
# ---------------- tubo generico ao longo de um caminho (braco, dedo, perna, meia, manga)
class Tubo:
    """cam: pontos 3D; r1: raio no plano da frente, r2: raio em profundidade; ponta: arredondamento das pontas (0 a 1)"""
    passo=dict(cam=.5,r1=.3,r2=.3)
    def __init__(s,p): s.p=p
    def malha(s):
        p=s.p; nr,nt=p.get('nr',24),p.get('nt',20); K=A(p['cam']); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))]; L=u[-1]; t=np.linspace(0,L,nr); C=cub(u,K,t); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; z=A([0,0,1.])
        if p.get('horizontal'): T=np.tile(A([0,-1.,0]),(nr,1))
        N=np.cross(T,z); N/=np.linalg.norm(N,axis=1)[:,None]; B=np.cross(N,T); a=np.arange(nt)*2*np.pi/nt; e=2/p.get('n',2.); f=np.ones(nr); co,si=sgp(np.cos(a),e),sgp(np.sin(a),e); r1,r2=pch(u,p['r1'],t),pch(u,p['r2'],t)
        G=[c+np.outer(x*co,n)+np.outer(y*si,b) for c,n,b,x,y in zip(C,N,B,r1,r2)]
        def ponta(g,c,d,r,k):
            if k<=0: h=[]; m=g.mean(0); return [m+(g-m)*q-d*o for q,o in ((.97,.15),(.9,1.),(.5,2.))]
            return [c+(g-c)*np.cos(v)+d*np.sin(v)*r*k for v in np.radians([18,36,54,70,82])]
        a0,a1=p.get('ponta',[1,1]); r=lambda i:min(r1[i],r2[i]); return grade(ponta(G[0],C[0],-T[0],r(0),a0)[::-1]+G+ponta(G[-1],C[-1],T[-1],r(-1),a1))
# ---------------- braco com mao: braco, palma e quatro dedos numa superficie so; polegar com raiz dentro da palma
class BracoMao(Tubo):
    """cam, r1, r2: braco ate o punho (ultimo no). eixo (4,3): meio da palma, nos dos dedos, meio dos dedos, ponta; esp: meia espessura (plano da frente) e pal: meia largura da mao (profundidade) nesses nos; comp: comprimento relativo dos dedos, do minimo (tras) ao indicador (frente); polegar (4,3) e polr (4)"""
    passo=dict(cam=.5,r1=.3,r2=.3,eixo=.25,esp=.12,pal=.2,polegar=.3,polr=.1)
    def malha(s):
        p=s.p; nr,nt=p.get('nr',84),p.get('nt',112); K=np.vstack([A(p['cam']),A(p['eixo'])]); q1,q2=np.r_[A(p['r1']),A(p['esp'])],np.r_[A(p['r2']),A(p['pal'])]; u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))]; L=u[-1]; no=u[-3]; Cs=CubicSpline(u,K,axis=0,bc_type='natural'); dC=Cs.derivative(); R1,R2=PchipInterpolator(u,q1),PchipInterpolator(u,q2)
        t=np.r_[np.linspace(0,u[-4],nr//2)[:-1],np.linspace(u[-4],L,nr-nr//2+1)]; a=np.arange(nt)*2*np.pi/nt; w0=np.sin(a); md=np.clip((t-u[-5])/(u[-4]-u[-5]),0,1)[:,None]; e=2/(2+.7*md); co,si=sgp(np.cos(a)[None],e),sgp(w0[None],e)
        w=np.broadcast_to(si,(len(t),nt)); f=np.abs(np.sin(2*np.pi*np.clip(w,-1,1))); f=np.where(np.abs(w)>.75,1.,f); k=np.clip((t-no+.12*(L-no))/(.35*(L-no)),0,1)[:,None]; k=k*k*(3-2*k); sulco=1-p.get('sulco',.42)*k*(1-f**.55)     # entre os dedos a mao afina
        cp=A(p.get('comp',[.78,.94,1.,.88])); ci=np.interp(w,[-1,-.55,-.45,-.05,.05,.45,.55,1],[cp[0],cp[0],cp[1],cp[1],cp[2],cp[2],cp[3],cp[3]]); vl=np.clip(np.abs((np.mod(2*np.clip(w,-.999,.999)+2,1)-.5)*2),0,1); cl=ci-.13*(1-np.sqrt(np.clip(1-.96*vl**2,0,1)))      # cada dedo termina redondo
        x=np.clip((t-no)/(L-no),0,1)[:,None]; tt=np.where(x>0,no+(L-no)*x*(1-(1-cl)*x),t[:,None]); C=Cs(tt); T=dC(tt); T/=np.linalg.norm(T,axis=-1,keepdims=True); N=np.cross(T,A([0,0,1.])); N/=np.linalg.norm(N,axis=-1,keepdims=True); B=np.cross(N,T)
        pt=np.sqrt(np.clip(1-np.clip((x-.78)/.22,0,1)**2,0,1)); G=C+N*(R1(np.clip(tt,0,L))*co*sulco*np.maximum(pt,.02))[...,None]+B*(R2(np.clip(tt,0,L))*si*(.86+.14*pt))[...,None]
        ini=[C[0].mean(0)+(G[0]-C[0].mean(0))*np.cos(v)-T[0]*np.sin(v)*min(q1[0],q2[0]) for v in np.radians([70,45,20])]; V,F=grade(np.concatenate([A(ini),G]),None,Cs(no)); P,Fp=Tubo(dict(cam=p['polegar'],r1=p['polr'],r2=p['polr'],ponta=[1,1],nr=26,nt=20)).malha(); return np.vstack([V,P]),np.vstack([F,Fp+len(V)])
# ---------------- tranca: tres cordoes
class Tranca:
    """cam: eixo; larg: meia largura; gomos: quantos por lado; giro: direcao (graus) do lado dos gomos; cada gomo e uma gota inclinada, de fora para dentro, alternando os lados (tranca de tres)"""
    passo=dict(cam=.5,larg=.25,giro=0)
    def __init__(s,p): s.p=p
    def malha(s):
        p=s.p; K=A(p['cam']); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))]; L=u[-1]; N=p['gomos']; nr,nt=p.get('nr',20),p.get('nt',22); g=np.radians(p.get('giro',0)); e1=A([np.cos(g),0,np.sin(g)]); Vs=[];Fs=[];n=0; a=np.arange(nt)*2*np.pi/nt; v=np.linspace(0,1,nr+2)[1:-1]; pas=L/N; tl=p.get('tomba',.62)
        for k in range(int(2*N)+1):
            sg=1 if k%2 else -1; t=np.clip(k/2*pas,0,L); c=cub(u,K,t); w=float(pch(u,p['larg'],t)); T=cub(u,K,min(t+1,L))-cub(u,K,max(t-1,0)); T/=np.linalg.norm(T); x=e1-(e1@T)*T; x/=np.linalg.norm(x); z=np.cross(x,T); d=T-sg*tl*x; d/=np.linalg.norm(d); b=np.cross(z,d); H=pas*p.get('comp',1.12); r=np.sin(np.pi*v**.8)**.75; o=c+sg*x*w*p.get('fora',.42)
            curva=(v-.5)**2-.12; G=[o+d*H*(q-.5)+b*sg*cc*w*.5+np.outer(np.cos(a),b)*rr*w*p.get('gordo',.6)+np.outer(np.sin(a),z)*rr*w*p.get('fundo',.86) for q,rr,cc in zip(v,r,curva)]; V,F=grade(G,o+d*H*-.5+b*sg*.13*w*.5,o+d*H*.5+b*sg*.13*w*.5); Vs.append(V);Fs.append(F+n);n+=len(V)
        return np.vstack(Vs),np.vstack(Fs)
class Tufo:
    """ponta da tranca: gota com sulcos. topo, pe: extremos; larg: meia largura em 5 alturas"""
    passo=dict(topo=.4,pe=.4,larg=.25,fundo=.25)
    def __init__(s,p): s.p=p
    def malha(s):
        p=s.p; nr,nt=p.get('nr',34),p.get('nt',40); a=np.arange(nt)*2*np.pi/nt; t=np.linspace(0,1,nr+2)[1:-1]; f=np.sin(np.pi*np.clip(t,0,1))**.62; q=np.linspace(0,1,5); w,d=pch(q,p['larg'],t)*f,pch(q,p['fundo'],t)*f; c0,c1=A(p['topo']),A(p['pe']); G=[]
        for x,ww,dd in zip(t,w,d): r=1-p.get('sulco',.07)*np.sin(np.pi*x)*(1+np.cos(p.get('nsulcos',6)*a))/2; G.append(c0+(c1-c0)*x+np.c_[ww*r*np.cos(a),0*a,dd*r*np.sin(a)])
        return grade(G,c0,c1)
# ---------------- laco: asas com ponta + no
class Laco:
    """centro; asa: [comprimento, queda, recuo] da direcao da asa; fim: raios da boca da asa em 8 direcoes (0 = frente, 90 = cima); giro: graus em torno de y; no: meia largura, altura, fundo; lado 'ambos' gera as duas asas"""
    passo=dict(centro=.4,asa=.4,fim=.35,no=.2,giro=1.5)
    def __init__(s,p): s.p=p
    def malha(s):
        p=s.p; nr,nt=p.get('nr',22),p.get('nt',48); a=np.arange(nt)*2*np.pi/nt; f=per(A(p['fim']),a); no=A(p['no']); L,q,z=p['asa']; Vs=[];Fs=[];n=0; g=np.radians(A(p.get('giro',0)).item()); R=np.array([[np.cos(g),0,-np.sin(g)],[0,1,0],[np.sin(g),0,np.cos(g)]]); t=np.linspace(0,1,nr)
        for sg in (-1,1):
            G=[]
            for x in t:
                h=.22+.78*np.sin(np.pi/2*np.clip(x*1.04,0,1))**1.25; rr=f*h; yy,zz=rr*np.sin(a),rr*np.cos(a)
                if x<.35: k=(1-x/.35)*.35; yy=yy*(1-k)+k*no[1]*np.sin(a)*.8; zz=zz*(1-k)+k*no[2]*np.cos(a)*.8
                xx=L*(x*.93+.07*x*(np.abs(np.sin(a))**1.5)*p.get('bico',1.)); G.append(np.c_[sg*xx,yy+q*x*x,zz+z*x*x])
            m=G[-1].mean(0); fim=[m+(G[-1]-m)*[k,k,k]-A([sg*d,0,0]) for k,d in ((.94,-.35),(.8,-.6),(.5,-.6),(.25,-.6))]
            V,F=grade(G+fim); 
            if sg<0: F=F[:,::-1]
            Vs.append(V);Fs.append(F+n);n+=len(V)
        th=np.linspace(0,np.pi,12)[1:-1]; b=np.arange(24)*2*np.pi/24; V,F=grade([np.c_[no[0]*np.full(24,-np.cos(v)),no[1]*np.sin(v)**.7*np.sin(b),no[2]*np.sin(v)**.7*np.cos(b)] for v in th]); Vs.append(V);Fs.append(F+n)
        return np.vstack(Vs)@R.T+A(p['centro']),np.vstack(Fs)
# ---------------- orelha
class Orelha:
    passo=dict(centro=.3,raio=.25,abre=1.5,tomba=1.5)
    def __init__(s,p): s.p=p
    def malha(s):
        p=s.p; u,v,e=p['raio']; nt=40; a=np.arange(nt)*2*np.pi/nt; G=[]
        for r,h in [(x,-1) for x in (.25,.6,.85,.97)]+[(1.,0)]+[(x,1) for x in (.98,.9,.78,.64,.48,.3,.15)]:
            w=np.sqrt(max(0,1-r**2.6)); hh=e*(w*h if h<0 else w)+(p.get('concha',1.4)*-np.exp(-(r/.55)**4) if h>0 else 0)*(1-.45*np.clip(np.cos(a),0,1)); x,y=u*r*np.cos(a),v*r*np.sin(a); x=x*(1+.16*y/v); G.append(np.c_[x,y,np.broadcast_to(hh,nt)])
        V,F=grade(G); b,t=np.radians(p['abre']),np.radians(p['tomba']); c,q=np.cos(t),np.sin(t); V=np.c_[V[:,0]*c-V[:,1]*q,V[:,0]*q+V[:,1]*c,V[:,2]]   # u para a frente do rosto, normal para fora (-x)
        fr=A([np.sin(b),0,np.cos(b)]); no=A([-np.cos(b),0,np.sin(b)]); return A(p['centro'])+V[:,:1]*fr+V[:,1:2]*A([0,1.,0])+V[:,2:]*no,F
# ---------------- sapato boneca
class Sapato:
    """zn: posicoes ao longo do pe; larg: meia largura; alto: altura do cabedal sem corte; corte: altura da boca (acima do cabedal = fechado); sola; tira [z base, y base, z topo, y topo, meia largura, espessura]"""
    passo=dict(cx=.4,cz=.4,larg=.3,alto=.3,corte=.3,tira=.3,gira=1.)
    def __init__(s,p): s.p=p
    def contorno(s,z,m): zn=A(s.p['zn']); u=np.arccos(np.clip(1-2*(zn-zn[0])/(zn[-1]-zn[0]),-1,1))/np.pi; t=np.arccos(np.clip(1-2*(z-zn[0])/(zn[-1]-zn[0]),-1,1))/np.pi; k=np.maximum(np.sin(np.pi*u),.2)**.62; return pch(u,A(m)/k,t)*np.maximum(np.sin(np.pi*t),1e-4)**.62
    def malha(s):
        p=s.p; zn=A(p['zn']); L=zn[-1]-zn[0]; nz=60; t=np.linspace(0,1,nz+2)[1:-1]; z=zn[0]+L*(1-np.cos(np.pi*t))/2; w=s.contorno(z,p['larg']); y0=p['sola'][0]; H=pch(zn,p['alto'],z); ye=pch(p['corte'][0],p['corte'][1],z); C=A([A(p['cx']).item(),0,A(p['cz']).item()]); th=np.radians(np.r_[np.linspace(0,180,57),np.linspace(195,345,11)]); G=[]
        yb=y0-1.2; q=np.linspace(0,1,26); ex=.8
        for zz,ww,h,e in zip(z,w,H,ye):
            f=np.clip((e-yb)/(h-yb),.02,1)**(1/ex); te=np.arcsin(f); v=te*q; y=yb+(h-yb)*np.sin(v)**ex; x=ww*sgp(np.cos(v),.72)*(1+p.get('barriga',.05)*np.sin(2*v)**2); k=np.clip((h-e)*2,0,1); xe,yy=x[-1],y[-1]; x=np.r_[x,xe*A([.94,.86,.5,0])]; y=np.r_[y,yy+k*.15,yy-k*1.2,yy-k*1.4,yy-k*1.4]; b=np.linspace(np.pi,2*np.pi,13)[1:-1]; X=np.r_[x,-x[-2::-1],.95*ww*sgp(np.cos(b),.72)]; Yy=np.r_[y,y[-2::-1],yb+1.2*np.sin(b)]; G.append(np.c_[X,Yy,np.full(len(X),zz)])
        V,F=grade(G); Vs=[V];Fs=[F[:,::-1]];n=len(V)
        # sola: contorno um pouco maior, salto e arco
        nt=96; a=np.arange(nt)*2*np.pi/nt; zz=zn[0]-.6+(L+1.4)*(1-np.cos(a))/2; ww=(s.contorno(np.clip(zn[0]+L*(1-np.cos(a))/2,zn[0],zn[-1]),p['larg'])+.55)*np.sign(np.sin(a)); O=np.c_[ww,0*a,zz]; O[0,0]=O[nt//2,0]=0; c=A([0,0,(zn[0]+zn[-1])/2]); topo=p['sola'][0]+(p['sola'][1]-p['sola'][0])*np.clip((zz-zn[0])/L,0,1); ar=p['arco']; base=ar[2]*(1/(1+np.exp(-(zz-ar[0])/.35)))*(1/(1+np.exp((zz-ar[1])/1.2)))+ar[3]*np.clip((zz-(zn[-1]-7))/7,0,1)**2; G=[]
        for f,k in ((.5,0),(.93,0),(.985,.06),(1,.2),(1,.8),(.985,.95),(.93,1),(.5,1)): q=c+(O-c)*[f,1,1-(1-f)*.8]; b=base; q[:,1]=b+(topo-b)*k; G.append(q)
        V,F=grade(G); Vs.append(V);Fs.append(F+n);n+=len(V)
        gi=np.radians(A(p.get('gira',0)).item()); gir=lambda X:X@A([[np.cos(gi),0,np.sin(gi)],[0,1,0],[-np.sin(gi),0,np.cos(gi)]]) if gi else X   # pe aberto para fora
        if 'tira' not in p: return gir(np.vstack(Vs))+C,np.vstack(Fs)
        # tira
        zb,yb,zt,yt,mw,es=p['tira']; wb=np.interp(zb,z,w); q=np.linspace(-.12*np.pi,1.12*np.pi,44); cx=-(wb+p.get('folga_tira',.15))*sgp(np.cos(q),.8); h=np.clip(np.sin(q),-1,1); cy=np.where(h>0,yb+(yt-yb)*np.abs(h)**.85,yb+h*9); cx=cx*(1-.45*np.clip(-h/.3,0,1)**1.3);      # as pontas mergulham no cabedal
        cz=zb+(zt-zb)*np.clip(h,0,1); C0=np.c_[cx,cy,cz]; T=np.gradient(C0,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; d=A([0,(zb-zt)*.6/(yt-yb)*1.,1.]); d/=np.linalg.norm(d); a=np.arange(16)*2*np.pi/16; G=[]
        for c0,tt in zip(C0,T): b=d-(d@tt)*tt; b/=np.linalg.norm(b); nn=np.cross(tt,b); G.append(c0+np.outer(mw*sgp(np.cos(a),.6),b)+np.outer(es*sgp(np.sin(a),.8),nn))
        V,F=grade(G); Vs.append(V);Fs.append(F+n); return gir(np.vstack(Vs))+C,np.vstack(Fs)
def contem(V,sap,folga=1.,sobe=2.5,enche=0):
    """o que esta dentro do calcado fica dentro: abaixo da boca, limita x, y e z ao corte do sapato"""
    p=sap.p; zn=A(p['zn']); C=A([A(p['cx']).item(),0,A(p['cz']).item()]); gi=np.radians(A(p.get('gira',0)).item()); R=A([[np.cos(gi),0,np.sin(gi)],[0,1,0],[-np.sin(gi),0,np.cos(gi)]]); X=(V-C)@R.T; bo=np.interp(X[:,2],A(p['corte'][0]),A(p['corte'][1])); h=pch(zn,p['alto'],X[:,2]); bo=np.minimum(bo,h); k=np.clip((bo+sobe-X[:,1])/(sobe+1),0,1)[:,None]; Y=X.copy()
    Y[:,2]=np.clip(X[:,2],zn[0]+1.2*folga+.6,zn[-1]-1.2*folga-.6); yb=p['sola'][0]-1.2; Y[:,1]=np.maximum(X[:,1],p['sola'][0]+.5); w=sap.contorno(Y[:,2],p['larg']); q=np.clip((Y[:,1]-yb)/(h-yb),.02,.999)**1.25; m=np.maximum(w*np.sqrt(1-q*q)**.72-folga,.3); Y[:,0]=np.clip(X[:,0],-m,m); X=X+k*(Y-X)
    if enche and 'tira' in p:                            # o peito do pe encosta na tira por dentro
        zb,yb2,zt,yt,mw,es=p['tira']; wb=float(sap.contorno(A([zb]),p['larg'])[0]); h=np.clip((X[:,1]-yb2)/(yt-yb2),0,1); f=(np.abs(X[:,0])/wb)**2.5+h**2.35; g=np.clip(f,.15,1)**(-1/2.42); j=np.exp(-((X[:,2]-zb-(zt-zb)*h)/(mw+3.))**4)*np.clip((X[:,1]-np.minimum(bo,yt-3)-.3)/1.5,0,1)*(f<1); D=X-A([0,yb2,0]); D[:,2]=0; n=np.linalg.norm(D,axis=1)+1e-6; X=X+(j*np.clip(g-1-.5*es/n,0,.6))[:,None]*D
    return X@R+C
class Calca:
    """calca ou bermuda: quadril (aneis: y, larg, frente, tras, meio) + um cano por lado (tubo horizontal: cam, r1, r2 do lado x<0, espelhado no outro). Numa peca so. Serve de base (ponto, raio, eixo do cano _e) para bolso"""
    passo=dict(larg=.4,frente=.4,tras=.4,cam=.4,r1=.3,r2=.3)
    def __init__(s,p): s.p=p; s.q=Aneis({**{k:p[k] for k in ('y','larg','frente','tras','meio','nr','nt','n')},'oco':0}); s.t=Tubo(dict(cam=p['cam'],r1=p['r1'],r2=p['r2'],n=p.get('nc',3.),horizontal=1,nr=p.get('nrc',50),nt=p['nt'],ponta=[0,0]))
    def corte(s,y): K=A(s.p['cam']); k=np.argsort(K[:,1]); f=lambda v:pch(K[k,1],A(v)[k],y); return f(K[:,0]),f(K[:,2]),f(s.p['r1']),f(s.p['r2'])
    def eixo(s,y): x,z,_,_=s.corte(y); return np.array([x,z])
    def raio(s,y): x,z,w,d=s.corte(y); return w,d,d,z
    def ponto(s,a,y): x,z,w,d=s.corte(y); n=s.p.get('nc',3.); r=(np.abs(np.sin(a)/w)**n+np.abs(np.cos(a)/d)**n)**(-1/n); return np.stack(np.broadcast_arrays(x+r*np.sin(a),y,z+r*np.cos(a)),-1)
    normal=Aneis.normal
    def malha(s):
        V,F=s.q.malha(); W,H=s.t.malha(); W=W[:]; n=len(V); return np.vstack([V,W,W*[-1,1,1]]),np.vstack([F,H+n,H[:,::-1]+n+len(W)])
@functools.lru_cache(None)
def topo_calca(n1,n2,mo,mi):
    """malha da calca inteira: linhas 0..n1-1 abaixo e no gancho, n1..n1+n2-1 acima. Lado esquerdo e direito partilham os vertices do plano x=0 (costura do meio e gancho)"""
    N=n1+n2; O=np.arange(N*(mo+1)).reshape(N,mo+1); I=N*(mo+1)+np.arange(n1*(mi-1)).reshape(n1,mi-1); nl=N*(mo+1)+n1*(mi-1); mp=np.arange(nl)+nl; sh=np.zeros(nl,bool); sh[O[n1-1:,0]]=sh[O[n1-1:,mo]]=True; sh[I[n1-1]]=True; mp[sh]=np.where(sh)[0]; F=[]
    def grelha(G,inv):
        a,b,c,d=G[:-1,:-1].ravel(),G[:-1,1:].ravel(),G[1:,:-1].ravel(),G[1:,1:].ravel(); f=np.r_[np.c_[a,b,c],np.c_[b,d,c]]; return f[:,::-1] if inv else f
    Ii=np.c_[O[:n1,mo:mo+1],I,O[:n1,:1]]; L=np.r_[grelha(O,False),grelha(Ii,False)]; F=[L,mp[L][:,::-1]]
    aro=np.r_[O[0],I[0]]; cin=np.r_[O[N-1],mp[O[N-1,mo-1:0:-1]]]; return F,sh,aro,mp[aro],cin,nl
class CalcaInteira(Calca):
    """calca, bermuda ou pantalona numa superficie so: cos, quadril, gancho e duas pernas. Acima de 'gancho' a secao e a do quadril (y, larg, frente, tras, meio); abaixo, cada perna tem a sua (cam, r1, r2); a passagem e uma mistura em 'arco' px"""
    passo=dict(larg=.4,frente=.4,tras=.4,cam=.4,r1=.3,r2=.3,gancho=.25)
    dl=np.radians(50)
    def __init__(s,p): s.p=p
    def quadril(s,y): p=s.p; f=lambda v:pch(p['y'],v,y); return f(p['larg']),f(p['frente']),f(p['tras']),f(p['meio'])
    def k(s,y): h=s.p['arco']; u=np.clip((y-(A(s.p['gancho']).item()-h))/h,0,1); return u*u*(3-2*u)
    def eixo(s,y): x,z,_,_=s.corte(y); W,f,b,m=s.quadril(y); k=s.k(y); return np.array([x*(1-k)-k*W/2,z*(1-k)+k*m])
    def secao(s,q,y,dentro):
        """q 0..1: por fora vai da frente ao lado e as costas; por dentro volta das costas a frente"""
        x,z,w,d=s.corte(y); W,f,b,m=s.quadril(y); k=s.k(y); n=s.p.get('nc',3.); a=np.pi+s.dl*-1-q*(np.pi-2*s.dl) if dentro else s.dl-q*(np.pi+2*s.dl); r=(np.abs(np.sin(a)/w)**n+np.abs(np.cos(a)/d)**n)**(-1/n); X,Z=x+r*np.sin(a),z+r*np.cos(a)
        if dentro: Hx,Hz=0*q,b+(f-b)*q
        else: e=2/s.p.get('n',2.4); th=np.pi*q; C=np.cos(th); Hx=-W*np.abs(np.sin(th))**e; Hz=m+np.where(C>=0,f-m,m-b)*sgp(C,e)
        X=np.minimum(X,-.12-.33*np.clip((A(s.p['gancho']).item()-s.p['arco']-y)/6.,0,1)); return np.stack(np.broadcast_arrays((1-k)*X+k*Hx,y,(1-k)*Z+k*Hz),-1)
    def ponto(s,a,y):
        a=np.asarray(a,float); a=np.mod(a-s.dl+1e-9,2*np.pi)-2*np.pi+s.dl; fora=a>=-(np.pi+s.dl); q=np.where(fora,(s.dl-a)/(np.pi+2*s.dl),0); qd=np.clip((-np.pi-s.dl-a)/(np.pi-2*s.dl),0,1); return np.where(np.broadcast_arrays(fora,y)[0][...,None],s.secao(q,y,False),s.secao(qd,y,True))
    def cintura(s): p=s.p; return Aneis(dict(y=p['y'],larg=p['larg'],frente=p['frente'],tras=p['tras'],meio=p['meio'],n=p.get('n',2.4)))
    def malha(s):
        p=s.p; n1,n2,mo,mi=p.get('n1',56),p.get('n2',30),p.get('mo',64),p.get('mi',24); cr=A(p['gancho']).item(); y0=A(p['cam'])[:,1].min(); Y=np.r_[y0+(cr-y0)*(1-(1-np.linspace(0,1,n1))**1.35),cr+(p['y'][-1]-cr)*np.linspace(0,1,n2+1)[1:]]; F,sh,aro,aro2,cin,nl=topo_calca(n1,n2,mo,mi)
        O=s.secao(np.linspace(0,1,mo+1)[None],Y[:,None],False); I=s.secao(np.linspace(0,1,mi+1)[None,1:-1],Y[:n1,None],True); L=np.r_[O.reshape(-1,3),I.reshape(-1,3)]; L[sh,0]=0; V=np.vstack([L,L*[-1,1,1]]); Vs=[V]; Fs=list(F); n=len(V)
        for ar,sg,inv in((aro,1,False),(aro2,1,True),(cin,-1,True)):              # beira virada para dentro e fundo
            g=V[ar]; c=g.mean(0); ant=ar; m=len(ar); j=(np.arange(m)+1)%m
            for f,d in((.985,.12),(.95,1.),(.8,3.),(.45,4.)):
                h=c+(g-c)*f; h[:,1]=g[:,1]*f+c[1]*(1-f)+sg*d; Vs.append(h); nv=np.arange(m)+n; n+=m; q=np.r_[np.c_[ant,nv,ant[j]],np.c_[ant[j],nv,nv[j]]]; Fs.append(q[:,::-1] if inv else q); ant=nv
            Vs.append(Vs[-1].mean(0)[None]); q=np.c_[ant,np.full(m,n),ant[j]]; n+=1; Fs.append(q[:,::-1] if inv else q)
        return np.vstack(Vs),np.vstack(Fs)
# ---------------- remendos sobre aneis
class Faixa:
    """anel de tecido sobre a superficie 'base' entre duas curvas de altura por azimute (graus, lado simetrico)"""
    passo=dict(inf=.3,sup=.3)
    def __init__(s,p): s.p=p
    def malha(s,base):
        base=base.cintura() if hasattr(base,'cintura') else base; p=s.p; nt=p.get('nt',192); a=np.arange(nt)*2*np.pi/nt; aa=np.abs((np.degrees(a)+180)%360-180); f=(lambda q,v:np.interp(aa,q,v)) if p.get('reto') else (lambda q,v:pch(q,v,aa)); lo,hi=f(p['ang'],p['inf']),f(p.get('ang_sup',p['ang']),p['sup']); G=[]; m=p.get('nr',10); o=p['fora']
        
        if hasattr(base,'beira'):                         # sobre roupa aberta a faixa tambem abre
            yy=(lo+hi)/2; b=base.beira(np.array([np.interp(12,aa[:nt//2],yy[:nt//2])]))[0]; q=np.linspace(0,1,m); g=lambda h:np.interp(np.abs((np.degrees(h)+180)%360-180),p['ang'],p['inf']); g2=lambda h:np.interp(np.abs((np.degrees(h)+180)%360-180),p.get('ang_sup',p['ang']),p['sup']); a1=b[1]+(2*np.pi+b[0]-b[1])*np.linspace(0,1,nt//2)[None]; Y=g(a1)+(g2(a1)-g(a1))*q[:,None]; X=base.ponto(a1,Y); n=base.normal(a1,Y); c=np.minimum(1,.55+np.minimum(q,1-q)*m)[:,None,None]; O=X+n*o*c; I=X-n*p.get('dentro',.5); G=np.concatenate([O,I[:,::-1]],1); mid=(O+I)/2; h=np.concatenate([mid,mid[:,::-1]],1); G=np.concatenate([h[:1],G,h[-1:]],0); return G.reshape(-1,3),faces(*G.shape[:2])[:-2*G.shape[1]]
        k=np.linspace(0,1,m)[:,None]; y=lo+(hi-lo)*k; G+=list(base.ponto(a[None],y)+(o*np.minimum(1,.55+np.minimum(k,1-k)*m))[...,None]*base.normal(a[None],y)); k=A([.97,.5,.03])[:,None]; y=lo+(hi-lo)*k; G+=list(base.ponto(a[None],y)-p.get('dentro',.5)*base.normal(a[None],y))
        G=A(G); return G.reshape(-1,3),faces_toro(len(G),nt)
class GolaPontas:
    """gola aberta em V com pontas: inf e sup = nos [azimute, altura] da beira de fora e da beira de dentro, na mesma ordem (fundo do V, tira, entalhe, ponta, ombro, ..., costas); simetrica. A malha corre AO LONGO das beiras: sem serrilha onde elas sao ingremes"""
    passo=dict(inf=[.25,.25],sup=[.25,.25])
    def __init__(s,p): s.p=p
    def malha(s,base):
        p=s.p; I,S=A(p['inf']),A(p['sup']); n=len(I); k=p.get('sub',14); u=np.linspace(0,n-1,(n-1)*k+1); f=lambda Q:np.stack([gaussian_filter1d(np.pad(np.interp(u,np.arange(n),Q[:,c]),(9,9),mode='reflect',reflect_type='odd'),p.get('canto',1.1))[9:-9] for c in(0,1)],1); I,S=f(I),f(S); I[0,0]=S[0,0]=0; I[-1,0]=S[-1,0]=180; vira=lambda Q:np.vstack([Q,(Q*[-1,1]+[360,0])[-2:0:-1]]); I,S=vira(I),vira(S); m=p.get('nr',12); o=p['fora']; q=np.linspace(0,1,m)[:,None]; G=[]
        def P(k,of): az=np.radians(I[:,0]+(S[:,0]-I[:,0])*k); y=I[:,1]+(S[:,1]-I[:,1])*k; return base.ponto(az,y)+of*base.normal(az,y)
        for k in np.linspace(0,1,m): G.append(P(k,o*min(1,.55+min(k,1-k)*m)))
        for k in(.97,.5,.03): G.append(P(k,-p.get('dentro',.5)))
        G=A(G); return G.reshape(-1,3),faces_toro(len(G),G.shape[1])
class Bolso:
    """centro [azimute graus, altura], meio [meia largura px, meia altura px], cai: inclinacao"""
    passo=dict(centro=.5,meio=.3,cai=1.)
    def __init__(s,p): s.p=p
    def malha(s,base):
        p=s.p; nt=80; f=np.arange(nt)*2*np.pi/nt; a0,y0=p['centro']; w,h=p['meio']; co,si=np.cos(f),np.sin(f); n=np.where(si>0,14.,p.get('n',3.2)); r=(np.abs(co)**n+np.abs(si)**n)**(-1/n); x,y=w*r*co,h*r*si; x=x*(1+p.get('abre',.06)*-y/h); t=np.radians(A(p['cai']).item()); x,y=x*np.cos(t)-y*np.sin(t),x*np.sin(t)+y*np.cos(t); G=[]
        R=lambda yy:np.maximum(np.hypot(*(base.ponto(np.radians(a0),yy)[[0,2]]-(base.eixo(yy) if hasattr(base,'eixo') else [0,base.raio(yy)[3]]))),1)
        for q,o in ([(x,p['fora']) for x in (np.linspace(.08,.98,p['nq']) if 'nq' in p else (.15,.5,.85,.97))]+[(1.,p['fora']*.6),(1.,-.3),(.6,-.4),(.2,-.4)]): yy=y0+q*y; a=np.radians(a0)+q*x/R(A(y0)); G.append(base.ponto(a,yy)+o*base.normal(a,yy))
        return grade(G)
class Botao:
    passo=dict(alt=.2,raio=.1)
    def __init__(s,p): s.p=p
    def malha(s,base):
        p=s.p; rv=p.get('relevo',1.); Vs=[];Fs=[];n=0; a=np.arange(28)*2*np.pi/28
        for y0 in p['alt']:
            r=A(p['raio']).item(); e=.02; R=np.linalg.norm(base.ponto(A(e),A(y0))-base.ponto(A(-e),A(y0)))/(2*e); G=[]
            for q,o in ((.5,-.8),(.95,-.7),(1,0),(1,.55*rv),(.93,.9*rv),(.6,1.15*rv),(.25,1.2*rv)): az,yy=r*q*np.cos(a)/R,y0+r*q*np.sin(a); G.append(base.ponto(az,yy)+o*base.normal(az,yy))      # disco que acompanha a curva da base
            V,F=grade(G); Vs.append(V);Fs.append(F+n);n+=len(V)
        return np.vstack(Vs),np.vstack(Fs)
TIPOS=dict(pescoco=Pescoco,aneis=Aneis,casaco=Casaco,calota=Calota,cabelo_curto=CabeloCurto,mecha=Mecha,coque=Coque,tubo=Tubo,braco_mao=BracoMao,tranca=Tranca,tufo=Tufo,laco=Laco,orelha=Orelha,sapato=Sapato,faixa=Faixa,gola_pontas=GolaPontas,bolso=Bolso,botao=Botao,calca=Calca,calca_inteira=CalcaInteira)
def orienta(V,F):
    """faces para fora, por componente conexo"""
    import scipy.sparse as sp
    _,l=sp.csgraph.connected_components(sp.coo_matrix((np.ones(2*len(F)),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),(len(V),)*2),directed=False); F=F.copy(); lf=l[F[:,0]]
    for q in np.unique(lf):
        m=lf==q; f=F[m]; c=V[f].mean((0,1)); a,b,d=V[f[:,0]]-c,V[f[:,1]]-c,V[f[:,2]]-c
        if np.einsum('ij,ij->i',a,np.cross(b,d)).sum()<0: F[m]=f[:,::-1]
    return F
def cose(m,base):
    """manga encostada no corpo: na parte de cima a face de dentro do tubo entra 'folga' px na roupa; a de fora nao muda. Sem tubo escondido: nada para furar o peito"""
    K=A(m['cam']).copy(); r1=A(m['r1']).copy(); ys=np.linspace(base.y[0],base.y[-1],200); Ws=np.ravel(base.raio(ys)[0])*np.ones(200); tt=(K[0,1]-K[:,1])/(K[0,1]-K[-1,1])
    for i in np.where(tt<.75)[0]: fora=K[i,0]-r1[i]; den=max(K[i,0]+r1[i],-np.interp(K[i,1],ys,Ws)+m.get('folga',2.2)+m.get('fundo',6.)*max(0,1-tt[i]/.3)); K[i,0],r1[i]=(fora+den)/2,(den-fora)/2
    lz=.3*abs(K[0,1]-K[1,1]); K[0,2]=np.clip(K[0,2],K[1,2]-lz,K[1,2]+lz)                 # eixo sem quina no ombro: senao os aneis do tubo se cruzam e dobram a manga
    return dict(m,cam=K,r1=r1)
def solda(V,b,m,V0,eps=1e-6):
    """manga (lado x<0) soldada ao tronco: na costura a manga sai exatamente da superficie da roupa (frente e costas) e enche ate a sua espessura; por cima, a linha do ombro e a tangente comum roupa-manga, sem vale nem degrau. Por dentro da costura ela fica sob a roupa. V0: a manga antes de ser alargada para dentro, que da a altura"""
    V=V.copy(); ax=-V[:,0]; y=V[:,1]; Y0,Y1=b.y[0],b.y[-1]; e=2/float(b.p.get('n',2.2)); K,r1=A(m['cam']),A(m['r1']); top,pe=y.max(),K[-1,1]; r=float(np.median(r1)); f=m.get('costura_em',.93)
    ys=np.linspace(Y0+.45*(Y1-Y0),Y1,90); ws=np.maximum.accumulate(np.ravel(b.raio(ys)[0])[::-1]); yb=lambda x:np.interp(x,ws+np.arange(90)*1e-6,ys[::-1]); W=ws[int(90*.45)]
    # linha do ombro
    xb=np.linspace(.6*W,.97*W,30); q=np.linspace(.6*W,ax.max(),60); h=q[1]-q[0]; ct=lambda Q:gaussian_filter1d((Q[:,1][None]-np.abs(-Q[:,0][None]-q[:,None])/h*2.).max(1),1.2,mode='nearest'); T0,yT=ct(V0),ct(V); ok=q>=-K[0,0]-.3*r; i0=int(np.argmax(ok)); s=(T0[:,None]-yb(xb)[None])/np.maximum(q[:,None]-xb[None],.5); iA=s.argmin(1); sB=np.where(ok,s[np.arange(60),iA],-9e9); jB=int(np.argmax(sB)); xA=xb[iA[jB]]; yA=float(yb(xA)); xB,yB=q[jB],T0[jB]; yH=np.where(q<xB,yA+(yB-yA)*(q-xA)/(xB-xA),T0); yH=np.where(q>xA+3*h,gaussian_filter1d(yH,.09*W/h,mode='nearest'),yH)
    mt=np.interp(ax,q,yT); dy=np.interp(ax,q,yH)-mt; V[:,1]=y+dy*np.clip(1-(mt-y)/np.maximum(1.8*r,1.7*np.abs(dy)),0,1); den=ax<=xA+1.5; V[den,1]=np.minimum(V[den,1],yb(ax[den])+.45-4.*np.clip((xA+1.5-ax[den])/2.,0,1))
    # frente e costas
    y=V[:,1]; w,fr,ba,zm=b.raio(np.clip(y,Y0,Y1)); w=np.maximum(w,eps); pf=lambda x:np.sqrt(np.clip(1-np.clip(x/w,0,1)**(2/e),0,1))**e; xs=np.minimum(f*w,f*W); u=np.clip((ax-xs)/(1.1*r),0,1); z=V[:,2]-zm; k=np.clip((y-(top-.95*(top-pe)))/(.7*(top-pe)),0,1); k=k*k*(3-2*k)
    for sg,d in((1,fr),(-1,ba)):
        zz=sg*z; R=max(float(zz.max()),1.); li=np.where(ax>=xs,d*pf(xs)+.25+np.maximum(R-d*pf(xs),0)*np.sin(np.pi/2*u),d*pf(ax)+.25-1.6*np.clip((xs-ax)/2.,0,1)); z=np.where(zz>li,sg*(zz+k*(li-zz)),z)
    V[:,2]=z+zm; nt=72; q=len(V)//nt
    if m.get('nt')==nt:                                    # alisa a faixa da costura ao longo da propria malha
        n=q*nt; G=V[:n].reshape(q,nt,3); kk=np.clip((G[...,1]-(top-.95*(top-pe)))/(.4*(top-pe)),0,1)[...,None]
        for _ in range(8): M=.25*(np.roll(G,1,1)+np.roll(G,-1,1)+np.concatenate([G[:1],G[:-1]])+np.concatenate([G[1:],G[-1:]])); G=G+.6*kk*(M-G)
        V[:n]=G.reshape(-1,3)
    return V
def boca(m,br):
    """a boca da manga e mais larga que o braco que passa por ela"""
    if br is None: return m
    K,B=A(m['cam']).copy(),A(br['cam']); r1,r2=A(m['r1']).copy(),A(m['r2']).copy(); o=np.argsort(B[:,1])
    for i in (-3,-2,-1):
        x,z,a,b=[np.interp(K[i,1],B[o,1],v[o]) for v in(B[:,0],B[:,2],A(br['r1']),A(br['r2']))]; f0=min(K[i,0]-r1[i],x-a-1.3); f1=max(K[i,0]+r1[i],x+a+1.3); K[i,0],r1[i]=(f0+f1)/2,(f1-f0)/2; g0=min(K[i,2]-r2[i],z-b-1.3); g1=max(K[i,2]+r2[i],z+b+1.3); K[i,2],r2[i]=(g0+g1)/2,(g1-g0)/2
    return dict(m,cam=K,r1=r1,r2=r2)
class Corpo:
    """todas as pecas de cfg['moldes'] = lista de {peca, t, nome?, sobre?, ...parametros}. th: vetor dos parametros livres"""
    def __init__(s,cfg):
        s.cfg=cfg; s.P=cfg['pecas_lista']; s.M=[dict(m) for m in cfg['moldes']]; s.ix=[]; s.th0=[];s.esc=[]
        for i,m in enumerate(s.M):
            ps=dict(TIPOS[m['t']].passo); ps.update(m.get('livre',{}))
            for k,e in ps.items():
                if k not in m or not np.any(e): continue
                v=A(m[k]); n=len(s.th0); s.th0+=v.ravel().tolist(); s.esc+=(np.broadcast_to(A(e),v.shape)).ravel().tolist(); s.ix.append((i,k,v.shape,n,n+v.size))
        s.th0,s.esc=A(s.th0),A(s.esc); s.F,s.pv,s.pf,s.cv,s.bloco=None,None,None,None,[]; V=s.monta(s.th0,True); s.dono=np.zeros(len(s.th0),int)
        for i,k,_,a,b in s.ix: s.dono[a:b]=i
    def poe(s,th):
        M=[dict(m) for m in s.M]
        for i,k,sh,a,b in s.ix: M[i][k]=th[a:b].reshape(sh) if sh else float(th[a])
        return M
    def um(s,M,i):
        m=M[i]; acha=lambda k:next(x for x in M if x.get('nome')==m[k])
        if 'gola' in m and acha('gola')['t']=='gola_pontas': g=acha('gola'); mo=lambda Q:(np.maximum.accumulate(A(Q)[:,0]+np.arange(len(Q))*1e-3),A(Q)[:,1]); (a1,y1),(a2,y2)=mo(g['sup']),mo(g['inf']); m=dict(m,ang=a1,sup=y1,ang_inf=a2,inf=y2,decote=1)
        elif 'gola' in m: g=acha('gola'); m=dict(m,ang=g.get('ang_sup',g['ang']),sup=g['sup'],ang_inf=g['ang'],inf=g['inf'])
        o=TIPOS[m['t']](m)
        if 'atras_orelha' in m:                                # o cabelo recolhe por tras da orelha: largura lida na ficha de costas
            V,F=o.malha(); g=m['atras_orelha']; q=next(x for x in M if x['peca']=='orelha_e'); cy,cz=q['centro'][1:]; k=np.clip((cy+1.7*q['raio'][1]-V[:,1])/(1.7*q['raio'][1]),0,1)*np.clip((cz+.3*q['raio'][0]-V[:,2])/2.,0,1); k=k*k*(3-2*k); x=np.abs(V[:,0]); V=V.copy(); V[:,0]-=np.sign(V[:,0])*k*np.maximum(x-g*np.minimum(1,x/max(x.max(),1e-6)*.15+.9),0); return V,F
        if m['peca']=='pele_cabeca' and m['t']=='aneis':      # o alto do cranio fica um pouco abaixo do cabelo: a pele nao fura a risca
            V,F=o.malha(); V=V.copy(); h=V[:,1].max()-V[:,1].min(); k=np.clip((V[:,1]-V[:,1].max()+.2*h)/(.2*h),0,1); V[:,1]-=.045*h*k*k*(3-2*k); return V,F
        if m.get('presa'):                                     # mecha solta: raiz no couro cabeludo (sob o cabelo) e corpo encostado no rosto, nunca no ar
            q=next(x for x in M if x['nome' if 'nome' in x and x.get('nome')==m['presa'] else 'peca']==m['presa'] and x['t']=='aneis'); h=TIPOS['aneis'](q); K=A(m['cam']).copy(); y=np.clip(K[:,1],h.y[0]+.22*(h.y[-1]-h.y[0]),h.y[-1]-.12*(h.y[-1]-h.y[0])); w,f,b,zm=h.raio(y); n=float(np.array(q.get('n',2.2)).item()); K[:,2]=np.minimum(K[:,2],zm+.96*f); d=np.where(K[:,2]>zm,f,b); lim=w*np.clip(1-np.clip(np.abs(K[:,2]-zm)/d,0,1)**n,0,1)**(1/n)+np.r_[-.6,np.full(len(K)-1,m.get('solta',.8))]; K[:,0]=np.sign(K[:,0])*np.minimum(np.abs(K[:,0]),lim); return Mecha(dict(m,cam=K)).malha()
        if 'dentro_de' in m: x=acha('dentro_de'); V,F=o.malha(); return contem(V,TIPOS[x['t']](x),*m.get('contem',())),F
        if 'costura' in m: x=acha('costura'); b=TIPOS[x['t']](x); m=boca(dict(m,nt=72,nr=64),next((q for q in M if q['peca']==m['peca'].replace('manga','braco') and q['t'] in('tubo','braco_mao')),None)); V0=TIPOS[m['t']](m).malha()[0]; m=cose(m,b); V,F=TIPOS[m['t']](m).malha(); return solda(V,b,m,V0),F
        if 'decote' in m and isinstance(m['decote'],str):      # roupa aberta em V: dentro do V o tecido recua para dentro do corpo e a pele fica livre
            V,F=o.malha(); g=acha('decote'); S=A(g['sup']); z=np.interp(V[:,1],o.y,A(m['meio'])); az=np.abs(np.degrees(np.arctan2(V[:,0],V[:,2]-z))); lim=np.interp(az,np.maximum.accumulate(S[:,0]+np.arange(len(S))*1e-3),S[:,1]); k=np.clip((V[:,1]-lim-.2)/2.,0,1)[:,None]*m.get('cava',6.); d=np.c_[V[:,0],0*z,V[:,2]-z]; L=np.linalg.norm(d,axis=1,keepdims=True); V=V-d/np.maximum(L,1e-6)*np.minimum(k,L*.6); V[:,1]=np.where(V[:,1]>lim+.2,lim-2.5*np.clip(V[:,1]-lim,0,1),V[:,1]); return V,F
        if 'sobre' in m: j=next(k for k,x in enumerate(M) if x.get('nome')==m['sobre']); return o.malha(TIPOS[M[j]['t']](M[j]))
        return o.malha()
    def monta(s,th,topo=False):
        M=s.poe(th); Vs=[];F=[];pv=[];pf=[];cv=[];n=0;c=0
        if topo: s.bloco=[]
        for i,m in enumerate(M):
            V,f=s.um(M,i); d=m['peca'].endswith('_e')
            if topo: 
                f=orienta(V,f)
                for q in range(2 if d else 1): p=m['peca'][:-2]+'_d' if q else m['peca']; k=s.P.index(p); s.bloco.append((i,q,n,n+len(V))); F.append((f[:,::-1] if q else f)+n); pv+=[k]*len(V); pf+=[k]*len(f); cv+=[c]*len(V); n+=len(V); c+=1
            Vs+=[V]+([V*[-1,1,1]] if d else [])
        if topo: s.F=np.vstack(F).astype(np.int32); s.pv,s.pf,s.cv=map(np.array,(pv,pf,cv))
        return np.vstack(Vs)
    def jac(s,th,G,eps=.02):
        """gradiente de E em th, dado G = dE/dX, por diferencas; guarda J por molde para reuso"""
        M=s.poe(th); s.J={}
        for i in np.unique(s.dono):
            V0,_=s.um(M,i); J=[]
            for j in np.where(s.dono==i)[0]: t=th.copy(); h=eps*max(s.esc[j],.05); t[j]+=h; J.append((s.um(s.poe_um(t,M,i),i)[0]-V0)/h)
            s.J[i]=np.stack(J).astype(np.float32)
        return s.usa(G)
    def poe_um(s,th,M,i):
        N=list(M); N[i]=dict(M[i])
        for q,k,sh,a,b in s.ix:
            if q==i: N[i][k]=th[a:b].reshape(sh) if sh else float(th[a])
        return N
    def usa(s,G):
        g=np.zeros(len(s.th0)); H={}
        for i,q,a,b in s.bloco: H[i]=H.get(i,0)+G[a:b]*([-1,1,1] if q else [1,1,1])
        for i,J in s.J.items(): g[s.dono==i]=np.einsum('pvk,vk->p',J,H[i])
        return g
