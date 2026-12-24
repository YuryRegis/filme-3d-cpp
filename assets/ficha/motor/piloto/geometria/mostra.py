import sys;sys.path.insert(0,__import__('os').path.dirname(__file__))
import gbuffer as gb,numpy as np;from PIL import Image
from rotulos import *
def arg(g):
    n=g['normal'];ok=g['peca']>=0;l=np.array([-.45,.6,.66]);sh=np.clip(n@l,0,1)*.75+.2+.1*n[...,2];d=np.where(ok,g['profundidade'],-9);ed=(np.abs(d-np.roll(d,1,0))>.012)|(np.abs(d-np.roll(d,1,1))>.012)|(g['peca']!=np.roll(g['peca'],1,0))|(g['peca']!=np.roll(g['peca'],1,1));c=np.clip(sh,0,1)[...,None]*np.array([228,218,208.]);c[ed]*=.4;return np.where(ok[...,None],c,28).astype(np.uint8)
if __name__=='__main__':
    n='girl' if len(sys.argv)<4 else sys.argv[3]; z=int(sys.argv[2]) if len(sys.argv)>2 else 4;O=[]
    for v in VISTAS: a=arg(gb.vista(v,z,sys.argv[1]=='def',n));O.append(np.pad(a,((0,310*z-len(a)),(0,8),(0,0))))
    Image.fromarray(np.hstack(O)).save(str(gb.AQ/'conf'/f'vistas_{n}_{sys.argv[1]}.png'))
