"""cabeca.py: recua SO a faixa dos oculos na pele_cabeca. demanda = contorno dos 3/4 e perfil sem a parte saliente dos oculos + folga atras do aro; campo suave e simetrico, na forma de repouso (deformacao intacta)."""
from oculos import *
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, zoom
from scipy.spatial import cKDTree
import scipy.sparse as sp
def poli(p,W,H,z=8):
    im=Image.new('L',(W*z,H*z)); ImageDraw.Draw(im).polygon([(x*z,y*z) for x,y in p],fill=1); return np.asarray(im)>0
def alvo_sd(s,v,z=8):
    a=np.asarray(Image.open(F+f'{s.base}/{v}.png').convert('RGBA'))[...,3]/255.; H,W=a.shape; m=zoom(np.pad(a,4,mode='constant'),z,order=1,grid_mode=True,mode='grid-constant')[4*z:-4*z,4*z:-4*z]>.5
    if v in s.m['saliente']: m&=~poli(s.m['saliente'][v],W,H,z)[:m.shape[0],:m.shape[1]]
    return (edt(~m)-edt(m))/z
def recua(s,q,Vh,Dh,Fh,Do=None,Vo=None,folga=.45,voltas=10,raio=7.,log=print):
    """Vh repouso (px), Dh desloc (px) da cabeca; Vo/Do = oculos em repouso e desloc por vista. Devolve Vh novo. Minimos quadrados: laplaciano + demanda + protegidos (linha media, contorno de frente, fora da faixa)."""
    from scipy.sparse.linalg import splu
    n=len(Vh); E=np.vstack([Fh[:,[0,1]],Fh[:,[1,2]],Fh[:,[2,0]]]); L=sp.coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(n,n)).tocsr(); L=((L+L.T)>0).astype(float); L=sp.diags(1/np.maximum(np.asarray(L.sum(1)).ravel(),1))@L-sp.eye(n)
    h=np.median(np.linalg.norm(Vh[E[:,0]]-Vh[E[:,1]],axis=1)); esp=np.array([-1,1,1]); per=cKDTree(Vh*esp).query(Vh)[1]; cy=s.c['frente']['cy']; ys=[p[1] for v in s.m['saliente'].values() for p in v]; y0,y1=cy-max(ys)-2,cy-min(ys)+2
    fora=np.clip(np.maximum(y0-Vh[:,1],Vh[:,1]-y1)/14,0,1)**2; D0=np.tile([0,0,1.],(n,1))      # so em profundidade: a largura de frente nao muda
    meio=np.clip(1.5-np.abs(Vh[:,0])/1.4,0,1)*(Vh[:,2]>0); borda=np.clip((4-Vh[:,2])/6,0,1); w0=.02+2*fora+60*meio+3*borda; al=.02*(raio/h)**4*16; SD={v:alvo_sd(s,v) for v in('34frente','perfil','34costas')}; H=np.zeros(n); R=np.full(n,-1.)
    for k in range(voltas):
        X=Vh-D0*H[:,None]; dem=np.zeros(n); pior={}
        for v in VISTAS[:4]:
            i=VISTAS.index(v); U=s.tela(X+Dh[:,i],v)
            if v in SD:
                sd=SD[v]; a=(U*8).astype(int); e=sd[np.clip(a[:,1],0,sd.shape[0]-1),np.clip(a[:,0],0,sd.shape[1]-1)]; e=np.where((U[:,0]>s.c[v]['cx'])&(fora<1)&(meio<=0),e,0); pior[v]=round(float(e.max()),2); dem=np.maximum(dem,np.maximum(e-.2,0)/np.maximum(np.abs(D0@s.B[v][0]),.6))
            if v in('34costas','perfil'): continue
            for g in(0,1):
                if v=='perfil' and g==1: continue
                t=(s.g==g)&(s.w==0)&(np.arange(len(s.g))-np.argmax(s.g==g)<96*12)&((v!='perfil')|(np.abs(s.Vo[:,0])>q[0]-.6*q[3])); O=s.Vo[t]+Do[v][t]; UO=s.tela(O,v); zO=O@s.B[v][2]; d,j=cKDTree(UO).query(U); mesmo=(X[:,0]<0)==(g==0); z=(X+Dh[:,i])@s.B[v][2]
                zmin=zO[cKDTree(UO).query(U,k=6)[1]].min(1); ez=np.where(mesmo&(d<.9)&(X[:,2]>0)&(z<zmin+(6 if v=='perfil' else 14)),z-zmin+folga,0); ez=np.maximum(ez,0); pior['z'+v+'ed'[g]]=round(float(ez.max()),2); dem=np.maximum(dem,ez/np.maximum(D0@s.B[v][2],.5))
        dem=np.maximum(dem,dem[per]); at=dem>.02; R[at]=np.maximum(R[at],np.minimum(H[at]+dem[at],9)); wd=np.where((R>=0)&(meio<=0),1.5,0); H=splu((al*(L.T@L)+sp.diags(w0*np.where((R>=0)&(meio<=0),.05,1)+wd)).tocsc()).solve(wd*np.maximum(R,0)); H=(H+H[per])/2
        if k in(0,voltas-1): log('  volta',k,pior,'recuo',round(float(H.min()),2),round(float(H.max()),2))
    return Vh-D0*H[:,None],H
