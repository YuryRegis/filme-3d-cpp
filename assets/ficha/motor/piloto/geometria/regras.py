"""Regras gerais da rodada 5, aplicadas a uma configuracao pronta (de qualquer personagem): regras.py <nome> <entrada.json>
1 pescoco soldado por baixo da gola; 2 barra de roupa aberta em curva unica; 3 palma enche o vao entre os dedos; 4 pe e meia dentro do calcado."""
import sys,json,numpy as np
from ajuste import *
R1=lambda x:np.round(np.asarray(x,float),2).tolist()
def gancho(c,al):
    """altura do gancho lida na ficha de frente: sobe do vao entre as pernas pela linha escura do meio enquanto ela existir"""
    from semeia import prepara
    p=next(q for q in c['pecas_lista'] if q in('calca','bermuda')); L=al['frente'][0]; k=c['pecas_lista'].index(p); cx,cy=c['cameras']['frente'][1:]; j=int(round(cx)); m=L==k; i1=np.where(m.any(1))[0].max(); i0=np.where(m.any(1))[0].min(); vao=[i for i in range(i0,i1) if not m[i,max(j-3,0):j+4].all() and m[i,:j-3].any() and m[i,j+4:].any()]; i=min([q for q in vao if q>i0+.25*(i1-i0)],default=int(i0+.6*(i1-i0))); g0=i
    a=prepara(c.get('prancha',c['nome']),'frente'); z=a['z']; Lz=a['lab'][...,0]; falha=0
    while i>i0+.1*(i1-i0) and falha<3:
        r=Lz[i*z:(i+1)*z].mean(0); q=r[(j-3)*z:(j+4)*z]; b=np.median(np.r_[r[(j-12)*z:(j-5)*z],r[(j+6)*z:(j+13)*z]]); falha=0 if b-q.min()>9 else falha+1; i-=1
    g=float(cy-(i+falha)); print('gancho: vao em',cy-g0,'linha ate',g); return g
