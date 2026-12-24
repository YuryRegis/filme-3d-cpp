"""automolde.py <nome>: config completa a partir de config/auto/<nome>.json (lista de pecas e tipos + sementes) — regioes por cor e traco, cameras, moldes de corpo e roupa medidos no mapa de regioes.
Tipos: casaco (tronco aberto na frente) por_dentro (camiseta sob o casaco: ['camiseta','por_dentro','camisa']) cabeca orelha cabelo_curto cabelo_longo cabelo_preso (com {'presos':[{vista:[cx,cy,rx,ry],'lobos':[{vista:..}]}] em ate cinco vistas, null no que nao se ve,'rabo':{'perfil':[[x,y,r]..]},'soltas':[{'frente':[[x,y]..],'perfil':[[x,y]..],'larg':l}],'risca':x} em px da ficha) tranca laco_tranca laco_topo pescoco tronco saia calca manga braco perna meia tenis boneca faixa bolso botoes. Nenhum numero por personagem: o que nao se ve vem do CORPO PADRAO (fracoes medias de menina e menino, em alturas de cabeca)."""
import json,sys,numpy as np
from pathlib import Path
from scipy import ndimage as nd
AQ=Path(__file__).resolve().parent; sys.path.insert(0,str(AQ)); sys.path.insert(0,str(AQ/'config'))
from semeia import prepara,segmenta
from moldes import Aneis,Casaco,Calota,Calca,CabeloCurto
from raios_calota import raios
from nucleo import projeta,base_camera
V5=['34frente','frente','perfil','34costas','costas']
R1=lambda v:np.round(np.asarray(v,float),2).tolist()
def liso(v,s=1.): return nd.gaussian_filter1d(np.asarray(v,float),s,mode='nearest')
class Leitura:
    """mapa de regioes por vista, em coordenadas do corpo (u = px a direita do eixo, y = px acima da sola)"""
    def __init__(s,nome,d,L=None):
        s.d=d; s.P=[p for p,*_ in d['pecas']]; s.t={p:t for p,t,*_ in d['pecas']}; s.im=d.get('prancha',nome); s.L={}; s.M={}
        for v in V5:
            a=prepara(s.im,v); s.M[v]=a['M']; s.L[v]=segmenta(a,d['sementes'][v],s.P) if L is None else L[v]
        s.giro=dict({'34frente':28.,'frente':0.,'perfil':90.,'34costas':127.,'costas':180.},**d.get('guinada',{})); s.cam={}
        for v in V5: s.cam[v]=[s.giro[v],0.,0.]
        k=s.do('tipo','pescoco')+s.do('tipo','cabeca'); f=s.do('tipo','tenis')+s.do('tipo','boneca')
        for v in V5: y,x=np.where(np.isin(s.L[v],s.ids(f))); s.cam[v][2]=float(np.percentile(y,99.5)+1.)
        eixo=lambda v,ps:np.mean([(a+b)/2 for a,b in s.linhas(v,ps).values()]) if len(s.linhas(v,ps)) else None
        nk=s.do('tipo','pescoco')
        for v in ('frente','costas'):                     # eixo: meio do tronco e das pernas
            q=[p for p in s.P if s.t[p] in ('tronco','casaco','calca','saia','perna','meia','tenis','boneca','pescoco')]; s.cam[v][1]=float(np.median([(a+b)/2 for a,b in s.linhas(v,q).values()]))
        z0=2.5
        for v in ('34frente','perfil','34costas'):        # o pescoco (z ~ 2,5) acha o eixo; sem pescoco a vista, usa o tronco
            e=eixo(v,nk); e=e if e is not None else eixo(v,s.do('tipo','tronco')+s.do('tipo','casaco')); s.cam[v][1]=float(e-z0*np.sin(np.radians(s.giro[v])))
        q=[p for p in s.P if s.t[p] in ('tronco','casaco','calca','saia','bolso')]; per=s.linhas('perfil',q)
        for v in ('34frente','34costas'):                 # meio do tronco nas vistas a 3/4, com a profundidade lida no perfil
            w=s.linhas(v,q); sg=np.sin(np.radians(s.giro[v])); e=[(sum(w[y])/2-sg*sum(per[k])/2) for y in w for k in [min(per,key=lambda k:abs(k-y))] if abs(k-y)<1]; s.cam[v][1]+=float(np.median(e))
        s.A=float(max(s.cam[v][2]-np.where(s.M[v].any(1))[0][0] for v in V5))
    def do(s,_,t): return [p for p in s.P if s.t[p]==t]
    def ids(s,ps): return [s.P.index(p) for p in ps if p in s.P]
    def masc(s,v,ps): return np.isin(s.L[v],s.ids(ps))
    def linhas(s,v,ps):
        """{y do corpo: (u min, u max)}"""
        m=s.masc(v,ps); cx,cy=s.cam[v][1:]; o={}; lb,n=nd.label(m)
        if n>1: q=nd.sum(m,lb,range(1,n+1)); m=np.isin(lb,1+np.where(q>=.04*q.max())[0])      # sem respingos
        for i in np.where(m.sum(1)>=2)[0]: j=np.where(m[i])[0]; o[cy-i-.5]=(j[0]-cx,j[-1]+1-cx)
        return o
    def faixa(s,v,ps,Y,suave=1.2,apara=0):
        """extremos (min,max) nas alturas Y, interpolados e alisados; None se a peca nao aparece"""
        l=s.linhas(v,ps)
        if len(l)<3: return None
        y=np.array(sorted(l)); k=(y>=y[0]+apara)&(y<=y[-1]-apara); w=np.array([l[q][1]-l[q][0] for q in y]); k&=(w>.75*nd.maximum_filter1d(w,int(.2*s.cam[v][2]))) if apara else True; y=y[k] if k.sum()>3 else y; e=np.array([l[k] for k in y]); return np.c_[np.interp(Y,y,liso(nd.median_filter(e[:,0],5,mode='nearest'),suave)),np.interp(Y,y,liso(nd.median_filter(e[:,1],5,mode='nearest'),suave))]
    def altura(s,v,ps,q=(2,98)): y=np.array(sorted(s.linhas(v,ps))); return (np.percentile(y,q[0])-.5*(q[0]==0),np.percentile(y,q[1])+.5) if len(y) else None
    def caixa(s,v,ps): m=s.masc(v,ps); cx,cy=s.cam[v][1:]; y,x=np.where(m); return None if len(y)<4 else (x.min()-cx,x.max()+1-cx,cy-y.max()-1,cy-y.min(),x.mean()+.5-cx,cy-y.mean()-.5,len(y))
def _troca(v): return {'frente':['costas','perfil'],'costas':['frente','perfil'],'perfil':['frente','costas']}.get(v,['frente','costas','perfil'])
def _fx(l,v,ps,Y,*r):
    """medida ausente: faixa na vista pedida; se a peca nao aparece nela, outra vista (espelhada, ou meia largura em volta do eixo quando troca frente por lado)"""
    q=l.faixa(v,ps,Y,*r)
    if q is not None: return q
    for u in _troca(v):
        q=l.faixa(u,ps,Y,*r)
        if q is not None:
            print('medida ausente:',ps,'em',v,'-> usa',u)
            if 'perfil' in(u,v): h=(q[:,1]-q[:,0])/2; return np.c_[-h,h]
            return -q[:,::-1]
    raise ValueError(f'medida ausente em todas as vistas: {ps}')
def _alt(l,v,ps,*r):
    q=l.altura(v,ps,*r)
    if q is not None: return q
    for u in _troca(v):
        q=l.altura(u,ps,*r)
        if q is not None: print('altura ausente:',ps,'em',v,'-> usa',u); return q
    raise ValueError(f'altura ausente em todas as vistas: {ps}')
