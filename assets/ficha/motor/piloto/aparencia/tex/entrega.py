"""folha ficha x UNICA x CHAVES, closes a 960 px, expressoes. uso: entrega girl <pasta>"""
from tex.pinta import *; import renderizar as Rz
B = (24, 24, 30)
def cola(I, f):
    h = max(i.height for i in I); o = Image.new("RGB", (sum(i.width for i in I), h), B); x = 0
    for i in I: o.paste(i, (x, 0), i if i.mode == "RGBA" else None); x += i.width
    if f: o.save(f)
    return o
n, d = sys.argv[1], Path(sys.argv[2]); L = []; E = 600
for m in ("ficha", "unica", "chaves"):
    I = []
    for v in ("frente", "34frente", "perfil", "34costas", "costas"):
        c = Gb.cameras(n)[v]
        if m == "ficha": a = Image.open(RAIZ / "fundacao" / "vistas" / n / f"{v}.png").convert("RGBA"); a = a.resize([int(round(s * E / c["escala_px"])) for s in a.size], Image.LANCZOS); f = Image.new("RGBA", (int(.56 * E), int(1.08 * E))); f.paste(a, ((f.width - a.width) // 2, int(round(f.height - .05 * E - c["cy"] * E / c["escala_px"])))); I.append(f)
        else: I.append(Rz.png(render(n, c["yaw"], E, 2, m)))
    L.append(cola(I, None))
o = Image.new("RGB", (L[0].width, sum(i.height for i in L)), B); y = 0
for i in L: o.paste(i, (0, y)); y += i.height
o.save(d / "folha.png")
def corte(y, m="chaves", exp=None): a = Rz.png(render(n, y, 960, 2, m, exp=exp)); return a.crop((a.width // 2 - 240, 25, a.width // 2 + 240, 505))
cola([corte(y) for y in [Gb.cameras(n)[v]["yaw"] for v in ("frente", "34frente", "perfil", "34costas")]], d / "close960_chaves.png"); cola([corte(y) for y in (13, 45, 65, 107)], d / "close960_entre.png")
X = [{}, dict(abre_e=.45, abre_d=.45), dict(abre_e=0, abre_d=0), dict(boca_abre=.5), dict(boca_abre=1, boca_larg=.8), dict(sobr_int=.012, sobr_ext=.004, boca_abre=.3)]
cola([corte(12, exp=e).crop((90, 20, 390, 320)) for e in X], d / "expressoes.png")
