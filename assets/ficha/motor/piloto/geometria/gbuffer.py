"""G-buffer do modelo, para qualquer guinada e resolucao.
gbuffer(yaw, pitch=None, escala=301.5, deformado=False, nome='girl', largura=None, altura=None, cx=None, cy=None) -> dict HxW:
  peca (int, indice em 'pecas'; -1 = vazio), profundidade (em A, MAIOR = mais perto), normal (3; x direita da tela, y cima, z para a camera),
  pos (3; posicao de REPOUSO no corpo, em A, sem deformacao), pecas (lista), cx, cy, escala.
escala = px por A. pitch None = inclinacao das cameras. Sem cx/cy/largura/altura: quadro centrado no eixo, com folga.
vista(nome_da_vista, zoom, deformado): mesmo enquadramento do recorte de fundacao/vistas, zoom vezes maior."""
import json,functools,numpy as np
from nucleo import AQ,raster,projeta,base_camera,normais
@functools.lru_cache(4)
def _carrega(nome,marca):
    d=AQ/'saida'/nome; m=np.load(d/'malhas.npz'); D=np.load(d/'deforma.npz'); P=[str(x) for x in m['pecas']]; V=[];F=[];pf=[];dv=[];n=0
    for i,p in enumerate(P): v=m[p+'_v'].astype(float); f=m[p+'_f']; V.append(v);F.append(f+n);pf+=[i]*len(f);n+=len(v); dv.append(D[p] if len(D['chaves_yaw']) else np.zeros((len(v),0,3)))
    return P,np.vstack(V),np.vstack(F),np.array(pf),np.vstack(dv).astype(float),D['chaves_yaw']
def modelo(nome):
    d=AQ/'saida'/nome; return _carrega(nome,(d/'malhas.npz').stat().st_mtime_ns+(d/'deforma.npz').stat().st_mtime_ns)
def pesos(g,K):
    """peso de cada chave em g (periodico, cosseno): continuo, 1 na chave"""
    K=np.asarray(K)%360; w=np.zeros(len(K)); g=g%360; o=np.argsort(K); k=K[o]; j=np.searchsorted(k,g,side='right')-1; a,b=o[j%len(k)],o[(j+1)%len(k)]; ka=K[a]; d=(K[b]-ka)%360 or 360; t=((g-ka)%360)/d; t=.5-.5*np.cos(np.pi*t); w[a]+=1-t; w[b]+=t; return w
def cameras(nome='girl'): return json.load(open(AQ/'saida'/nome/'cameras.json'))
def vertices(nome,yaw,deformado): 
    P,V,F,pf,D,K=modelo(nome); return V+np.tensordot(D,pesos(yaw,K),(1,0)) if deformado and len(K) else V
def gbuffer(yaw,pitch=None,escala=301.5,deformado=False,nome='girl',largura=None,altura=None,cx=None,cy=None):
    P,V,F,pf,D,K=modelo(nome)
    if pitch is None: pitch=cameras(nome)['frente']['pitch']
    X=vertices(nome,yaw,deformado); H=int(altura or np.ceil(1.08*escala)); W=int(largura or np.ceil(.56*escala)); cx=W/2 if cx is None else cx; cy=H-.05*escala if cy is None else cy
    t,b,d=raster(projeta(X,yaw,pitch,escala,cx,cy),F,W,H); ok=t>=0; N=np.zeros_like(X)
    for i in range(len(P)): N+=normais(X,F[pf==i])
    f=F[t]; n=(N[f]*b[...,None]).sum(-2); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; n=n@base_camera(yaw,pitch).T; q=(V[f]*b[...,None]).sum(-2); n[~ok]=0; q[~ok]=0
    return dict(peca=np.where(ok,pf[t],-1),profundidade=np.where(ok,d/escala,-np.inf).astype(np.float32),normal=n.astype(np.float32),pos=q.astype(np.float32),pecas=P,cx=cx,cy=cy,escala=escala)
def vista(v,zoom=4,deformado=False,nome='girl'):
    c=cameras(nome)[v]; return gbuffer(c['yaw'],c['pitch'],c['escala_px']*zoom,deformado,nome,c['largura']*zoom,c['altura']*zoom,c['cx']*zoom,c['cy']*zoom)
if __name__=='__main__':
    import sys; from PIL import Image
    z=4; O=[]
    for v in cameras(): g=vista(v,z,'def' in sys.argv); n=g['normal']; O.append(np.pad(np.where(g['peca'][...,None]>=0,(n*.5+.5)*255,0),((0,310*z-n.shape[0]),(0,8),(0,0))).astype(np.uint8))
    Image.fromarray(np.hstack(O)).save(AQ/'tmp'/'gb.png')