Leitura.fx=_fx; Leitura.alt=_alt
def membro(l,v,p,n,vert=False,base=None):
    """eixo e meia largura de uma peca comprida: n nos do alto para baixo. Cortes perpendiculares ao eixo principal"""
    m=l.masc(v,[p]); cx,cy=l.cam[v][1:]; yy,xx=np.where(m); P=np.c_[xx+.5-cx,cy-yy-.5]; c=P.mean(0); d=np.array([0,1.]) if vert else np.linalg.eigh(np.cov((P-c).T))[1][:,1]; d=d*np.sign(d[1] or 1); e=np.array([d[1],-d[0]]); t=(P-c)@d; q=(P-c)@e; t1,t0=t.max(),t.min(); t0=max(t0,(base-c[1])/d[1]) if base is not None else t0; T=np.linspace(t1,t0,n); fg=min(.13*(t1-t0),6.) if not vert else 1.5; Ti=np.clip(T,t0+fg,t1-fg); O=[]
    for a,b in zip(T,Ti):
        k=np.abs(t-b)<1.3; w=q[k] if k.sum()>1 else q; O.append([a,(w.min()+w.max())/2,max((w.max()-w.min()+1)/2,1.)])
    O=np.array(O); O[:,1]+=np.where(np.abs(T-Ti)>0,0,0); O=np.c_[c+O[:,:1]*d+O[:,1:2]*e,O[:,2]]
    return np.array(O),d
def gola_pontas(l,p,nk,b,topo,ag,lo,hi):
    """le na frente, linha a linha, a gola aberta com pontas: beira de dentro, beira de fora, ponta e entalhe. None = nao e desse tipo"""
    cx,cy=l.cam['frente'][1:]; mk=l.masc('frente',[p]); mp=l.masc('frente',nk) if nk else mk*0; R={}
    if not mk.any(): return
    for i in np.where(mk.any(1))[0]:
        for sg in(1,-1):
            c=mk[i] if sg>0 else mk[i][::-1]; x0=cx if sg>0 else mk.shape[1]-cx; d=np.diff(np.r_[0,c.astype(int),0]); a,e=np.where(d==1)[0]-x0,np.where(d==-1)[0]-x0; r=[(u,w) for u,w in zip(a,e) if w>0]
            if r: R.setdefault(round(float(cy-i-.5),2),[]).append(r)
    ys=sorted(R,reverse=True); de={y:np.mean([max(q[0][0],0) for q in R[y]]) for y in ys}; fo={y:np.mean([q[-1][1] for q in R[y]]) for y in ys}; du=[y for y in ys if sum(len(q)>1 for q in R[y])>=len(R[y])/2]; q=[fo[a]-fo[b_] for a,b_ in zip(ys[:-1],ys[1:])]
    if len(ys)<8 or max(q)<3: return
    j=int(np.argmax(q)); yp=ys[j]; ult=[r[-1] for r in R[yp]]; ponta=(np.mean([(u+w)/2 for u,w in ult]),yp-.7); fundo=cy-(np.where(mp[:,max(int(cx)-2,0):int(cx)+3].any(1))[0].max()+1) if mp.any() else ys[-1]-1
    if fundo>yp: return                                  # o decote nao passa das pontas: gola fechada
    ent=[(np.mean([(r[0][1]+r[-1][0])/2 for r in R[y] if len(r)>1]),y+.6) for y in du[:1]] or [(.5*(fo[ys[j+1]]+ponta[0]),yp+1.5)]
    ti=[y for y in ys if y<yp-1]; I_=lambda D,y:float(np.interp(y,ys[::-1],[D[k] for k in ys[::-1]])); yt=ys[0]; ym=.5*(fundo+yp); az=lambda x,y:float(np.interp(x,(lambda v:np.maximum.accumulate(v))(np.abs(b.ponto(np.radians(np.arange(0,86.)),np.full(86,min(y,topo-.5)))[:,0])),np.arange(0,86.))); no=lambda x,y:[round(az(x,y),2),round(float(min(y,topo-.6)),2)]
    larg=max(I_(fo,ym)-I_(de,ym),1.8) if ti else 2.5; di=I_(de,ym); yo=[yp+f*(yt-yp) for f in(.3,.5,.7)]; yi=[yp+f*(yt-yp) for f in(.55,.8,1.)]
    k=[i for i,a in enumerate(ag) if a>=90 and not np.isnan(lo[i])]; tr=[(ag[i],lo[i],hi[i]) for i in k]
    inf=[[0,round(float(fundo-1.5),2)],no(di+larg,ym),no(*ent[0]),no(*ponta)]+[no(I_(fo,y),y) for y in yo]+[[a,round(float(x),2)] for a,x,_ in tr]; sup=[[0,round(float(fundo),2)],no(di,ym),no(I_(de,yp+1),yp+1),no(I_(de,yp+.3*(yt-yp)),yp+.3*(yt-yp))]+[no(I_(de,y),y) for y in yi]+[[a,round(float(min(h,topo-.6)),2)] for a,_,h in tr]
    for q in(inf,sup):                                   # perto da silhueta a leitura de frente nao diz o azimute: segue reto ate o primeiro no lateral
        v=[i for i in range(4,7) if q[i][0]<42]; i0=v[-1] if v else 3
        for i in range(i0+1,7): f=(i-i0)/(7-i0); q[i]=[round(q[i0][0]+(q[7][0]-q[i0][0])*f,2),round(q[i0][1]+(q[7][1]-q[i0][1])*f,2)]
        for i in range(1,len(q)): q[i][0]=max(q[i][0],q[i-1][0]+(.3 if i<7 else 4))
        q[-1][0]=180
    return dict(inf=inf,sup=sup)
def bola5(q,cam,B3,redonda=0):
    """centro e raios 3D de um volume marcado em ate cinco vistas (px da ficha: [cx,cy,rx,ry], null = nao da para ver): minimos quadrados"""
    a=[];b=[];ar=[];br=[];n=[]
    for v in V5:
        if v not in q: continue
        x,y,rx,ry=q[v]; u=B3[v][0]; gx,gy=cam[v][1:]
        if x is not None: a.append(u);b.append(x-gx);n.append((v,'x'))
        if y is not None: a.append([0,1.,0]);b.append(gy-y);n.append((v,'y'))
        if rx is not None: ar.append(np.array(u)**2);br.append(rx**2)
        if ry is not None: ar.append([0,1.,0]);br.append(ry**2)
    a,b=np.array(a,float),np.array(b,float); c=np.linalg.lstsq(np.vstack([a,.05*np.eye(3)]),np.r_[b,0,.05*np.median(b[[k for k,x in enumerate(n) if x[1]=='y']]),0],rcond=None)[0]; m=np.mean(br); r=np.sqrt(np.clip(np.linalg.lstsq(np.vstack([np.array(ar,float),.3*np.eye(3)]),np.r_[br,[.3*m]*3],rcond=None)[0],.3*m,3*m)); return c,(np.full(3,r.mean()) if redonda else r),{f'{v} {k}':round(float(e),1) for (v,k),e in zip(n,a@c-b)}
def simplifica(x,y,tol):
    """contorno de poucos cantos (Douglas-Peucker): tira o serrilhado do pixel e guarda pontas e vertice"""
    x,y=np.asarray(x,float),np.asarray(y,float); g=[0,len(x)-1]; f=.35         # f: graus -> px aproximado
    while 1:
        g=sorted(g); e=np.abs(np.interp(x,x[g],y[g])-y); i=int(e.argmax())
        if e[i]<=tol or i in g: return np.interp(x,x[g],y[g])
        g.append(i)
def tipico(x,y): return lambda t:np.interp(t,x,y)
def esquerda(l,v,p):
    """a peca _e, ou a _d espelhada quando ela aparece melhor (frente e costas)"""
    return p