def estrutura(c,al,faixa):
    """rodada 6: calca numa superficie so, cinto preso ao cos, camisa por dentro do cinto, manga costurada ao ombro"""
    M=c['moldes']; A_=c['A_px']; cam=c['cameras']; P=c['pecas_lista']; pc=lambda y,x,v:np.interp(y,np.sort(x),np.array(v,float)[np.argsort(x)])
    for m in M:
        if m['t']!='calca': continue
        y=np.array(m['y'],float); K=np.array(m['cam'],float); yk=K[:,1]; g=min(gancho(c,al),y[-1]-.08*A_); yt=y[-1]; ex=[m['peca']]+[q['peca'] for q in M if q['t']=='bolso' and q.get('sobre')==m.get('nome')]; ex+=[e[:-1]+'d' for e in ex if e.endswith('_e')]; ci=[f['peca'] for f in M if f['t']=='faixa' and not f['peca'].startswith('gola')]; cima=[p for p in P if p.startswith('camisa')]
        Y=np.linspace(g,yt,8); fo=lambda v,s:pc(Y,y,v)+s; ca=lambda v,r,s:pc(np.minimum(Y,yk.max()),yk,K[:,v])+s*pc(np.minimum(Y,yk.max()),yk,m[r]); dx=max(0,float(np.max(-ca(0,'r1',-1)-pc(Y,y,m['larg'])))); W=np.maximum(fo(m['larg'],min(dx,3)),-ca(0,'r1',-1)); F_=np.maximum(fo(m['frente'],0),ca(2,'r2',1)); T_=np.minimum(fo(m['tras'],0),ca(2,'r2',-1))
        for i,q in enumerate(Y):                             # onde a roupa de cima nao cobre, a medida vem da ficha
            r=[faixa(v,ex+ci,q) for v in('frente','costas')]; u=[faixa(v,cima,q) for v in('frente','costas')]
            if all(r) and not any(u): W[i]=np.mean([(b-a)/2 for a,b in r]); s=faixa('perfil',ex+ci,q); (F_.__setitem__(i,s[1]),T_.__setitem__(i,s[0])) if s and s[1]-s[0]>.6*W[i] else 0; lt=i
        if 'lt' in dir() and lt<len(Y)-1 and not faixa('frente',ex+ci,Y[-1]) : 
            for v in(W,F_,T_): v[lt+1:]=np.where(np.abs(v[lt+1:])>abs(v[lt]),v[lt],v[lt+1:]) if ci else v[lt+1:]
        for b in M:                                          # por baixo da roupa solta o cos nao fura o tecido
            if b['peca'].startswith('camisa') and b['t'] in('aneis','casaco') and b['y'][0]<yt-.03*A_:
                d=np.clip((Y-b['y'][0]-.5*float(b.get('barra_lado',0)))/4,0,1); W=np.where(d>0,np.minimum(W,pc(Y,b['y'],b['larg'])-2.2*d),W); F_=np.where(d>0,np.minimum(F_,pc(Y,b['y'],b['frente'])-3.4*d),F_); T_=np.where(d>0,np.maximum(T_,pc(Y,b['y'],b['tras'])+2.2*d),T_)
        q=lambda v:R1(np.convolve(np.pad(v,1,mode='edge'),[.25,.5,.25],'valid')); zm=(F_+T_)/2; m.update(t='calca_inteira',y=R1(Y),larg=q(W),frente=q(F_),tras=q(T_),meio=q(zm),gancho=round(g,2),arco=round(.05*A_,2),n=2.4)
        for k in('nr','nt','nrc'): m.pop(k,None)
        m['livre']=dict(larg=.35,frente=.35,tras=.35); m.setdefault('nome',m['peca'])
        for f in M:                                          # cinto no cos
            if f['t']=='faixa' and not f['peca'].startswith('gola') and max(f['sup'])<yt+4 and min(f['inf'])>g:
                b=next(x for x in M if x.get('nome')==f['sobre']); f['sobre']=m['nome']; yc=(np.mean(f['inf'])+np.mean(f['sup']))/2; w,a,t,o=[float(np.interp(yc,m['y'],m[k])) for k in('larg','frente','tras','meio')]
                S_,I_=max(f['sup']),min(f['inf']); n=len(m['y']); Yn=np.r_[np.linspace(m['gancho'],S_-.4,n-1),S_+1.]; [m.__setitem__(k,R1(np.interp(Yn,m['y'],m[k])+(np.arange(n)==n-1)*q)) for k,q in(('larg',-3.5),('frente',-3.5),('tras',3.5),('meio',0))]; m['y']=R1(Yn)      # o cos passa por dentro do cinto e fecha um pouco acima dele
                if b['t']=='aneis' and b['y'][0]>I_:         # a camisa entra no cos por dentro do cinto
                    cos=lambda k,y:float(np.interp(y,Yn[:-1],m[k][:-1])); KS=('larg','frente','tras','meio'); f['fora']=1.2; novos=[y for y in(round(S_-1.6,2),round(S_-.2,2)) if y<b['y'][0]-.5]
                    for y in novos[::-1]: b['y'].insert(0,y); [b[k].insert(0,0.) for k in KS]; [v.insert(0,0) for v in b.get('livre',{}).values() if isinstance(v,list)]
                    for q,y in enumerate(b['y']):
                        if y<=S_: W_,F1,T1=cos('larg',y)-1.8,cos('frente',y)-1.8,cos('tras',y)+1.8; novo=q<len(novos); b['larg'][q]=round(W_ if novo else min(b['larg'][q],W_),2); b['frente'][q]=round(F1 if novo else min(b['frente'][q],F1),2); b['tras'][q]=round(T1 if novo else max(b['tras'][q],T1),2); b['meio'][q]=round((b['frente'][q]+b['tras'][q])/2,2)
                J=c['deforma_juntos']; [G.remove(f['peca']) for G in J if f['peca'] in G]; G=next((G for G in J if m['peca'] in G),None); G.append(f['peca']) if G else J.append([m['peca'],f['peca']]); print('cinto no cos')
        if m['peca'] not in c['simetrico']: c['simetrico'].append(m['peca'])
    tr=next((x for x in M if x['t'] in('aneis','casaco') and x['peca'].startswith(('camisa','vestido_tronco'))),None)
    for m in M:
        if m['peca']=='manga_e' and m['t']=='tubo' and tr and 'costura' not in m:
            dentro=-m['cam'][0][0]-m['r1'][0]; Wk=float(np.interp(m['cam'][0][1],tr['y'],tr['larg']))
            if dentro>.9*Wk: tr.setdefault('nome',tr['peca']); m['costura']=tr['nome']; print('manga costurada ao ombro')
            else: print('manga ja nasce dentro do ombro')
