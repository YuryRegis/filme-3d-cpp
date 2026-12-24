"""G-buffer SIMULADO (primitivas analiticas, sphere tracing) com a mesma interface de piloto/geometria/gbuffer.py.
So para desenvolver regras enquanto a malha nao chega. Nota obtida com isto NAO conta."""
import numpy as np
P=[]
def cone(n,a,b,ra,rb,ex=1.): P.append((n,'cone',np.array(a,float),np.array(b,float),ra,rb,ex))
def elip(n,c,r): P.append((n,'elip',np.array(c,float),np.array(r,float),0,0,1.))
elip('pele_cabeca',(0,.835,.01),(.083,.098,.09)); elip('cabelo',(0,.86,-.03),(.125,.108,.118))
for s,k in((-1,'e'),(1,'d')):
    elip('orelha_'+k,(s*.087,.808,-.005),(.014,.024,.018))
    for i in range(5): elip('tranca_'+k,(s*(.09+.007*i),.755-.036*i,-.03),(.026,.026,.026))
    elip('tranca_'+k,(s*.125,.575,-.03),(.02,.03,.02)); elip('laco_'+k,(s*.12,.615,-.028),(.034,.02,.018))
    cone('manga_'+k,(s*.05,.665,-.005),(s*.09,.605,0),.035,.045); cone('braco_'+k,(s*.09,.62,0),(s*.17,.40,.02),.022,.016)
    elip('bolso_'+k,(s*.075,.43,.105),(.034,.043,.02)); cone('perna_'+k,(s*.045,.32,0),(s*.045,.2,0),.034,.03)
    cone('meia_'+k,(s*.045,.2,0),(s*.045,.05,0),.031,.026); elip('sapato_'+k,(s*.045,.025,.03),(.036,.03,.065))
elip('laco_topo',(0,.965,.01),(.07,.025,.025)); cone('pescoco',(0,.68,-.005),(0,.76,-.005),.03,.027)
cone('vestido_tronco',(0,.59,0),(0,.68,0),.06,.055); cone('gola',(0,.685,0),(0,.70,0),.066,.035); cone('cinto',(0,.565,0),(0,.578,0),.064,.063)
cone('saia',(0,.27,0),(0,.57,0),.15,.06)
for i in range(3): elip('botoes',(0,.67-.03*i,.062),(.009,.009,.006))
NOMES=list(dict.fromkeys(p[0] for p in P))
def d1(p,q):
    if q[1]=='elip':
        k0=np.linalg.norm((p-q[2])/q[3],axis=-1); k1=np.linalg.norm((p-q[2])/q[3]**2,axis=-1); return k0*(k0-1)/np.maximum(k1,1e-6)
    a,b,ra,rb=q[2:6]; ab=b-a; t=np.clip(((p-a)@ab)/(ab@ab),0,1); d=np.linalg.norm(p-a-t[...,None]*ab,axis=-1)-(ra+(rb-ra)*t); return d*.9
def campo(p): return np.stack([d1(p,q) for q in P],-1)
IDX=np.array([NOMES.index(q[0]) for q in P])
def gbuffer(nome,yaw,pitch=0,escala=300,deformado=True,larg=.46,alt=1.02):
    H,W=int(alt*escala),int(larg*escala); y,x=np.mgrid[:H,:W]; xc=(x+.5)/escala-larg/2; yc=alt-.01-(y+.5)/escala
    a,b=np.radians([yaw,pitch]); Ry=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]); Rx=np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]]); R=Rx@Ry
    o=np.stack([xc,yc,np.full_like(xc,.6)],-1).reshape(-1,3)@R; d=np.array([0,0,-1.])@R; t=np.zeros(len(o)); viv=np.ones(len(o),bool)
    for _ in range(60):
        i=np.where(viv)[0]
        if not len(i): break
        s=campo(o[i]+t[i,None]*d).min(-1); t[i]+=s; viv[i]=(s>2e-4)&(t[i]<1.2)
    p=o+t[:,None]*d; ok=t<1.2; peca=np.full(len(o),-1); nr=np.zeros((len(o),3)); q=p[ok]; F=campo(q); peca[ok]=IDX[F.argmin(-1)]; e=1e-3
    g=np.stack([campo(q+e*v).min(-1)-campo(q-e*v).min(-1) for v in np.eye(3)],-1); nr[ok]=g/np.linalg.norm(g,axis=-1,keepdims=True)
    return dict(peca=peca.reshape(H,W),profundidade=np.where(ok,.6-t,-9).reshape(H,W),normal=(nr@R.T).reshape(H,W,3),pos=p.reshape(H,W,3),pecas=NOMES,cx=larg/2*escala,cy=(alt-.01)*escala)
if __name__=='__main__':
    import time; from PIL import Image; t0=time.time(); L=[]
    for v in(0,30,90,130,180):
        g=gbuffer('x',v); c=np.random.RandomState(1).randint(60,255,(40,3)); i=c[g['peca']]*(.4+.6*g['normal'][...,2:]); i[g['peca']<0]=20; L.append(i.astype('uint8'))
    Image.fromarray(np.hstack(L)).resize((1380,612)).save('tmp/sim.png'); print(time.time()-t0)