def constroi(nome,d,L=None,log=print):
    l=Leitura(nome,d,L); M=[]; P=l.P; T=l.t
    def m(peca,t,**k): M.append(dict(peca=peca,t=t,**k))
    cab=l.do('tipo','cabeca')[0]; hair=[p for p in P if T[p].startswith('cabelo')][0]; q=l.linhas('frente',[cab]); Yq=np.array(sorted(q)); chin=Yq[0]-.5; top=l.alt('frente',[hair],(0,99.5))[1]; H=(top-chin)/1.11; dorso=[p for p in P if T[p] in('tronco','casaco','saia','calca')]; log(f'A={l.A:.0f} queixo={chin:.1f} cabeca H={H:.1f}')
    # ---- cabelo preso: coque, rabo e mechas soltas viram moldes proprios e saem do mapa antes de medir a calota
    L0=l.L; extra=next((x[2] for x in d['pecas'] if x[0]==hair and len(x)>2),{}) if T[hair]=='cabelo_preso' else {}; presos=[]
    if extra:
        cp,yp=l.cam['perfil'][1:]; B3={v:base_camera(l.cam[v][0],0) for v in V5}; l.L={v:q.copy() for v,q in L0.items()}; bolas=[]
        for q in extra.get('presos',[]):
            c3,r3,dv=bola5(q,l.cam,B3); log('coque: centro',R1(c3),'raio',R1(r3),'desvio por vista (px)',dv); lob=[]
            for o in q.get('lobos',[]):                  # o que esta escondido de frente e de costas herda centro e largura da bola principal
                esc=not any(v in o and o[v][0] is not None for v in('frente','costas')); o2={**o,**({'costas':[-c3[0]+l.cam['costas'][1],None,r3[0],None]} if esc else {})}; c_,r_,_d=bola5(o2,l.cam,B3); c_[0]=c3[0] if esc else c_[0]; r_[0]=r3[0] if esc else r_[0]; lob.append((c_,r_))
            presos.append((c3,r3,[[*(o[0]-c3),*o[1]] for o in lob])); bolas+=[(c,r+.8) for c,r in [(c3,r3)]+lob]
        rabo=[[0,yp-y,x-cp,r] for x,y,r in extra.get('rabo',{}).get('perfil',[])]; bolas+=[(np.array(q[:3]),np.full(3,q[3]+.8)) for a,b in zip(rabo[:-1],rabo[1:]) for q in np.linspace(a,b,8)]
        soltas=[]
        for q in extra.get('soltas',[]):
            f,g=np.array(q['frente'],float),np.array(q['perfil'],float); n=len(f); fx=-np.abs(f[:,0]-l.cam['frente'][1]); fy=l.cam['frente'][2]-f[:,1]; gy,gz=yp-g[:,1],g[:,0]-cp; o=np.argsort(gy); z=np.interp(fy,gy[o],gz[o]); soltas.append((np.c_[fx,fy,z],q['larg'])); bolas+=[(k*[s_,1,1],np.full(3,q['larg']+.9)) for a,b in zip(soltas[-1][0][:-1],soltas[-1][0][1:]) for k in np.linspace(a,b,6) for s_ in(1,-1)]
        for v in V5:
            cx_,cy_=l.cam[v][1:]; yy,xx=np.where(l.L[v]==P.index(hair)); U=np.c_[xx+.5-cx_,cy_-yy-.5]; fora=np.zeros(len(U),bool)
            for c3,r3 in bolas: u=B3[v][0]; ru=np.sqrt(((u*r3)**2).sum()); fora|=((U[:,0]-u@c3)/ru)**2+((U[:,1]-c3[1])/r3[1])**2<1
            l.L[v][yy[fora],xx[fora]]=-1
        top=max(l.alt(v,[hair],(0,99.5))[1] for v in('frente','perfil')); H=(top-chin)/1.09; log(f'cabelo preso: {len(presos)} coque(s), {len(rabo)} nos de rabo, {len(soltas)} mecha(s) solta(s) por lado; H={H:.1f}')
    # ---- cabeca: forma padrao em alturas de cabeca, escala e fundo medidos
    tn=np.array([0,.046,.12,.225,.38,.55,.775,1.]); wn=np.array([0,.46,.76,.935,1,.99,.86,0]); Y=chin+tn*H; f=l.fx('frente',[cab],Y); pf=l.fx('perfil',[cab],Y); W=np.abs(f).mean(1); w0=np.max(W[2:5]); larg=wn*w0; larg[1:4]=.5*larg[1:4]+.5*np.minimum(W[1:4],w0)
    fr=np.array([.36,.44,.475,.475,.465,.485,.45,.03])*H; tr=np.array([.36,.2,.09,-.04,-.28,-.36,-.35,.03])*H; me=np.array([.36,.28,.17,.08,.045,.043,.03,.03])*H; de=np.median((pf[:,1]-fr)[[1,4]]); fr[:-1]+=de; tr[:3]+=de; me[:3]+=de*np.array([1,.7,.4])
    Yn=np.arange(chin+.1*H,chin+.5*H,.5); pn=l.fx('perfil',[cab],Yn,.6)[:,1]; ny=float(Yn[pn.argmax()]) if pn.argmax()>2 else chin+.3*H; na=float(np.clip(pn.max()-np.interp(ny,Y,fr),.02*H,.09*H)); g=ny-chin; k=H/70
    m(cab,'aneis',nr=130,nt=176,fecha='redondo',y=R1([chin,chin+H]),ynos=R1(Y),meio=R1(me),larg=R1(larg),frente=R1(fr),tras=R1(tr),n=2.35,livre=dict(larg=[0]+[.5]*5+[0]*2,frente=[0]+[.5]*5+[0]*2,tras=[0,.5,.5,.5]+[0]*4),
      relevos=[dict(y=ny,cima=5*k,baixo=2*k,lado=2.6*k,amp=na,ec=1.5,abre=.2),dict(y=chin+.66*g,cima=1.6*k,baixo=1.1*k,lado=3.6*k,amp=.5),dict(y=chin+.52*g,cima=1.*k,baixo=1.7*k,lado=3.4*k,amp=.5)])
    lado=lambda ps,ts:[p for p in ps if T[p] in ts and p.endswith('_e')]
    for p in lado(P,['orelha']):
        b=l.caixa('perfil',[p]) or l.caixa('perfil',[p[:-1]+'d']); fb=l.caixa('frente',[p]); y0=b[5]; h=(b[3]-b[2])/2; m(p,'orelha',centro=R1([-(w0+.04*H),y0,b[4]]),raio=R1([max((b[1]-b[0])/2,.55*h),h,.042*H]),abre=42,tomba=8)
    # ---- cabelo: massa por meias medidas; linha do cabelo lida no mapa
    ps=[hair]; curto=T[hair]=='cabelo_curto'; sob=.02*H if curto else 0; cyh=chin+.53*H; bx=l.caixa('frente',ps); bp=l.caixa('perfil',ps); Yh=np.linspace(chin+.45*H,chin+.85*H,9); fh=l.fx('frente',ps+[cab]+([] if extra else [p for p in P if T[p]=='orelha']),Yh,2); fp=l.fx('perfil',ps+[cab],Yh,2); rx=np.abs(fh).max(0).mean()-sob; zf=np.percentile(fp[:,1],70)-sob; zb=-np.percentile(fp[:,0],15)-sob; zb=max(zb,.43*H) if extra else zb; base=min(l.alt('costas',ps)[0],l.alt('perfil',ps)[0]); nuc=[.92*w0,.45*H,.43*H]
    m(hair,hair_t:='cabelo_curto' if curto else 'calota',centro=R1([0,cyh,0]),raios=raios(rx,top-cyh-sob,max(cyh-base+.06*H,.45*H),zf,zb,ovo=0 if curto else .35 if extra else .2),seno=[[0,0]]*8,nucleo=R1(nuc),centro_nucleo=R1([0,chin+.52*H,.043*H]),nr=90 if curto else 64,nt=512,concentra=0,recuo=4,assenta=[.65,.085*H],borda_a=[0,180],borda_y=[chin,chin])
    ba,by,bd=linha_cabelo(l,M[-1],hair,chin,H); M[-1].update(borda_a=R1(ba),borda_y=R1(by),borda_d=R1(bd),livre=dict(borda_y=[.35]*(len(ba)-1)+[.1],borda_a=[0]+[.25]*(len(ba)-2)+[0]))
    if curto:
        from mechas_contorno import pontas3d
        pt=pontas3d({v:(l.L[v],l.M[v]) for v in V5},l.cam,P.index(hair),[0,cyh,0],dist=.16*H,escala=max(H/72,.6)); log('mechas no contorno',len(pt)); M[-1].update(pontas=[x[0] for x in pt],mlarg=[x[1] for x in pt],comp=[x[2] for x in pt],redemoinho=[0,.95,-.3],relevo=[9,round(.02*H,2)])
    if extra:
        l.L=L0; M[-1]['nr']=80; M[-1]['livre']['raios']=.22      # a calota nao cresce para engolir o coque
        if 'risca' in extra: M[-1]['risca']=R1([extra['risca']-l.cam['frente'][1],.028*H,.018*H])
        for c3,r3,lo in presos:
            e=np.array(c3)-[0,cyh,0]; d3=np.linalg.norm(e); f=(r3*np.abs(e/d3)).sum(); toca=d3-f-1/np.sqrt((((e/d3)/np.array([rx,top-cyh,zb]))**2).sum()); c4=c3-e/d3*max(0,toca+.25*f); log('coque: folga ate a cabeca',round(float(toca),1)); m(hair,'coque',centro=R1(c4),raio=R1(r3),lobos=[R1(x) for x in lo],eixo=R1(e/d3*10))      # sempre afundado na cabeca: nunca solto
        if rabo: q=np.array(rabo); m(hair,'tubo',cam=R1(q[:,:3]),r1=R1(q[:,3]),r2=R1(q[:,3]),ponta=[1,1.5],nr=50,nt=40)
        for K,w in soltas:
            n=len(K); t=np.linspace(0,1,n)
            for sg in(1,-1): m(hair,'mecha',cam=R1(K*[sg,1,1]),larg=R1(w*np.interp(t,[0,.35,.75,1],[.8,1,.8,.12])),esp=R1(.5*w*np.interp(t,[0,.35,.75,1],[.8,1,.8,.12])+.2),centro=R1([0,cyh,.05*H]))
    # ---- pescoco e tronco
    nk=l.do('tipo','pescoco'); tro=l.do('tipo','tronco')+l.do('tipo','casaco'); a=l.alt('frente',nk); gola=[p for p in P if T[p]=='faixa' and p.startswith('gola')]
    for p in nk:
        y=np.linspace(a[0]-.1*H,chin+.24*H,6); f=l.fx('frente',nk,y,.8); g=l.faixa('perfil',nk,y,.8); g=g if g is not None else np.c_[-np.abs(f).mean(1)+2,np.abs(f).mean(1)+2]; w=np.abs(f).mean(1); w[0]*=1.2; w[-2:]=np.minimum(w[-2:],w[2]*1.1); c=g.mean(1); h=(g[:,1]-g[:,0])/2; h=np.minimum(h,1.25*np.median(w))
        m(p,'aneis',nr=18,nt=64,y=R1(y),meio=R1(c),larg=R1(w),frente=R1(c+h),tras=R1(c-h),n=2,livre=dict(larg=[0]+[.3]*4+[0],frente=[0]+[.4]*4+[0],tras=[0]+[.4]*4+[0]))
    for p in tro:
        mg=[q for q in P if T[q]=='manga']; y0=min(l.alt(v,[p],(0,100))[0] for v in('frente','costas')); y1=l.alt('costas',gola+[p] if gola else [p],(0,99))[1]; y=np.r_[y0,y0+.012*l.A,np.linspace(y0+.05*l.A,y1-.13*H*1.,6),y1-.06*H,y1+.02*H]; ym=np.maximum(y,y0+.03*l.A); cc=l.fx('costas',[p],ym); w=(np.abs(l.fx('frente',[p],ym)).mean(1)+np.abs(cc).mean(1))/2; g=l.fx('perfil',[p]+[q for q in mg if q.endswith('_e')],ym); nw=np.abs(l.fx('frente',nk,[a[0]+2.])).mean()
        w[-1]=nw*1.12; w[-2]=min(w[-2],nw*1.8); g[-2:]=g[-2:]*.5+.5*(np.array([[-1.,1.]])*nw*1.15+2.5); c=np.full(len(y),float(np.median(g.mean(1)))); w=np.maximum(w,.6*nw); g[:,1]=np.maximum(g[:,1],c+.5*nw); g[:,0]=np.minimum(g[:,0],c-.5*nw)
        n=len(y); m(p,'aneis',nome=p,nr=80,nt=160,y=R1(y),meio=R1(c),larg=R1(w),frente=R1(g[:,1]),tras=R1(g[:,0]),n=2.5,oco=.3,livre=dict(larg=[.4]*(n-2)+[0,0],frente=[.4]*(n-2)+[0,0],tras=[.4]*(n-2)+[0,0]),pregas=dict(num=6,amp=[0]*8,nivel=[0]*8,barra=0))
        if T[p]=='casaco':                                # abertura lida na vista de frente: vao da propria peca em volta do eixo
            B=M[-1]; B['t']='casaco'; mk=l.masc('frente',[p]+gola); cx,cy=l.cam['frente'][1:]; ya=np.linspace(y0+1,l.alt('frente',[p],(0,99))[1]-1,8); ab=[]
            for yy in ya:
                L_=[]
                for i in range(max(int(cy-yy)-2,0),int(cy-yy)+3):
                    j=np.where(mk[min(i,mk.shape[0]-1)])[0]+.5-cx; e,q=j[j<0],j[j>0]; L_.append([-e.max() if len(e) else np.nan,q.min() if len(q) else np.nan])
                ab.append([np.median(c[~np.isnan(c)]) if (~np.isnan(c)).any() else np.nan for c in np.array(L_).T])
            ab=np.array(ab)
            for k in(0,1):
                if np.isnan(ab[:,k]).all(): print('medida ausente: beira do casaco, usa o outro lado'); ab[:,k]=-ab[:,1-k]
            ab=np.stack([liso(np.interp(ya,ya[~np.isnan(ab[:,k])],ab[~np.isnan(ab[:,k]),k]),.7) for k in(0,1)],-1); B.update(y_abre=R1(ya),abre=R1(ab)); del B['pregas']
            for q,tt,*z in d['pecas']:
                if tt=='por_dentro' and z[0]==p:
                    r=l.alt('frente',[q],(0,100)); yi=np.r_[np.linspace(r[0],r[1]-.12*H,6),r[1]-.04*H,r[1]+.03*H]; f=[np.interp(yi,y,x) for x in(w,g[:,1],g[:,0])]; f[0]=f[0]-2.6; f[1]=f[1]-2.2; f[2]=f[2]+2.6; f[0][-1]=min(f[0][-1],nw*1.15); m(q,'aneis',nome=q,nr=60,nt=120,y=R1(yi),meio=[B['meio'][0]]*8,larg=R1(f[0]),frente=R1(f[1]),tras=R1(f[2]),n=2.5,oco=.3,livre=dict(larg=0,frente=[.4]*8,tras=0))
    for p in l.do('tipo','saia'):
        ex=[x[0] for x in d['pecas'] if x[1]=='bolso' and x[2]==p]; r=l.alt('frente',[p],(0,100)); r2=l.alt('perfil',[p],(0,100)); y=np.linspace(min(r[0],r2[0])+1,r[1]+.008*l.A,7); ym=np.maximum(y,y[0]+.035*l.A); f=(np.abs(l.fx('frente',[p]+ex,ym)).mean(1)+np.abs(l.fx('costas',[p]+ex,ym)).mean(1))/2; g=l.fx('perfil',[p]+ex,ym); c=g.mean(1); m(p,'aneis',nome=p,nr=90,nt=288,y=R1(y),meio=R1(c),larg=R1(f),frente=R1(g[:,1]),tras=R1(g[:,0]),n=2.1,oco=1,pregas=dict(num=12,fase=0,amp=[.8]*8,nivel=[0]*8,barra=.4))
    for p in l.do('tipo','calca'):
        ex=[p]+[x[0] for x in d['pecas'] if x[1]=='bolso' and x[2]==p]; r=l.alt('frente',ex,(0,100)); mk=l.masc('frente',ex); cx,cy=l.cam['frente'][1:]; c0=int(round(cx)); g0=[cy-i for i in range(mk.shape[0]) if cy-i<r[1] and cy-i>r[0] and not mk[i,max(c0-3,0):c0+4].all()]; cr=max(g0) if g0 else r[0]+.55*(r[1]-r[0]); cr=float(np.clip(cr,r[0]+.35*(r[1]-r[0]),r[1]-.12*l.A)); log(f'gancho em {cr:.0f} de {r[0]:.0f} a {r[1]:.0f}')
        y=np.array([cr-.004*l.A,cr+.015*l.A,cr+.45*(r[1]-cr),r[1]+.035*l.A]); w=(np.abs(l.fx('frente',ex,y,1.2,.03*l.A)).mean(1)+np.abs(l.fx('costas',ex,y,1.2,.03*l.A)).mean(1))/2; g=l.fx('perfil',ex,y,1.2,.03*l.A); c=g.mean(1); fz=np.array([.62,.88,1,1])
        n=5 if r[0]>.15*l.A else 7; yt=np.linspace(r[1]-.02*l.A,r[0]+.3,n); ym=np.maximum(yt,r[0]+.03*l.A); fe,co,pe=l.fx('frente',ex,ym,1.2,.03*l.A),l.fx('costas',ex,ym,1.2,.03*l.A),l.fx('perfil',ex,ym,1.2,.03*l.A); fora=(np.abs(fe).mean(1)+np.abs(co).mean(1))/2; den=np.full(n,.3)
        for i,yy in enumerate(ym):
            j=int(cy-yy); 
            if 0<=j<mk.shape[0] and not mk[j,c0]:
                k=np.where(~mk[j])[0]; k=k[np.abs(k+.5-cx)<.6*fora[i]]; den[i]=max(.3,(k.max()-k.min()+1)/2) if len(k) else .3
        den=liso(den,.6); hz=(pe[:,1]-pe[:,0])/2; zf,zt=[np.interp(y,yt[::-1],q[::-1]) for q in(pe[:,1],pe[:,0])]; s=l.A/300; w=np.interp(y,yt[::-1],fora[::-1])-3.*s; fr_,tr_=zf-np.array([10,4.5,2.5,2])*s,zt+np.array([12,8,4.5,3.5])*s; m(p,'calca',nome=p,nr=24,nt=96,y=R1(y),meio=R1(c),larg=R1(w),frente=R1(fr_),tras=R1(tr_),n=2.8,nc=3. if r[0]>.15*l.A else 2.5,cam=R1(np.c_[-(fora+den)/2,yt,pe.mean(1)]),r1=R1((fora-den)/2),r2=R1(hz*.97),livre=dict(larg=.1,frente=.2,tras=.2))
    bs={x['nome']:x for x in M if 'nome' in x}; obj=lambda n:{'calca':Calca,'casaco':Casaco}.get(bs[n]['t'],Aneis)(bs[n])
    # ---- faixas (gola, cinto): alturas por azimute lidas onde a camera ve de frente
    for p,t,*r in d['pecas']:
        if t!='faixa': continue
        b=obj(r[0]); ag=[0,15,30,50,70,90,120,150,180]; lo=[];hi=[]; yc=np.mean(l.altura('frente',[p]) or l.altura('costas',[p]) or l.alt('perfil',[p])); topo=bs[r[0]]['y'][-1]
        for az in ag:
            S=[]
            for v in V5:
                for sg in (1,-1):
                    gi,cx,cy=l.cam[v]; dl=abs((sg*az+gi+180)%360-180)              # azimute +a aparece de frente quando a guinada e -a
                    if dl>48: continue
                    y=yc
                    for _ in range(3):
                        X=b.ponto(np.radians(sg*az),min(y,topo-.5)); u=X@base_camera(gi,0)[0]; j=int(u+cx); mk=l.masc(v,[p])
                        if not 0<=j<mk.shape[1] or mk[:,j].sum()<2: break
                        i=np.where(mk[:,j])[0]; y=cy-i.mean()-.5
                    else: S.append((cy-i[-1]-1,cy-i[0],np.cos(np.radians(dl))))
            if S: S=np.array(S); lo.append(np.average(S[:,0],weights=S[:,2]));hi.append(np.average(S[:,1],weights=S[:,2]))
            else: lo.append(np.nan);hi.append(np.nan)
        if p.startswith('gola') and bs[r[0]]['t']!='casaco':     # gola de pontas / decote: na frente as duas curvas sao lidas coluna a coluna (V e pontas)
            cx,cy=l.cam['frente'][1:]; mk=l.masc('frente',[p]); mp=l.masc('frente',nk); ln=mk.shape[1]; F_=[]; af=[0,3,6,9,12,16,20,25,30,36,42,48,55,62]; col=np.where(mk.any(0))[0]; fundo=np.where(mp.any(1))[0].max()+1 if nk and mp.any() else 0; v=mk[:,int(cx)-1:int(cx)+2].sum()<2 and fundo
            for a in af:
                S=[]
                for sg in(1,-1):
                    y=yc
                    for _ in range(6):
                        x=b.ponto(np.radians(sg*a),min(y,topo-.5))[0]; j=int(np.clip(x+cx,0,ln-1)); i=np.where(mk[:,j])[0]
                        if len(i)<2: break
                        y=.5*y+.5*(cy-i.mean()-.5)
                    else: S.append((cy-i[-1]-1,cy-i[0]))
                F_.append(np.mean(S,0) if S else (np.nan,np.nan))
            F_=np.array(F_)
            if v:                                            # V: as duas curvas se juntam no fundo do decote
                F_[0]=[cy-fundo-1.4,cy-fundo]
            if (~np.isnan(F_[:,0])).sum()>4:
                k=~np.isnan(F_[:,0]); ag2=[a for a in ag if a>af[-1]]; ln_=np.array([lo[ag.index(a)] for a in ag2]); hn_=np.array([hi[ag.index(a)] for a in ag2]); ag=af+ag2; af=[a for a,q in zip(af,k) if q or a<af[np.where(k)[0].max()]]; F_=F_[:len(af)]; k=k[:len(af)]; lo=np.r_[np.interp(af,np.array(af)[k],F_[k,0]),ln_]; hi=np.r_[np.maximum.accumulate(np.interp(af,np.array(af)[k],F_[k,1])),hn_]; ag=af+ag2; lo,hi=[simplifica(ag,q,1.5) for q in(lo,hi)]; reta=True; xm=np.mean([abs(q) for q in l.caixa('frente',[p])[:2]]); lo=np.array([next((y for y in np.arange(y0,h-1.2,.4) if abs(b.ponto(np.radians(a),min(y,topo-.5))[0])<=xm),h-1.2) for a,y0,h in zip(ag,lo,hi)]); log('gola lida na frente, decote em V' if v else 'gola lida na frente')
        if p.startswith('gola') and bs[r[0]]['t']!='casaco':
            gp=gola_pontas(l,p,nk,b,topo,ag,lo,hi)
            if gp: log('gola de pontas em V:',gp); m(p,'gola_pontas',sobre=r[0],fora=1.,**gp,livre=dict(inf=[[0,.2]]+[[.3,.25]]*3+[[.2,.2]]*3+[[0,.15]]*(len(gp['inf'])-7),sup=[[0,.2]]+[[.3,.25]]*3+[[.2,.2]]*3+[[0,.15]]*(len(gp['inf'])-7))); continue
        lo,hi=[np.interp(ag,np.array(ag)[~np.isnan(x)],np.array(x)[~np.isnan(x)]) if (~np.isnan(x)).any() else np.full(len(ag),yc) for x in (np.array(lo),np.array(hi))]; reta=len(ag)>9; sv=.01 if reta else .7; hi=np.minimum(liso(hi,sv),topo-.6); lo=np.minimum(liso(lo,sv),hi-1.2)
        m(p,'faixa',sobre=r[0],nr=14,ang=ag,inf=R1(lo),sup=R1(hi),fora=1.,**({'reto':1} if reta else {}))
        if p.startswith('gola') and nk and bs[r[0]]['t']!='casaco': m(nk[0],'faixa',sobre=r[0],nr=8,ang=ag,inf=R1(hi-.4),sup=[round(topo,2)]*len(ag),fora=.4,livre=dict(inf=0,sup=0))
    # ---- membros
    def zr(p,Y,pad,meio):
        """profundidade e meia espessura no perfil (a peca do lado de ca)"""
        g=l.faixa('perfil',[p],Y); 
        if g is None or len(l.linhas('perfil',[p]))<6: g=l.faixa('perfil',[p[:-1]+'d'],Y)
        if g is None: return np.full(len(Y),meio),np.full(len(Y),pad)
        z=g.mean(1); h=(g[:,1]-g[:,0])/2; return (np.polyval(np.polyfit(Y,z,min(2,len(Y)-1)),Y) if len(Y)>3 else z),(liso(np.minimum(h,1.3*np.median(h)),.8) if len(Y)>3 else h)
    def ambos(p,n,vert=False,base=None,q50=50):
        """media de frente e costas, lados _e e _d espelhados, no lado x<0"""
        S=[]
        for v in('frente','costas'):
            for q,sg in((p,1),(p[:-1]+'d',-1)):
                if q in P and l.masc(v,[q]).sum()>25: o,_=membro(l,v,q,n,vert=vert,base=base); s2=sg*(-1 if v=='costas' else 1); o[:,0]*=s2; S.append(o)
        S=np.array(S); 
        if not len(S): return None
        o=np.median(S,0); o[:,2]=np.percentile(S[:,:,2],q50,axis=0); return o
    for p in lado(P,['manga']):
        br=p.replace('manga','braco'); o=ambos(p,5,q50=70); yt,yb=o[0,1],o[-1,1]; z,r2=zr(p,o[:,1],.09*H,0); r2=np.minimum(r2,1.7*np.median(o[:,2])); dr=(o[1]-o[0])[:2]; o[0,:2]=o[1,:2]-.55*dr+[.02*H,0]; o[0,2]=.62*o[1,2]; r2[0]=.7*r2[1]
        lon=len(o); m(p,'tubo',cam=R1(np.c_[o[:,:2],z]),r1=R1(o[:,2]),r2=R1(r2),ponta=[1,0],nr=40,nt=56)
    for p in lado(P,['braco']):
        o=ambos(p,24); y=o[:,1]; ya=y[0]; yb=float(np.median([l.caixa(v,[q])[2] for v in('frente','costas') for q in(p,p[:-1]+'d') if l.caixa(v,[q])]))+1.; hl=.094*l.A; yw=yb+hl; k=(y>yb+.07*l.A)&(y<yb+.125*l.A); 
        if k.sum()>1 and ya>yb+.16*l.A: i=np.where(k)[0]; yw=float(y[i[o[i,2].argmin()]])
        yw=min(yw,ya); I=lambda c,yy:np.interp(yy,y[::-1],o[::-1,c]); S=(yw-yb)/28.; T0=np.linspace(ya,yw,5) if ya>yw+6 else np.array([ya+4,ya]); xs=I(0,T0); z,r2=zr(p,T0,.06*H,2); r1=I(2,T0); r1=liso(r1,.6); r2=np.minimum(r2,1.45*r1); dr=(I(0,ya)-I(0,ya-8))/8. if ya>yb+20 else .1
        if ya<=yw+6: r1=np.full(2,.62*r1[-1]); r2=np.full(2,.7*r2[-1])
        sobe=10.; C=np.c_[xs,T0,z]; C=np.vstack([[C[0,0]+dr*sobe,ya+sobe,C[0,2]],C]); r1=np.r_[r1[0]*.55,r1]; r2=np.r_[r2[0]*.55,r2]; pw=C[-1]; zm,_=zr(p,np.array([yw-.62*hl]),4,pw[2]); zm=float(zm[0]); mx=I(0,yw-.7*hl); kz=lambda q:pw[2]+(zm-pw[2])*q
        palma=np.array([[mx*.45+pw[0]*.55-.8*S,yw-11*S,kz(.7)],[mx-.6*S,yw-19*S,kz(1)]]); rp=zr(p,np.array([yw-.5*hl]),8*S,0)[1][0]; rp=float(np.clip(rp,6*S,9.5*S)); n=len(C); m(p,'tubo',cam=R1(np.vstack([C,palma])),r1=R1(np.r_[r1,5*S,4*S]),r2=R1(np.r_[r2,rp,rp]),ponta=[1,.7],nr=48,nt=36,livre=dict(r1=[0]+[.3]*(n+1),r2=[0]+[.3]*(n+1)))
        for q,tip in ((5.6,yb+.5),(1.4,yb-1.),(-2.8,yb+.5),(-6.9,yb+3.4)):
            s=rp/8.; z0=zm+(q+.4)*s; x0=I(0,yb+.45*hl); x1=I(0,yb+2); m(p,'tubo',cam=R1([[x0+.8*S,yw-15*S,zm+(z0-zm)*.9],[x0-.8*S,yw-20.5*S,z0],[(x0+x1)/2-.8*S,tip+4.5*S,z0],[x1,tip+1.8*S,z0]]),r1=R1(np.array([2.6,2.6,2.4,1.8])*S),r2=R1(np.array([2.4,2.45,2.3,1.8])*s),nr=22,nt=16,livre=dict(cam=[[0,0,0],[.15,.1,.1],[.15,.1,.1],[.15,.1,.1]],r1=0,r2=0))
        m(p,'tubo',cam=R1(np.array([[pw[0]*.6+x0*.4+1.5*S,yw-4*S,(pw[2]+zm)/2+.45*rp],[x0+3.*S,yw-11*S,zm+.85*rp],[x0+3.9*S,yw-16.5*S,zm+1.08*rp],[x0+3.8*S,yw-19.7*S,zm+1.12*rp]])),r1=R1(np.array([2.8,2.6,2.3,1.8])*S),r2=R1(np.array([2.8,2.6,2.2,1.7])*S),nr=22,nt=18,livre=dict(cam=[[0,0,0]]+[[.3,.3,.3]]*3,r1=.15,r2=0))
    pe=lado(P,['tenis','boneca'])
    for p in lado(P,['perna','meia']):
        sp=[q for q in pe if q.endswith('_e')]; o=ambos(p,4,vert=True,base=l.caixa('costas',sp)[3]+1 if sp and T[p]=='meia' else None); 
        if o is None: continue
        z,r2=zr(p,o[:,1],.13*H,-2); y=o[:,1].copy(); curta=y[0]-y[-1]<.09*l.A
        if curta: o[:,0]=np.median(o[:,0]); o[:,2]=np.percentile(o[:,2],80); z[:]=np.median(z); r2[:]=np.percentile(r2,80)      # so um pedaco aparece: secao constante
        C=np.c_[o[:,0],y,z]; r1=o[:,2].copy(); baixo=T[p]=='meia' or not lado(P,['meia']); so=not lado(P,['perna']) or T[p]=='perna'
        C=np.vstack([C[0]+[0,(.035*l.A if so else .012*l.A),0],C,C[-1]-[0,(.045 if baixo else .012)*l.A,0]]); r1=np.r_[r1[0],r1,r1[-1]*.95]; r2=np.r_[r2[0],r2,r2[-1]*.95]; C[-1,1]=max(C[-1,1],8.) if baixo else C[-1,1]
        m(p,'tubo',cam=R1(C),r1=R1(r1),r2=R1(r2),horizontal=1,nr=34,nt=40,ponta=[0,1] if baixo else [0,0],livre=dict(r1=[.1]+[.3]*4+[.1],r2=[.1]+[.3]*4+[.1]))
    for p in pe: pes(l,m,p,T[p],P)
    for p in P:
        r=next((x[2:] for x in d['pecas'] if x[0]==p),[])
        if T[p]=='bolso' and not p.endswith('_d'):                         # vista em que ele aparece maior
            S=[]
            for v in V5:
                for q,sg in((p,1),(p[:-1]+'d',-1)):
                    b=l.caixa(v,[q]) if q in P else None
                    if b: S.append((b[6],v,sg,b))
            _,v,sg,b=max(S,key=lambda x:x[0]); az=np.radians(np.arange(-180,181,1.)); o=obj(r[0]); lad=az[(np.sin(az)*sg<=.02)]; X=o.ponto(sg*0+lad*1.,np.full(len(lad),b[5])) if bs[r[0]]['t']!='calca' or sg==1 else o.ponto(-lad,np.full(len(lad),b[5]))*[-1,1,1]
            B=base_camera(l.cam[v][0],0); U=X@B[0]; D=X@B[2]; na=np.gradient(D); u0=(b[0]+b[1])/2; N=o.normal(lad,np.full(len(lad),b[5])) if bs[r[0]]['t']!='calca' or sg==1 else o.normal(-lad,np.full(len(lad),b[5]))*[-1,1,1]; c=N@B[2]; k=np.where(c>.2)[0]; k=k[np.abs(U[k]-u0).argmin()]; a0=-abs(np.degrees(lad[k])); m(p,'bolso',sobre=r[0],centro=R1([a0,(b[2]+b[3])/2]),meio=R1([(b[1]-b[0])/2/max(c[k],.5),(b[3]-b[2])/2]),cai=0,fora=1.2,n=4.5,nq=9)
        elif T[p]=='botoes':
            mk=l.masc('frente',[p]); lb,n=nd.label(mk); cy=l.cam['frente'][2]; Yb=[cy-c[0]-.5 for c in nd.center_of_mass(mk,lb,range(1,n+1))]; ar=[np.sqrt(x/np.pi) for x in nd.sum(mk,lb,range(1,n+1))]; Yb=[y for y,x in zip(Yb,ar) if x>.5*max(ar)]; m(p,'botao',sobre=r[0],alt=R1(Yb),raio=round(float(np.median(ar)),2),relevo=.45)
        elif T[p]=='tranca' and p.endswith('_e'): tranca(l,m,p,H,P,T)
        elif T[p]=='laco_topo':
            b=l.caixa('frente',[p]); g=l.caixa('perfil',[p]); hx,hy=(b[1]-b[0])/2,(b[3]-b[2])/1.8; m(p,'laco',centro=R1([0,b[5],(g[0]+g[1])/2]),asa=R1([.93*hx,-.1*hy,-1.5]),fim=R1(np.array([8.6,5.6,5.6,9.6,6.5,5.6,9.4,7])*hy/11.5),bico=.4,giro=0,no=R1(np.array([4,3,4])*hy/11.5),livre=dict(giro=0,centro=[0,.4,.4]))
    c=dict(nome=nome,prancha=l.im,mapa=f'{nome}_regioes.npz',A_px=round(l.A,1),eixo_x=round(l.cam['frente'][1],2),sola_y=round(l.cam['frente'][2],2),cameras={v:R1(l.cam[v]) for v in V5},inclinacao=2,prende_guinada_inicial=True,pecas_lista=P,moldes=M,peso_vista={'perfil':1.4},materiais={},regioes={},ignorar={})
    tem=lambda *q:[x for x in q if x in P]; tr=[p for p in P if T[p] in('tranca','laco_tranca')]; pr=lambda *ts:sorted({p[:-1] for p in P if T[p] in ts and p[-2:] in('_e','_d')})
    c['pose_grupos']=[g for g in (pr('tranca','laco_tranca'),pr('perna','meia','tenis','boneca'),pr('braco')) if g]; c['pose_teto']=[t for g,t in ((tr,10),(pe,4.5),(pr('braco'),4.5)) if g]
    c['deforma_juntos']=[g for g in [[p for p in P if T[p] in('braco','manga') and p.endswith(q)] for q in('_e','_d')]+[[p for p in P if T[p] in('perna','meia','tenis','boneca') and p.endswith(q)] for q in('_e','_d')]+[tro+[x[0] for x in d['pecas'] if x[1] in('faixa','botoes','por_dentro') and x[2] in tro]+nk]+[[b]+[x[0] for x in d['pecas'] if x[1] in('bolso','faixa') and x[2]==b] for b in l.do('tipo','saia')+l.do('tipo','calca')]+[[p for p in tr if p.endswith(q)] for q in('_e','_d')] if len(g)>1]
    c['simetrico']=[p for p in P if T[p] in('cabeca','tronco','casaco','saia','calca','laco_topo','cabelo_longo')]; e={'cabelo_preso':12*max(H/70,.7),'braco':14,'orelha':12,'cabeca':13*max(H/70,.7),'cabelo_curto':12*max(H/70,.7),'cabelo_longo':14.5,'perna':15,'saia':15,'calca':16,'tronco':13,'casaco':13,'por_dentro':13,'tranca':10.5,'laco_topo':12}; c['deforma_ell']={(p[:-2] if p[-2:] in('_e','_d') else p):e[T[p]] for p in P if T[p] in e}
    c['pares_contorno']=d.get('pares_contorno',{}); return c,l
