"""valores iniciais da calota a partir de meias medidas da cabeleira (generico)"""
import sys,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from moldes import Calota
def raios(rx,ry_c,ry_b,zf,zb,n=2.25,nj=8,nk=5,th=165,ovo=0):
    """raios iniciais da calota: superelipsoide assimetrico (frente, tras, cima, baixo), por minimos quadrados"""
    T,A=np.meshgrid(np.radians(np.linspace(3,th,40)),np.radians(np.linspace(0,180,37)),indexing='ij'); d=np.stack([np.sin(T)*np.sin(A),np.cos(T),np.sin(T)*np.cos(A)],-1); s=np.stack([np.full(T.shape,rx),np.where(d[...,1]>0,ry_c,ry_b),np.where(d[...,2]>0,zf,zb)],-1); R=(np.abs(d/s)**n).sum(-1)**(-1/n); a=np.degrees(A); y=np.degrees(T); R=R*(1-ovo*np.exp(-((a-52)/24)**2)*np.exp(-((y-100)/38)**2))
    o=Calota(dict(centro=[0,0,0],raios=np.zeros((nj,nk)),thmax=th)); B=[]
    for j in range(nj):
        for k in range(nk): o.p['raios']=np.eye(nj*nk)[j*nk+k].reshape(nj,nk); B.append(o.R(T,A).ravel())
    return np.linalg.lstsq(np.vstack([np.array(B).T,np.eye(nj*nk)*.3]),np.r_[R.ravel(),np.zeros(nj*nk)],rcond=None)[0].reshape(nj,nk).round(3).tolist()
