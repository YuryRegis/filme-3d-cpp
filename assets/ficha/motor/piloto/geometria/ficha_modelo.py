"""Ficha | argila do publicado (deformado), nas 5 vistas: ficha_modelo.py <nome> -> conf/ficha_modelo_<nome>.png"""
import sys,numpy as np,gbuffer as gb
from PIL import Image
from rotulos import VISTAS,prancha
from mostra import arg
n=sys.argv[1]; z=4; F=gb.AQ.parents[1]/'fundacao'/'vistas'/prancha(n.split('_')[0]); O=[]
for v in VISTAS:
    a=Image.open(F/f'{v}.png').convert('RGBA'); b=Image.new('RGBA',a.size,(90,90,120,255)); b.alpha_composite(a); r=np.asarray(b.convert('RGB').resize((a.width*z,a.height*z),3)); g=arg(gb.vista(v,z,True,n))
    for q in (r,g): O.append(np.pad(q[:1240],((0,1240-min(1240,q.shape[0])),(0,8),(0,0))))
Image.fromarray(np.hstack(O)).save(gb.AQ/'conf'/f'ficha_modelo_{n}.png')