def linha_cabelo(l,mol,hair,chin,H):
    """borda da cabeleira: em cada vista, pixels de cabelo com outra peca logo abaixo, levados a superficie da massa -> altura mediana por azimute e lado"""
    o=Calota(mol); k=l.P.index(hair); T_,A_=np.meshgrid(np.radians(np.linspace(20,160,110)),np.radians(np.arange(-180,180,2.)),indexing='ij'); X=o.S(T_,A_); N=np.cross(np.gradient(X,axis=1),np.gradient(X,axis=0)); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9; N*=np.sign((N*(X-o.c)).sum(-1,keepdims=True)); S=[]
    for v in V5:
        g,cx,cy=l.cam[v]; B=base_camera(g,2.); L=l.L[v]; b=(L[:-1]==k)&(L[1:]!=k); d=L[1:]; ok=b&((d>=0) if v!='costas' else True); yy,xx=np.where(ok); 
        if v=='costas': u=np.abs(xx+.5-cx); q=u<.75*mol['nucleo'][0]; yy,xx=yy[q],xx[q]
        P=np.c_[xx+.5-cx,cy-yy-1.]; c=(N@B[2]).ravel(); U=(X@B.T).reshape(-1,3); i=np.where(c>.18)[0]
        for p in P:
            e=((U[i,:2]-p)**2).sum(1); j=e.argmin()
            if e[j]<9: a=np.degrees(A_.ravel()[i[j]]); S.append((abs(a),np.sign(a) or 1,X.reshape(-1,3)[i[j],1],c[i[j]]))
    S=np.array(S); ba=np.array([0,5,10,15,20,25,30,36,42,48,54,60,66,72,79,86,94,103,113,125,140,160,180.]); Y=[]
    for sg in(-1,1):
        q=S[S[:,1]==sg]; y=[]
        for i,a in enumerate(ba): h=max(2.5,.45*(ba[min(i+1,len(ba)-1)]-ba[max(i-1,0)])/2); r=(q if a<68 else S)[np.abs((q if a<68 else S)[:,0]-a)<=h*(1 if a<68 else 1.6)]; y.append(np.percentile(r[:,2],50 if a<82 else 25) if len(r)>1 else np.nan)
        y=np.array(y); ok=~np.isnan(y); y=np.interp(ba,ba[ok],y[ok]); y=np.where(ba>=68,liso(y,1.),y); Y.append(y)
    e,d=Y; e[0]=d[0]=(e[0]+d[0])/2; e[-3:]=d[-3:]=(e[-3:]+d[-3:])/2; return ba,e,d-e
