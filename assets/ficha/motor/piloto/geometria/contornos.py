"""Distancia (px da ficha) entre os contornos INTERNOS do modelo e os da ficha: contornos.py <nome>
Para cada par de pecas vizinhas na ficha, pega a fronteira entre elas nos dois mapas (4x) e tira a distancia media nos dois sentidos (e o p95). Par que sumiu de um dos lados conta como 6 px."""
import sys,json,numpy as np,gbuffer as gb
from scipy import ndimage as nd
from rotulos import config,alvo,VISTAS
from ajuste import alvo_liso
Z=4
PARES={'cabelo/testa':[('cabelo','pele_cabeca')],'cabelo/orelha':[('cabelo','orelha_')],'gola/vestido':[('gola','vestido_tronco'),('gola','manga_')],'manga/tronco':[('manga_','vestido_tronco')],'manga/braco':[('manga_','braco_')],'cinto':[('cinto','vestido_tronco'),('cinto','saia')],'bolso':[('bolso_','saia')],'braco/saia':[('braco_','saia')],'tranca/laco':[('tranca_','laco_')],'laco topo/cabelo':[('laco_topo','cabelo')],'meia/perna':[('meia_','perna_')],'sapato/meia':[('sapato_','meia_')]}
def fronteira(L,a,b):
    A,B=np.isin(L,a),np.isin(L,b); E=np.zeros(L.shape,bool)
    for s in ((slice(None),slice(None,-1),slice(None),slice(1,None)),(slice(None,-1),slice(None),slice(1,None),slice(None))): p,q=s[:2],s[2:]; m=(A[p]&B[q])|(B[p]&A[q]); E[p]|=m
    return E
def mede(nome,deformado):
    cfg=config(nome.split('_')[0]); PARES.update(cfg.get('pares_contorno',{})); P=cfg['pecas_lista']; ids=lambda s:[i for i,p in enumerate(P) if p.startswith(s)]; out={}
    ju={P.index(a):P.index(b) for a,b in cfg.get('junta',{a:'meia_'+a[-1] for a in P if a.startswith('abertura')}).items()}
    for v in VISTAS:
        L,_=alvo(cfg,v)
        for a,b in ju.items(): L[L==a]=b
        T=alvo_liso(L,Z); g=gb.vista(v,Z,deformado,nome); R=np.array([P.index(p) for p in g['pecas']]+[-1])[g['peca']]; o={}
        for n,ps in PARES.items():
            t=np.zeros(T.shape,bool);r=t.copy()
            for a,b in ps: t|=fronteira(T,ids(a),ids(b)); r|=fronteira(R,ids(a),ids(b))
            if t.sum()<8*Z: continue
            if r.sum()<Z: o[n]=(6.,6.); continue
            d1=nd.distance_transform_edt(~r)[t]/Z; d2=nd.distance_transform_edt(~t)[r]/Z; d=np.minimum(np.r_[d1,d2],6.); o[n]=(round(float((np.minimum(d1,6).mean()+np.minimum(d2,6).mean())/2),2),round(float(np.percentile(d,95)),2))
        out[v]=o
    return out
if __name__=='__main__':
    n=sys.argv[1]
    res={}
    for d in (False,True):
        if d and not len(gb.modelo(n)[5]): continue
        r=mede(n,d); k='deformado' if d else 'rigido'; res[k]=r; print(k); print('  %-18s'%'par'+''.join('%14s'%v for v in VISTAS)+'   media')
        for p in PARES:
            x=[r[v].get(p) for v in VISTAS]
            if not any(x): continue
            print('  %-18s'%p+''.join('%14s'%('-' if q is None else f'{q[0]:.2f}/{q[1]:.1f}') for q in x)+'%8.2f'%np.mean([q[0] for q in x if q]))
        print('  media geral',round(float(np.mean([q[0] for v in VISTAS for q in r[v].values()])),2))
    json.dump(res,open(gb.AQ/'saida'/n/'contornos.json','w'),indent=1)
