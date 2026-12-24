import sys,json,shutil; from cabeca import *
# uso: monta.py <nome> [maos]   le saida/<nome>, grava saida/<nome>_v2 (oculos sempre; maos so com manga comprida)
def mascara(s,z=8):
    o={}
    for v in VISTAS:
        W,H=Image.open(F+f'{s.base}/{v}.png').size; a=Image.new('L',(W*z,H*z)); d=ImageDraw.Draw(a); w=int(round((s.m['traco']+1.4)*z))
        for l,(x,y,rx,ry) in s.m['aro'].get(v,{}).items(): t=np.linspace(0,2*np.pi,90); d.line([(float(x+rx*np.cos(i))*z,float(y+ry*np.sin(i))*z) for i in t],fill=1,width=w,joint='curve')
        for k in('ponte','haste'):
            for n in(v,v+'_d'):
                p=s.m[k].get(n) if n in s.m[k] else None
                if p: d.line([(x*z,y*z) for x,y in p],fill=1,width=w,joint='curve')
        m=np.asarray(a,float).reshape(H,z,W,z).mean((1,3)); o['aro_'+v]=m>=.35; o['saliente_'+v]=(poli(s.m['saliente'][v],W,H).reshape(H,z,W,z).mean((1,3))>=.5) if v in s.m['saliente'] else np.zeros((H,W),bool)
    return o
def grava(b,maos=None,oc=True):
    m,saida=b,b+'_v2'; s=Oculos(b,m); src,dst=AQ/'saida'/m,AQ/'saida'/saida; q=s.ajusta(); M=dict(np.load(src/'malhas.npz')); D=dict(np.load(src/'deforma.npz')); A=s.A; P=[str(p) for p in M['pecas']]
    Vh,Dh=M['pele_cabeca_v']*A,D['pele_cabeca']*A; print(b,'q',q.round(2)); i=np.unique(s.F[s.pf==P.index('pele_cabeca')]); s.V=s.V.copy()
    ref=np.vstack([M[k+'_v']*A for k in('pele_cabeca','orelha_e','orelha_d')]); rd=np.concatenate([D[k]*A for k in('pele_cabeca','orelha_e','orelha_d')]); K=cKDTree(ref)
    def Dcab(v,X): return rd[K.query(X)[1],VISTAS.index(v)]
    Vn=Vh.astype(float)
    for volta in range(2):      # oculos -> cabeca -> haste reencosta na cabeca nova
        X,T=s.monta(q); o=s.desloca(q,Dcab,5.); Vn,H=recua(s,q,Vh.astype(float),Dh,M['pele_cabeca_f'],o,X); s.V[i]=Vn/A
    M['pele_cabeca_v']=(Vn/A).astype(np.float32); X,T=s.monta(q); o=s.desloca(q,Dcab,5.); print('  avanco para a camera (e,d)',s.avanca(q,o,Dh)); Do=np.stack([o[v] for v in VISTAS]+[o[v][s.perm]*[-1,1,1] for v in('34frente','perfil','34costas')],1); print('  amplitude oculos',{v:round(float(np.linalg.norm(o[v],axis=1).max()),1) for v in VISTAS})
    if maos: maos(s,M,D,P)
    P2=P+['oculos']; M['pecas']=np.array(P2); D['pecas']=np.array(P2); M['oculos_v'],M['oculos_f'],D['oculos']=(X/A).astype(np.float32),T,(Do/A).astype(np.float32)
    dst.mkdir(exist_ok=True)
    for f in('cameras.json',): shutil.copy(src/f,dst/f)
    for f,o_ in(('malhas.npz',M),('deforma.npz',D)): np.savez_compressed(dst/('t_'+f),**o_); (dst/('t_'+f)).replace(dst/f)
    np.savez_compressed(dst/'mascara_oculos.npz',**mascara(s)); return s
if __name__=='__main__':
    f=None
    if 'maos' in sys.argv[2:]: from mao import maos as f
    grava(sys.argv[1],f)