def mede_mao(c,al,faixa,Mb):
    """mao lida linha a linha: na frente e nas costas a faixa de fora sao os dedos e a de dentro, quando ha vao, o polegar; no perfil, a largura"""
    P=c['pecas_lista']; cam=c['cameras']; m0=Mb[0]; ded=[m for m in Mb[1:] if m.get('nt')==16]; pol=next(m for m in Mb if m.get('nt')==18); pun=np.array(m0['cam'][-3],float); S=[]
    for v,sg in(('frente',1),('costas',-1)):
        L=al[v][0]; cx,cy=cam[v][1:]
        for q,s2 in(('braco_e',1),('braco_d',-1)):
            if q not in P: continue
            m=L==P.index(q); lb,n=nd.label(m,np.ones((3,3))); 
            if not n: continue
            m=lb==1+np.argmax(nd.sum(m,lb,range(1,n+1))); D={}
            for i in np.where(m.any(1))[0]:
                r=np.diff(np.r_[0,m[i].astype(int),0]); a,b=np.where(r==1)[0]-cx,np.where(r==-1)[0]-cx; k=sg*s2
                if k<0: a,b=-b[::-1],-a[::-1]
                D[round(float(cy-i-.5),1)]=[(x,y) for x,y in zip(a,b)]
            S.append(D)
    if not S: print('medida ausente: mao fora das vistas de frente e costas'); return None
    yb=float(np.median([min(D) for D in S])); hl=pun[1]-yb; perto=lambda y:max(.9,min(abs(k-y) for D in S for k in D)+.01); fora=lambda y:np.array([D[k][0] for D in S for k in D if abs(k-y)<perto(y)]); den=lambda y:np.array([D[k][-1] for D in S for k in D if abs(k-y)<.9 and len(D[k])>1 and D[k][-1][1]-D[k][-1][0]>.8])
    ys=np.arange(yb+.6,pun[1]-.12*hl,1.); vao=[y for y in ys if len(den(y))]; return dict(yb=yb,hl=hl,fora=fora,den=den,vao=vao,pun=pun,ded=ded,pol=pol,m0=m0)