def pes(l,m,p,t,P):
    q=[p]; b=l.caixa('perfil',q) or l.caixa('perfil',[p[:-1]+'d']); e=l.caixa('frente',q)
    if e is None: e=l.caixa('costas',q); print('medida ausente:',p,'em frente -> usa costas'); e=(-e[1],-e[0])+e[2:]
    o=l.caixa('frente',[p[:-1]+'d']); cx=-(abs((e[0]+e[1])/2)+abs((o[0]+o[1])/2))/2 if o else (e[0]+e[1])/2; hw=((e[1]-e[0])+((o[1]-o[0]) if o else (e[1]-e[0])))/4; z0,z1=b[0]+1,b[1]-1; mk=l.masc('perfil',q); cxp,cyp=l.cam['perfil'][1:]
    topo=lambda z:(lambda j:cyp-np.where(mk[:,j])[0][0] if 0<=j<mk.shape[1] and mk[:,j].any() else b[3])(int(z+cxp))
    u=np.linspace(0,1,9)**.95; zn=z0+(z1-z0)*u; h=np.array([topo(np.clip(z,z0+1,z1-1)) for z in zn]); h[1]=max(h[1],h[2]*.97); h[0]=h[1]; tn=t=='tenis'; lw=(np.array([.35,.75,.84,.86,.93,1,.98,.84,.36]) if tn else np.array([.3,.74,.88,.88,.94,1,.96,.76,.3]))*((.88 if tn else 1)*hw-.6)
    ic=4 if tn else 5; boca=np.where(np.arange(9)<=ic)[0]; H_=b[3]-0; al=np.minimum(h,H_); al2=al.copy(); al2[boca]+=2; al2=np.maximum.accumulate(al2[::-1])[::-1]; al2[-1]=max(al2[-1]*.6,4); al2[0]=al[0]-1; al2[1]=al[1]+.6; cz=np.r_[z0-1,zn[1:ic+1],zn[ic+1]-.5,z1+2]; cy=np.r_[al[1]+2,al[1]+.8,al[2:ic+1]-1,al2[ic]+8,al2[ic]+10]
    hv=.36*b[3]; s=[max(min(.030*l.A,hv),4),max(min(.027*l.A,.9*hv),3.6)] if tn else [.0155*l.A,.012*l.A]; k=(z1-z0)/47.; m(p,'sapato',cx=round(cx,2),cz=0,gira=20 if tn else 10,zn=R1(zn),larg=R1(lw),alto=R1(np.maximum(al2,s[0]+2)),corte=[R1(cz),R1(np.maximum(cy,s[0]+2.5))],sola=R1(s),arco=R1([z0+.33*(z1-z0),z0+.5*(z1-z0),0 if tn else 1.5,1.5]),livre=dict(corte=[[0]*len(cz),[.3]*(len(cz)-2)+[0,0]],larg=.25,alto=.25),**({} if tn or 'meia_e' not in P else dict(tira=R1([z0+.45*(z1-z0),b[3]*.62,z0+.54*(z1-z0),b[3]+.4,2.,.9]),folga_tira=0)))
    if tn:                                            # lingua e laco: proporcao do tenis padrao, na boca lida no perfil
        Lz=z1-z0; zb=zn[ic]; yb=al[ic]; tp=b[3]; k=(hw-.6)/11.5; dx=lambda z:-np.sin(np.radians(10))*z; Z=[z0+f*Lz for f in(.56,.49,.455)]; m(p,'tubo',cam=R1([[cx+dx(Z[0]),min(yb,.8*tp),Z[0]],[cx+dx(Z[1]),.9*tp,Z[1]],[cx+dx(Z[2]),1.*tp,Z[2]]]),r1=R1(np.array([6.5,6.8,5.4])*k),r2=R1(np.array([2.2,2.2,1.6])*k),nr=16,nt=28)
