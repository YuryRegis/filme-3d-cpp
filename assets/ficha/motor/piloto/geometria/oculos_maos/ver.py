import sys; from pathlib import Path; G_=Path(__file__).resolve().parents[1]; sys.path[:0]=[str(G_)]
import numpy as np; from PIL import Image,ImageDraw; import gbuffer as gb; from rotulos import VISTAS
F=str(G_.parents[1]/'fundacao'/'vistas')+'/'
def ficha(n,v,z):
    im=Image.open(F+f'{n}/{v}.png').convert('RGBA'); b=Image.new('RGBA',im.size,(90,90,130,255)); b.alpha_composite(im); return b.convert('RGB').resize((im.width*z,im.height*z),Image.LANCZOS)
def grade(im,x0,y0,x1,y1,z,p=5):
    im=im.crop((x0*z,y0*z,x1*z,y1*z)); d=ImageDraw.Draw(im)
    for x in range((x0+p-1)//p*p,x1,p): d.line([((x-x0)*z,0),((x-x0)*z,im.height)],fill=(0,255,255) if x%10==0 else (60,130,140)); x%10==0 and d.text(((x-x0)*z+2,1),str(x),fill=(255,255,0))
    for y in range((y0+p-1)//p*p,y1,p): d.line([(0,(y-y0)*z),(im.width,(y-y0)*z)],fill=(0,255,255) if y%10==0 else (60,130,140)); y%10==0 and d.text((1,(y-y0)*z+1),str(y),fill=(255,255,0))
    return np.asarray(im)
def linha(L): h=max(a.shape[0] for a in L); return np.hstack([np.pad(a,((0,h-a.shape[0]),(0,8),(0,0))) for a in L])
def pilha(L): w=max(a.shape[1] for a in L); return np.vstack([np.pad(a,((0,8),(0,w-a.shape[1]),(0,0))) for a in L])
