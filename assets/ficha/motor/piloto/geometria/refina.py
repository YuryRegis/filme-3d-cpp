"""refina.py <nome> <estado>: refaz o mapa de regioes com o modelo ja ajustado como guia (a peca so cresce barato perto de onde o modelo a poe). Resolve fronteira sem traco nem degrau de cor. Grava o mapa por cima (o primeiro fica em *_0.npz)."""
import sys,shutil
from ajuste_m import *
import semeia as sm
def refina(nome,est,mu=.05,folga=2.5,teto=9.):
    s,_=carrega(est); d=json.load(open(AQ/'config'/'auto'/f'{nome}.json')); arq=AQ/'config'/s.cfg['mapa']; ini=arq.with_name(arq.stem+'_0.npz')
    if not ini.exists(): shutil.copy(arq,ini)
    X=s.X(); O={}; P=s.P; ant=np.load(arq)
    for v in VISTAS:
        g,p,e,cx,cy=s.cam[v]; H,W=s.M[v].shape; z=sm.Z; t,_,_=raster(projeta(X,g,p,e*z,cx*z,cy*z),s.F,W*z,H*z); R=np.where(t>=0,s.pf[t],-1); a=sm.prepara(s.cfg['prancha'],v); a['guia']={}
        for k,q in enumerate(P): D=nd.distance_transform_edt(R!=k)/z if (R==k).any() else np.full(R.shape,teto+folga); a['guia'][q]=mu*np.clip(D-folga,0,teto)
        O[v]=sm.segmenta(a,d['sementes'][v],P).astype(np.int16); print(v,'pixels trocados %.1f%%'%(100*(O[v]!=ant[v])[s.M[v]].mean()))
    np.savez_compressed(arq,**O)
if __name__=='__main__': refina(*sys.argv[1:3])