def mao(c,al,faixa):
    """rodada 7: braco, palma e dedos num molde so"""
    M=c['moldes']; Mb=[m for m in M if m['peca']=='braco_e']
    if len(Mb)<6 or any(m['t']=='braco_mao' for m in Mb): return
    q=mede_mao(c,al,faixa,Mb)
    if q is None: return
    yb,hl,pun,m0=q['yb'],q['hl'],q['pun'],q['m0']; md=lambda A_,k:float(np.median(A_[:,k])); S_=hl/28.; Y=[pun[1]-.3*hl,pun[1]-.52*hl,pun[1]-.76*hl,yb+.4]; X=[];E=[]
    for y in Y:
        r=q['fora'](max(y,yb+.8)); a,b=md(r,0),md(r,1); lim=np.array([3.9,3.3,2.7,2.])[len(X)]*S_*1.05; h=min((b-a)/2,lim); X.append(a+h); E.append(h)
    X[3]=X[2]+np.clip(X[3]-X[2],-.18*hl,.18*hl); z=[];w=[]
    for y in Y[:3]:
        r=faixa('perfil',['braco_e'],y); f=[(d['cam'][1][2]) for d in q['ded']]; r=r if r else (min(f)-2.4*S_,max(f)+2.4*S_); z.append((r[0]+r[1])/2); w.append((r[1]-r[0])/2)
    r2=float(m0['r2'][-3]); lw=float(np.clip(np.median(w),6*S_,8.6*S_)); zc=float(np.median(z)); W=[.5*r2+.5*lw,lw,.95*lw,.8*lw]; Z=[.5*pun[2]+.5*zc,zc,zc+.02*hl,zc+.04*hl]
    v=q['vao']; r0=2.5*S_; topo=max(v)+.6 if v else pun[1]-.55*hl; ponta=min(v) if v else pun[1]-.72*hl
    xi=lambda y,o:(lambda r:md(r,1)-r0*o if len(r) else float(np.interp(y,Y[::-1],X[::-1]))+5.6*S_)(q['den'](y) if v else np.zeros((0,2)))
    yt=ponta+1.7*S_; ym=max(.5*(yt+topo),yt+.17*hl); zp=zc+.5*lw; T=[[pun[0]*.75+X[0]*.25+.6*S_,pun[1]-.1*hl,.6*pun[2]+.4*zp],[(X[0]+xi(ym,1.))/2+.9*S_,ym+.2*hl,zp],[xi(ym,1.),ym,zp+.12*lw],[xi(ponta,.8),yt,zp+.16*lw]]
    n=len(m0['cam'])-2; li=m0.get('livre',{}); novo=dict(peca='braco_e',t='braco_mao',cam=m0['cam'][:n],r1=m0['r1'][:n],r2=m0['r2'][:n],eixo=R1(np.c_[X,Y,Z]),esp=R1(E),pal=R1(W),polegar=R1(T),polr=R1(np.array([3.1,3.,2.5,1.9])*S_),livre={k:li[k][:n] for k in('r1','r2') if k in li}); print('mao: comprimento',round(hl,1),'vao do polegar',(round(min(v),1),round(max(v),1)) if v else None); i=M.index(m0); M[:]=[m for m in M if m not in Mb]; M.insert(i,novo)
