"""Mapa de pecas por vista, a partir da cor (materiais) e de poligonos aproximados do arquivo de configuracao.
Regra: os poligonos sao pintados em ordem; com lista de materiais, so pegam os pixels daquele material. Pixel sem dono vai para a peca mais proxima (ate 2,5 px); o resto (sombra do chao, vao mal recortado) fica ignorado (-2)."""
import json,sys,numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from scipy import ndimage as nd
from skimage.color import rgb2lab
AQ=Path(__file__).resolve().parent; FUND=AQ.parents[1]/'fundacao'
VISTAS=['34frente','frente','perfil','34costas','costas']
def config(n):
    c=json.load(open(AQ/'config'/f'{n}.json'))
    if 'regioes_arquivo' in c: c.update(json.load(open(AQ/'config'/c['regioes_arquivo'])))
    return c
def prancha(n):
    try: return config(n).get('prancha',n)
    except FileNotFoundError: return n
def _pol(p,H,W,k=8):
    im=Image.new('L',(W*k,H*k)); d=ImageDraw.Draw(im)
    if isinstance(p,dict): (x,y),r=p['c'],p['r']; d.ellipse([(x-r)*k,(y-r)*k,(x+r)*k,(y+r)*k],fill=1)
    else: d.polygon([(x*k,y*k) for x,y in p],fill=1)
    return np.asarray(im).reshape(H,k,W,k).mean((1,3))
def alvo(cfg,v):
    a=np.asarray(Image.open(FUND/'vistas'/cfg.get('prancha',cfg['nome'])/f'{v}.png').convert('RGBA')).astype(float)/255; M=a[...,3]>.5; H,W=M.shape
    if 'mapa' in cfg: L=np.load(AQ/'config'/cfg['mapa'])[v].astype(int); L[~M]=-1; return L,M      # regioes automaticas (automolde.py)
    lab=rgb2lab(a[...,:3]); mt=list(cfg['materiais']); h=lambda s:[int(s[i:i+2],16)/255 for i in(0,2,4)]
    d=np.stack([np.min([np.sqrt(((lab-rgb2lab(np.array(h(c))[None,None]))**2*[.25,1.7,1.7]).sum(-1)) for c in cfg['materiais'][k]],0) for k in mt]); mat=d.argmin(0)
    P=cfg['pecas_lista']; L=np.full((H,W),-1)
    for r in cfg['regioes'][v]:
        q=_pol(r[1],H,W)>.5
        if len(r)>2: q&=np.isin(mat,[mt.index(m) for m in r[2]])
        L[q&M]=P.index(r[0])
    ig=np.zeros((H,W),bool)
    if v in cfg.get('ignorar',{}): x0,y0,x1,y1=cfg['ignorar'][v]; yy,xx=np.mgrid[:H,:W]+.5; ig=(xx>x0)&(xx<x1)&(yy>y0)&(yy<y1)
    for k in np.unique(L[L>=0]):                                    # ilhas pequenas (sobrancelha solta, brilho)
        l,c=nd.label(L==k,np.ones((3,3))); 
        if c>1: s=nd.sum(L==k,l,range(1,c+1)); L[np.isin(l,1+np.where((s<12)&(s<s.max()))[0])]=-1
    dist,idx=nd.distance_transform_edt(L<0,return_indices=True); N=L[idx[0],idx[1]]; L=np.where((L<0)&M,np.where(dist<2.5,N,-2),L)
    L[~M]=-1; L[ig&M]=-2; return L,M
if __name__=='__main__':
    n=sys.argv[1]; cfg=config(n); r=np.random.default_rng(3); cor=(r.random((99,3))*200+55).astype(np.uint8); O=[]
    for v in VISTAS:
        L,M=alvo(cfg,v); a=np.asarray(Image.open(FUND/'vistas'/prancha(n)/f'{v}.png').convert('RGB')); k=5
        c=np.where((L>=0)[...,None],cor[L],0).astype(np.uint8); c[L==-2]=(0,0,255); up=lambda q:np.kron(q,np.ones((k,k,1),np.uint8))
        b=up(a); l=np.kron(L,np.ones((k,k),int)); e=(l!=np.roll(l,1,0))|(l!=np.roll(l,1,1)); b[e]=(0,255,255); o=np.hstack([up(c),b]); O.append(np.pad(o,((0,320*k-o.shape[0]),(0,8),(0,0))))
        falta=[p for p in cfg['pecas_lista'] if not (L==cfg['pecas_lista'].index(p)).any()]; print(v,'ignorados',int((L==-2).sum()),'nao vistas:',falta)
    Image.fromarray(np.hstack(O[:2])).save(AQ/'conf'/f'rotulos_{n}_a.png'); Image.fromarray(np.hstack(O[2:4])).save(AQ/'conf'/f'rotulos_{n}_b.png'); Image.fromarray(O[4]).save(AQ/'conf'/f'rotulos_{n}_c.png')