def tranca(l,m,p,H,P,T):
    """tranca de cada lado: gomos ate o laco, tufo depois. Divide pela altura do laco"""
    la=[q for q in P if T[q]=='laco_tranca' and q.endswith('_e')]; cz=[]; lb=None
    for q in la:
        b=l.caixa('frente',[q]); g=l.caixa('perfil',[q]); lb=(b,g); yc=(b[2]+b[3])/2
    S=[]
    for v in('frente','costas','perfil'):
        L=l.linhas(v,[p]); y=np.array(sorted(L)); e=np.array([L[k] for k in y]); e=e if v!='costas' else -e[:,::-1]; S.append((y,e))
    I=lambda k,Y:np.c_[np.interp(Y,S[k][0],liso(S[k][1][:,0],1.5)),np.interp(Y,S[k][0],liso(S[k][1][:,1],1.5))]
    ya=S[0][0].max(); yb=min(S[0][0].min(),S[2][0].min()); yc=yc if lb else yb; Y=np.linspace(ya-1,yc+3,5); f=I(0,Y); g=I(2,Y); w=np.maximum((f[:,1]-f[:,0])/2,(g[:,1]-g[:,0])/2); w=np.clip(liso(w,.7)*1.08,.1*H,.135*H); C=np.c_[f.mean(1),Y,g.mean(1)]; C[0,2]=C[1,2]+.4*(C[0,2]-C[1,2])
    m(p,'tranca',cam=R1(C),larg=R1(w),gomos=max(3,round((ya-yc)/(1.25*w.mean())*2)/2),giro=-30,comp=1.8,gordo=.7,fora=.34,fundo=1.0,tomba=.75)
    if lb:
        Y=np.linspace(yc-2,yb+1,5); f=I(0,Y); g=I(2,Y); m(p,'tufo',topo=R1([f[0].mean(),Y[0],g[0].mean()]),pe=R1([f[-1].mean(),yb,g[-1].mean()]),larg=R1(np.clip((f[:,1]-f[:,0])/2,.075*H,.12*H)),fundo=R1(np.clip((g[:,1]-g[:,0])/2,.075*H,.12*H))); b,g=lb; hx,hy=(b[1]-b[0])/2,(b[3]-b[2])/2; m(la[0],'laco',centro=R1([(b[0]+b[1])/2,yc,(g[0]+g[1])/2]),asa=R1([hx,.4,0]),fim=R1(np.array([4.2,5.2,5.4,5.2,4.2,5.2,5.4,5.2])*hy/6.2),giro=-28,no=R1(np.array([2.2,3,3.4])*hy/6.2),livre=dict(giro=0))
def grava(nome,c,l): np.savez_compressed(AQ/'config'/c['mapa'],**{v:l.L[v].astype(np.int16) for v in V5}); json.dump(c,open(AQ/'config'/f'{nome}.json','w'),separators=(',',':'))
if __name__=='__main__':
    n=sys.argv[1]; d=json.load(open(AQ/'config'/'auto'/f'{n}.json')); c,l=constroi(n,d); grava(n,c,l); print('moldes',len(c['moldes']),'cameras',c['cameras'])
