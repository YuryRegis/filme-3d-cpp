"""G-buffer PROVISORIO: le o estado do ajuste da geometria (so leitura) enquanto a interface oficial nao sai."""
import sys,pickle,numpy as np
from pathlib import Path
GEO=Path(__file__).resolve().parent.parent/'geometria'; sys.path.insert(0,str(GEO))
import nucleo as Nu, rotulos as Ro
_c={}
def _ler(nome):
    if nome not in _c:
        cfg=Ro.config(nome); V0,F,pv,pf,cv,perm=Nu.modelo(cfg); d=pickle.load(open(GEO/'estado'/f'{nome}.pkl','rb')); N=np.zeros_like(V0)
        for i in range(len(cfg['pecas_lista'])):
            m=pf==i
            if m.any(): n=Nu.normais(d['X'],F[m]); q=np.unique(F[m]); N[q]=n[q]
        A_=float(cfg['A_px']); y0=float(d['X'][:,1].min()); d['X']=d['X']-[0,y0,0]                      # contrato: sola em y=0
        for v,c in d['cam'].items(): c[4]-=c[2]*y0*np.cos(np.radians(c[1]))
        _c[nome]=(cfg,d,F,pf,N,float(cfg['A_px']))
    return _c[nome]
def cameras(nome):
    cfg,d,F,pf,N,A=_ler(nome); return {v:dict(yaw=c[0],pitch=c[1],escala_px=c[2]*A,cx=c[3],cy=c[4]) for v,c in d['cam'].items()}
def gbuffer(nome,yaw,pitch=0,escala=300,deformado=True,larg=.5,alt=1.08):
    cfg,d,F,pf,N,A=_ler(nome); W,H=int(np.ceil(larg*escala)),int(np.ceil(alt*escala)); cx,cy=W//2,int((alt-.04)*escala); X=d['X']/A; U=Nu.projeta(X,yaw,pitch,escala,cx,cy); t,b,z=Nu.raster(U,F,W,H,d['phi']); ok=t>=0; f=F[np.where(ok,t,0)]
    P=(X[f]*b[...,None]).sum(2); n=(N[f]*b[...,None]).sum(2)@Nu.base_camera(yaw,pitch).T; n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
    return dict(peca=np.where(ok,pf[np.where(ok,t,0)],-1),profundidade=np.where(ok,z/escala,-9.),normal=np.where(ok[...,None],n,0),pos=np.where(ok[...,None],P,0),pecas=cfg['pecas_lista'],cx=cx,cy=cy)
