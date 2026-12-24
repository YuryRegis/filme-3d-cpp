"""acha as pontas de mecha no contorno do cabelo de cada vista e as poe em 3D (na borda da massa vista daquela camera). Generico: so usa o mapa de regioes e as cameras."""
import sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from scipy import ndimage as nd
from skimage.measure import find_contours
from nucleo import base_camera
def pontas2d(L,M,k,sig=5.,minimo=1.1,sep=6.):
    """pontas do contorno externo do rotulo k: (x,y,saliencia, meia largura)"""
    Q=np.pad(M.astype(float),12); H=np.pad(L==k,12); s=nd.gaussian_filter(Q,sig); D=np.where(s>.5,-nd.distance_transform_edt(s>.5),nd.distance_transform_edt(s<=.5)); C=max(find_contours(nd.gaussian_filter(Q,.6),.5),key=len)[:-1]; e=nd.map_coordinates(nd.gaussian_filter(D,.7),C.T,order=1); hc=nd.map_coordinates(nd.binary_dilation(H,iterations=2).astype(float),C.T,order=1)>.5; n=len(C); st=np.linalg.norm(np.diff(C,axis=0,append=C[:1]),axis=1).mean(); w=int(sep/st); O=[]
    for i in range(n):
        j=np.arange(i-w,i+w+1)%n
        if hc[i] and e[i]>minimo and e[i]>=e[j].max():
            f=lambda d:next((q for q in range(1,int(16/st)) if e[(i+d*q)%n]<max(.0,e[i]*.25)),int(16/st))*st; O.append((C[i,1]-12+.5,C[i,0]-12+.5,e[i],(f(1)+f(-1))/2))
    return O
def pontas3d(alvos,cams,k,centro,vistas=('frente','perfil','34frente','34costas'),dist=11.,maximo=26,pitch=2.,escala=1.):
    """alvos {v:(L,M)}, cams {v:[guinada,cx,cy]}; devolve lista (ponta xyz, meia largura, comprimento). Vista e espelhada nunca: o cabelo e assimetrico"""
    T=[]
    for v in vistas:
        g,cx,cy=cams[v][:3]; B=base_camera(g,pitch); c=np.array(centro,float)@B.T
        for x,y,s,l in pontas2d(*alvos[v],k,5*escala,max(1.1*escala,.9),6*escala):
            P=np.array([x-cx,cy-y,c[2]])@B
            if all(np.linalg.norm(P-q[0])>dist for q in T): T.append((P,l,s,v))
    T.sort(key=lambda t:-t[2]); return [(p.round(2).tolist(),round(float(np.clip(l*1.35,6.5*escala,11*escala)),2),round(float(np.clip(6*escala+2.2*s,9*escala,17*escala)),2),v) for p,l,s,v in T[:maximo]]
if __name__=='__main__':
    from rotulos import *
    n=sys.argv[1]; c=config(n); al={v:alvo(c,v) for v in VISTAS}
    for t in pontas3d(al,c['cameras'],c['pecas_lista'].index('cabelo'),[m for m in c['moldes'] if m['peca']=='cabelo'][0]['centro']): print(t)
