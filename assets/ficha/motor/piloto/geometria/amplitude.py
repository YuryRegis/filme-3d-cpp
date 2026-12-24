"""Amplitude da deformacao medida NA TELA: pixels visiveis e pixels do contorno (os vertices escondidos diluem o percentil)."""
import sys,json,numpy as np,gbuffer as gb
from nucleo import *
from scipy import ndimage as nd
def amp(nome):
    P,V,F,pf,D,K=gb.modelo(nome); o={}
    for k,(v,c) in enumerate(gb.cameras(nome).items()):
        z=3; X=gb.vertices(nome,c['yaw'],True); t,b,d=raster(projeta(X,c['yaw'],c['pitch'],c['escala_px']*z,c['cx']*z,c['cy']*z),F,c['largura']*z,c['altura']*z); ok=t>=0; m=np.linalg.norm((X-V)@base_camera(c['yaw'],c['pitch'])[:2].T,axis=1)*100; a=(m[F[t]]*b).sum(-1); bd=ok&~nd.binary_erosion(ok); q=lambda x:[round(float(y),2) for y in np.percentile(x,[50,95,100])]
        pc={P[i]:q(a[ok&(pf[t]==i)]) for i in range(len(P)) if (ok&(pf[t]==i)).any()}; o[v]=dict(visivel=q(a[ok]),contorno=q(a[bd]),contorno_por_peca={P[i]:q(a[bd&(pf[t]==i)]) for i in range(len(P)) if (bd&(pf[t]==i)).any()},visivel_por_peca=pc)
    return o
if __name__=='__main__':
    r=amp(sys.argv[1]); [print(v,{k:x[k] for k in ('visivel','contorno')},'piores no contorno',sorted(x['contorno_por_peca'].items(),key=lambda y:-y[1][1])[:4]) for v,x in r.items()]; json.dump(r,open(gb.AQ/'saida'/sys.argv[1]/'amplitude.json','w'),indent=1)
