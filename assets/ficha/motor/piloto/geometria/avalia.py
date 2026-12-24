"""avalia.py <nome> [giro]  Mede saida/<nome> contra a ficha, com a camera gravada (sem realinhar) e com a regua (que realinha).
Acerto de regiao: % dos pixels da ficha cuja peca coincide com a do modelo; 'folga' = aceita a peca certa a ate 1,5 px (0,5% A)."""
import sys,json,subprocess,numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as nd
import gbuffer as gb
from rotulos import config,alvo,VISTAS,prancha
sys.path.insert(0,str(gb.AQ.parents[1]/'agentes'/'regua')); import comparar as rg
Z=4
base=lambda n:n.split('_')[0]                      # girl_teste usa a ficha e a config de girl
def fundido(cfg,L):
    P=cfg['pecas_lista']; L=L.copy()
    for a in('abertura_e','abertura_d'):
        if a in P: L[L==P.index(a)]=P.index('meia_'+a[-1])
    return L
def mede(nome,deformado,regua=True):
    cfg=config(base(nome)); P=cfg['pecas_lista']; out={}
    for v in VISTAS:
        L,M=alvo(cfg,v); L=fundido(cfg,L); g=gb.vista(v,Z,deformado,nome); m=np.array([P.index(p) for p in g['pecas']]+[-1]); R=m[g['peca']]; H,W=M.shape; al=(R>=0).reshape(H,Z,W,Z).mean((1,3)); a=al>.5
        r=R.reshape(H,Z,W,Z).transpose(0,2,1,3).reshape(H,W,-1); q=np.array([[np.bincount(c+1).argmax()-1 for c in l] for l in r]); ok=L>=0; perto=np.zeros_like(ok)
        for k in np.unique(L[ok]): d=nd.distance_transform_edt(q!=k) if (q==k).any() else np.full(L.shape,99.); perto|=(L==k)&(d<=1.5)
        suave=np.asarray(Image.open(gb.AQ.parents[1]/'fundacao'/'alfa_suave'/prancha(base(nome))/f'{v}.png')).astype(float)/255; F=14; c=rg.contorno(np.pad(suave,F).astype(np.float32),np.pad(al,F).astype(np.float32),np.ones(H+2*F,bool))
        o=dict(iou=round(100*(a&M).sum()/(a|M).sum(),2),contorno=round(c[0],2),contorno_p95=round(c[1],2),regiao=round(100*(q[ok]==L[ok]).mean(),2),regiao_folga=round(100*perto[ok].mean(),2))
        if regua:                                     # cor chapada por peca, so para a silhueta da regua
            im=np.asarray(Image.open(gb.AQ.parents[1]/'fundacao'/'vistas'/prancha(base(nome))/f'{v}.png').convert('RGB')).astype(float); cor=np.zeros((len(P)+1,3))
            for k in range(len(P)): cor[k]=im[L==k].mean(0) if (L==k).any() else 150
            rgba=np.dstack([cor[R],(R>=0)*255.]).astype(np.uint8); j=rg.comparar(Image.fromarray(rgba),f'{prancha(base(nome))}/{v}'); s=j['medidas']['silhueta']; o.update(regua_iou=round(100*s['iou'],2),regua_contorno=round(s['contorno_media_px'],2),regua_escala=j['ajuste']['escala_ficha_por_render']*Z)
        out[v]=o
    return out
def amplitude(nome):
    P,V,F,pf,D,K=gb.modelo(nome)
    if not len(K): return {}
    c=gb.cameras(nome); o={}
    for k in range(5):
        v=VISTAS[k]; B=gb.base_camera(c[v]['yaw'],c[v]['pitch']); d=np.linalg.norm(D[:,k]@B[:2].T,axis=1)*100; o[v]=dict(p50=round(float(np.median(d)),2),p95=round(float(np.percentile(d,95)),2),max=round(float(d.max()),2))
    return o
def giro(nome,deformado,passo=10,Es=2.2):
    p=gb.cameras(nome)['frente']['pitch']; e=301.5*Es; sai=gb.AQ/'saida'/nome/('giro_def' if deformado else 'giro_rig'); sai.mkdir(exist_ok=True); L=[]; cfg=config(base(nome)); r=np.random.default_rng(3)
    for y in range(0,360,passo):
        g=gb.gbuffer(y,p,e,deformado,nome,largura=int(.58*e)); n=g['normal']; ok=g['peca']>=0; l=np.array([-.45,.6,.66]); sh=np.clip(n@l,0,1)*.75+.2+.1*n[...,2]; d=np.where(ok,g['profundidade'],-9); ed=(np.abs(d-np.roll(d,1,0))>.012)|(np.abs(d-np.roll(d,1,1))>.012); c=np.clip(sh,0,1)[...,None]*np.array([228,218,208.]); c[ed]*=.45; im=np.dstack([np.where(ok[...,None],c,0),ok*255]).astype(np.uint8); Image.fromarray(im).save(sai/f'yaw_{y:03d}.png'); L.append(np.where(ok[...,None],im[...,:3],28).astype(np.uint8))
    n=9; O=np.vstack([np.hstack(L[i:i+n]) for i in range(0,len(L),n)]); Image.fromarray(O[:len(O)//2]).save(gb.AQ/'conf'/f'giro_{nome}_{"def" if deformado else "rig"}_a.png'); Image.fromarray(O[len(O)//2:]).save(gb.AQ/'conf'/f'giro_{nome}_{"def" if deformado else "rig"}_b.png')
    return json.loads(subprocess.run([sys.executable,str(gb.AQ.parents[1]/'agentes'/'regua'/'entre_vistas.py'),str(sai)],capture_output=True,text=True).stdout)
if __name__=='__main__':
    n=sys.argv[1]; res={}
    for d in (False,True):
        if d and not len(gb.modelo(n)[5]): continue
        k='deformado' if d else 'rigido'; res[k]=mede(n,d); print(k)
        for v,o in res[k].items(): print(f'  {v:9}',o)
        for q in ('iou','regiao','regiao_folga','regua_iou'): print('   ',q,'media',round(np.mean([o[q] for o in res[k].values()]),2),'pior',min(o[q] for o in res[k].values()))
        if 'giro' in sys.argv: res[k+'_giro']=giro(n,d); print(res[k+'_giro'])
    res['amplitude_pctA']=amplitude(n); print(res['amplitude_pctA']); json.dump(res,open(gb.AQ/'saida'/n/'medidas.json','w'),indent=1)