def aplica(c):
    A_=c['A_px']; M=c['moldes']; P=c['pecas_lista']; al={v:alvo({**c,**(json.load(open(AQ/'config'/c['regioes_arquivo'])) if 'regioes_arquivo' in c else {}),'prancha':c.get('prancha',c['nome'])},v) for v in VISTAS}; cam=c['cameras']
    def faixa(v,ps,y):
        """extremos (px do eixo) das pecas ps na altura y"""
        L=al[v][0]; i=int(cam[v][2]-y); j=np.where(np.isin(L[i],[P.index(p) for p in ps]))[0] if 0<=i<len(L) else []; return (j.min()-cam[v][1],j.max()+1-cam[v][1]) if len(j) else None
    golas=[m for m in M if m['peca'].startswith('gola') and m['t'] in('faixa','gola_pontas')]
    for g in golas if not any(m['t']=='pescoco' for m in M) else []:
        g.setdefault('nome',g['peca']); b=next(m for m in M if m.get('nome')==g['sobre']); nk=[m for m in M if m['peca']=='pescoco']; n0=next(m for m in nk if m['t']=='aneis'); topo=max(np.array(g['sup'],float).reshape(-1,2)[:,1]) if g['t']=='gola_pontas' else max(g['sup']); yq=max(n0['y'])
        if b['t']=='casaco':
            w=[];f=[];t=[]
            for y in np.arange(topo-6,topo+9,1.): q=faixa('frente',['pescoco'],y); w+=[(q[1]-q[0])/2] if q else []
            for y in np.arange(topo-5,topo+3,1.): q=faixa('perfil',['pescoco','gola'],y); f+=[q[1]] if q else []; q=faixa('perfil',['pescoco','gola'],y+4); t+=[q[0]] if q else []
            if not w:                                    # medida ausente: pescoco coberto na frente nessa altura -> costas, depois perfil, depois o proprio molde
                for v in('costas','perfil'):
                    for y in np.arange(topo-6,topo+9,1.): q=faixa(v,['pescoco'],y); w+=[(q[1]-q[0])/2] if q else []
                    if w: print('medida ausente: largura do pescoco na frente -> usa',v); break
                else: w=[max(n0['larg'])]; print('medida ausente: largura do pescoco -> usa o molde')
            for nome_,z_,k_ in(('frente',f,'frente'),('tras',t,'tras')):
                if not z_: z_.append(float(np.interp(topo,n0['y'],n0[k_]))); print('medida ausente: pescoco no perfil,',nome_,'-> usa o molde')
            w,f,t=np.median(w),np.median(f),np.median(t); t=max(t,f-2.5*w); y=[topo-3,topo+1,topo+5,topo+10,yq+4]; z=(f+t)/2
            if y[-1]<=y[-2]: y[-1]=y[-2]+4; print('altura ausente: alto do pescoco escondido -> 4 px acima da gola')
            n0.update(y=R1(y),meio=R1([z]*5),larg=R1([w*1.06,w,w*.98,w*.98,w]),frente=R1([f,f,f+.6,f+1.2,f+1.8]),tras=R1([t,t,t+.5,t+1.2,t+2.]))
            yn=np.array(b['y'],float); k=len(yn); yn[-2]=topo-4; yn[-1]=topo+.5; yn[-3]=topo-11
            for q,s in (('larg',w),('frente',f-b['meio'][-1]),('tras',t-b['meio'][-1])):
                v=np.array(b[q],float); o=b['meio'][-1] if q!='larg' else 0; e=v-o; e[-1]=s*1.1; e[-2]=s*1.32
                e[-3]=np.interp(yn[-3],[yn[-4],yn[-2]],[e[-4],e[-2]])*1.06
                if q=='larg': r=faixa('costas',[b['peca'],g['peca']],yn[-3]); e[-3]=min((r[1]-r[0])/2,e[-4]) if r else e[-3]
                b[q]=R1(e+o)
            b['y']=R1(yn); L=al['frente'][0]; j=int(cam['frente'][1]); col=L[:,j-2:j+3]; r=[cam['frente'][2]-i for i in range(len(L)) if (col[i]==P.index('pescoco')).any()]
            if not r: r=[cam['frente'][2]-i for i in np.where((L==P.index('pescoco')).any(1))[0]] or [topo-6]; print('medida ausente: decote no eixo -> usa a linha mais baixa do pescoco')
            n0['frente_y']=round(float(min(r)),2)
            for m in M:                                      # camiseta por dentro acompanha a roupa aberta ate o decote
                if m['t']=='aneis' and m is not n0 and m.get('livre',{}).get('larg')==0 and m['livre'].get('tras')==0:
                    m['y'][-1]=max(n0['frente_y']+1.5,m['y'][-2]+1.); y=np.array(m['y']); a=y>yn[-4]
                    for q,d in (('larg',-2.6),('frente',-2.),('tras',2.6)): v=np.array(m[q]); v[a]=np.interp(y[a],yn,b[q])+d; m[q]=R1(v)
        if b['t']!='casaco':                             # dentro do V a pele aparece estreita: o pescoco nao afina ali, nem some sob o queixo
            v=np.array(n0['larg'],float); i=int(v.argmax()); v[:i]=v[i]; md=float(np.median(v)); n0['larg']=R1(np.maximum(v,.8*md)); o=np.array(n0['meio'],float); f_,t_=np.array(n0['frente'],float),np.array(n0['tras'],float); esp=np.maximum(f_-t_,.8*2*md); me=(f_+t_)/2; n0['frente'],n0['tras']=R1(me+esp/2),R1(me-esp/2)
        M[:]=[m for m in M if m['peca']!='pescoco' or m is n0]; n0.update(t='pescoco',sobre=g['sobre'],gola=g['nome'],nr=18,nt=256 if g['t']=='gola_pontas' else 128); b.update(decote=g['nome']) if g['t']=='gola_pontas' else 0; n0.pop('livre',None); n0['livre']=dict(larg=.2,frente=.3,tras=.3)
    for m in M:
        if m['t']=='cabelo_curto': m['assenta']=[.85,.026*A_]; m['recuo']=24   # franja encosta na testa: sem lamina solta de lado
        if m['t']=='casaco' and 'barra_lado' not in m:
            y0=m['y'][0]; L=al['costas'][0]; k=P.index(m['peca']); cx,cy=cam['costas'][1:]; W=max(m['larg'][:4]); cl=np.where((L==k).any(0))[0]; fundo=lambda x:[cy-np.where(L[:,(j if (L[:,j:=int(np.clip(cx+s*x,-L.shape[1],L.shape[1]-1))]==k).any() else cl[np.abs(cl-j).argmin()])]==k)[0].max()-1 for s in(-1,1)]; me=np.mean(fundo(1)); la=np.mean([np.mean(fundo(W*q)) for q in(.86,.9,.94)]); s=float(max(la-me,0)*1.15); print('barra: centro',me,'lado',la)
            if s>1.5:
                v=np.array(m['larg'],float)                      # largura da barra pela extensao medida, nao pela distancia ao eixo (a camera ainda nao esta no lugar)
                for i,y in enumerate(m['y']):
                    if y<y0+.13*A_: q=[faixa(u,[m['peca']],max(y,la+.012*A_)) for u in('frente','costas')]; q=[z for z in q if z]; v[i]=np.mean([(b-a)/2 for a,b in q]) if q else v[i]
                print('larguras',m['larg'][:4],'->',R1(v[:4])); m['larg']=R1(v); W=0
                m['barra_lado']=round(s,2); yy=np.array(m['y']); ym=y0+s+.02*A_
                for q in('larg','frente','tras'): v=np.array(m[q],float); v[yy<ym]=np.interp(ym,yy,v) if q!='larg' else max(np.interp(ym,yy,v),W); m[q]=R1(v)
                m['livre'].pop('barra_lado',None)
    de=[m for m in M if m['peca']=='braco_e' and m['t']=='tubo' and m.get('nt')==16]
    if len(de)==4 and not any(m.get('palma') for m in M):
        K=np.array([m['cam'] for m in de],float); L=K[:,-1,1].max(); C=K.mean(0); C[-1]=C[-2]+(C[-1]-C[-2])*.8; hz=(K[:,:,2].max(0)-K[:,:,2].min(0))/2; i=M.index(de[-1]); M.insert(i+1,dict(peca='braco_e',t='tubo',palma=1,cam=R1(C),r1=R1(np.array(de[0]['r1'])*[.95,.86,.8,.55]),r2=R1(hz+[1.2,1.,.3,-1.2]),n=2.6,nr=22,nt=24,ponta=[1,.8],livre=dict(cam=0,r1=0,r2=0)))
    for lado in ('_e',):
        sp=next((m for m in M if m['t']=='sapato' and m['peca'].endswith(lado)),None)
        if sp is None: continue
        sp.setdefault('nome',sp['peca'])
        for m in M:
            if m['peca'] in('perna'+lado,'meia'+lado) and m['t']=='tubo' and min(k[1] for k in m['cam'])<max(sp['corte'][1])+2: m.update(dentro_de=sp['nome'],**(dict(contem=[.5,.8,int('horizontal' not in m)]) if 'tira' in sp else {}))      # calcado aberto com tira: o pe enche a boca, senao a tira vira arame solto
    estrutura(c,al,faixa)
    mao(c,al,faixa)
    b=[]                                                   # orelha vista de costas: o cabelo passa por tras dela
    for p,s in(('orelha_e',1),('orelha_d',-1)):
        if p in P:
            m=al['costas'][0]==P.index(p)
            if m.sum()>=12: j=np.where(m.any(0))[0]; b.append(min(abs(j.min()-cam['costas'][1]),abs(j.max()+1-cam['costas'][1])))
    for m in M:                                            # tranca: a profundidade vem do perfil da ficha (media de area por linha, molde contra ficha)
        if m['t']=='tranca' and m['peca'] in P and 'fundo_lido' not in m:
            from moldes import TIPOS
            V=TIPOS['tranca'](m).malha()[0]; y1,y0=m['cam'][0][1],m['cam'][-1][1]; Y=np.arange(y0+.12*(y1-y0),y1-.25*(y1-y0),1.); L=al['perfil'][0]; k=P.index(m['peca']); f=[(L[int(cam['perfil'][2]-y)]==k).sum() for y in Y]; g=[np.ptp(q[:,2]) if len(q:=V[np.abs(V[:,1]-y)<.8])>3 else np.nan for y in Y]
            if np.sum(np.array(f)>0)>.7*len(Y): q=float(np.clip(np.sum(f)/np.nansum(g),.7,1.15)); m['fundo']=round(m.get('fundo',1.)*q,3); m['fundo_lido']=1; print('tranca: profundidade x',round(q,2))
            if 'z_lido' not in m:                              # e a posicao: borda da frente da tranca no perfil (e ela que abre o vao ate a nuca)
                V=TIPOS['tranca'](m).malha()[0]; cx=cam['perfil'][1]; b=[(y,np.where(L[int(cam['perfil'][2]-y)]==k)[0].max()+1-cx) for y in Y if (L[int(cam['perfil'][2]-y)]==k).any()]; e=[(y,f-V[np.abs(V[:,1]-y)<2.5,2].max()) for y,f in b if (np.abs(V[:,1]-y)<2.5).any()]; e=np.array(e); o=np.argsort(e[:,0]); K=np.array(m['cam'],float); K[:,2]+=np.interp(K[:,1],e[o,0],np.convolve(np.pad(e[o,1],3,mode='edge'),np.ones(7)/7,'valid')); m['cam']=R1(K); m.setdefault('livre',{})['cam']=[[.5,.5,.1]]*len(K); m['z_lido']=1; print('tranca: borda da frente',e[o,1].mean().round(2))
    if any('costura' in m for m in M):                     # manga costurada anda junto com o tronco: a costura nao abre
        J=c['deforma_juntos']; tr=next(m['costura'] for m in M if 'costura' in m); tp=next(m['peca'] for m in M if m.get('nome')==tr); G=next((g for g in J if tp in g),None)
        if G is None: G=[tp]; J.append(G)
        for g in [g for g in J if g is not G and any(p.startswith('manga') for p in g)]: G+=g; J.remove(g)
    cab=next((m for m in M if m['peca']=='pele_cabeca' and m['t']=='aneis'),None)
    for m in M:
        if m['t']=='mecha' and cab and len(m['cam'])>=4 and m['cam'][0][1]-m['cam'][-1][1]>.05*A_: m['presa']=cab['peca']; print('mecha solta presa a cabeca')
    if b and np.mean(b)<.25*A_:
        for m in M:
            if m['t'] in('calota','cabelo_curto'): m['atras_orelha']=round(float(np.mean(b)),2); print('cabelo atras da orelha:',m['t'],m['atras_orelha'])
    return c
if __name__=='__main__':
    n,e=sys.argv[1:3]; c=aplica(json.load(open(e))); t=AQ/'config'/f'{n}.json.tmp'; t.write_text(json.dumps(c,separators=(',',':'))); t.rename(AQ/'config'/f'{n}.json')
