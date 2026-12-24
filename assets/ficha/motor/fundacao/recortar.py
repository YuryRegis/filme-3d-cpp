"""Recorta as 5 vistas do giro de uma prancha e gera mascara RGBA.  uso: recortar.py <prancha.png> <nome> [ordem das vistas]
v2 (regua): distancia de cor ate a RETA preto->fundo (a sombra do chao e o fundo escurecido, entao some junto);
figura = componente conexo (nada de janela fixa: men/costas inteiro); vaos = regioes largas (>=2 px) com cor de fundo.
alfa 0/255 em <vista>.png (formato antigo); alfa suave da borda em alfa_suave/<nome>/<vista>.png. Gravacao atomica."""
import sys, json, os, numpy as np
from PIL import Image
from pathlib import Path
from scipy import ndimage as nd
from skimage.color import rgb2lab
V = ["34frente", "frente", "perfil", "34costas", "costas"]
VAO_MED, VAO_MIN = 3.0, 14               # dE do contorno | dE mediano max. de um vao | area min. de um vao (px)
src, nome = sys.argv[1:3]; raiz = Path(__file__).parent; ordem = sys.argv[3].split(",") if len(sys.argv) > 3 else V
if sorted(ordem) != sorted(V): sys.exit("ERRO: a ordem precisa ter as cinco vistas: " + ",".join(V))
out = raiz / "vistas" / nome; suave = raiz / "alfa_suave" / nome
for p in (out, suave): p.mkdir(parents=True, exist_ok=True)
ALT = 296                                          # altura da figura com que o metodo foi calibrado (px)
q2 = np.ones((2, 2), bool)
def distancia(lab, bg): k = np.clip((lab @ bg) / (bg @ bg), 0, 1)[..., None]; return np.sqrt(((lab - k * bg) ** 2).sum(-1))
def moldura(d, H):
    """linhas horizontais dos paineis: a cabeca costuma encostar nelas. As verticais ficam: nenhuma figura do giro as toca, e uma perna reta pareceria linha"""
    g = nd.binary_opening(d > 3, np.ones((1, int(.25 * H)), bool)); return nd.binary_dilation(g & ~nd.binary_opening(g, np.ones((7, 7), bool)), iterations=1)
def procura(d, lim, H):
    """cinco figuras em pe, lado a lado, da mesma altura; a fileira mais alta da prancha"""
    cheio = (d > lim) & ~moldura(d, H); l0, _ = nd.label(cheio, np.ones((3, 3))); C = []
    for i, (sy, sx) in enumerate(nd.find_objects(l0), 1):
        h, w = sy.stop - sy.start, sx.stop - sx.start
        if h > .15 * H and .1 < w / h < .68:
            n = (l0[sy, sx] == i).sum()
            if .12 < n / (h * w) < .9: C.append((i, sy, sx, h))
    G = []
    for c in C:                                        # fileira: figuras da mesma altura e com os pes na mesma linha
        q = sorted([x for x in C if abs(x[3] - c[3]) < .07 * c[3] and abs(x[1].stop - c[1].stop) < .06 * c[3]], key=lambda x: x[2].start)
        if len(q) == 5: G.append((c[3], q))
    if not G: return cheio, l0, None
    alt = max(g[0] for g in G); return cheio, l0, min((g[1] for g in G if g[0] > .8 * alt), key=lambda q: np.mean([x[1].stop for x in q]))      # entre as grandes, a fileira de cima
def acha(im):
    lab = rgb2lab(im); H = lab.shape[0]; L = lab[..., 0]; h, e = np.histogram(L[L < 45], 90, (0, 45)); m = e[h.argmax()]; bg = np.median(lab[np.abs(L - m - .25) < 1.2], 0)     # fundo = tom escuro mais comum
    if bg[0] > 30: sys.exit("ERRO: fundo claro demais (L=%.0f). O metodo precisa de fundo liso e escuro." % bg[0])
    d = distancia(lab, bg)
    R = []
    for lim in (6.0, 5.0, 4.2, 3.5, 3.0, 2.6):       # roupa escura quase da cor do fundo: um limite menor junta a figura inteira
        cheio, l, q = procura(d, lim, H)
        if q: R.append((lim, cheio, l, q, np.mean([x[1].stop for x in q]), sum(nd.binary_erosion(np.pad(l[x[1], x[2]] == x[0], 1), iterations=3).sum() for x in q)))       # miolo: a borda sempre cresce quando o limite cai
    if not R: sys.exit("ERRO: nao achei cinco figuras de corpo inteiro, em pe, lado a lado e da mesma altura. Confira o turnaround (fundo liso escuro, figuras separadas).")
    y0 = min(r[4] for r in R); R = [r for r in R if r[4] < y0 + .05 * H]; mx = max(r[5] for r in R)
    lim, cheio, l, q = next(r[:4] for r in R if r[5] > .985 * mx); return lab, bg, d, lim, cheio, l, q      # o maior limite que nao perde peca escura
orig = Image.open(src).convert("RGB"); im = np.asarray(orig); lab, bg, d, LIM, cheio, l, q = acha(im); h = float(np.median([x[3] for x in q])); esc = ALT / h
if not 270 < h < 320:                                 # prancha em outra escala: normaliza e procura de novo
    orig = orig.resize((round(orig.width * esc), round(orig.height * esc)), Image.LANCZOS); im = np.asarray(orig); lab, bg, d, LIM, cheio, l, q = acha(im)
if esc > 1.25: print("AVISO: figuras com so %.0f px de altura; ampliadas %.2fx, o detalhe fica limitado" % (h, esc))
if LIM < 6:                                            # contorno pelo limite alto (limpo); do baixo entram so as areas largas (roupa escura), nunca o halo fino da borda
    alto = (d > 6) & ~moldura(d, len(d)); baixo = nd.median_filter(d, 5) > 2.2; baixo[min(x[1].stop for x in q) - 36:] = False; baixo &= ~nd.binary_dilation(moldura(d, len(d)), iterations=7); g = nd.binary_opening(baixo & ~alto, np.ones((3, 3), bool)); r_, n_ = nd.label(g); ii = range(1, n_ + 1); g = np.isin(r_, 1 + np.where((nd.sum(g, r_, ii) >= 30) & (nd.mean(d, r_, ii) > 3.4))[0]) if n_ else g; cheio = alto | nd.binary_dilation(g, iterations=2) & baixo; cheio = cheio | nd.binary_closing(cheio, np.ones((3, 3), bool)) & baixo; LIM = max(LIM, 3.6)
aj = raiz / "pranchas" / f"{nome}_ajuste.json"          # correcao a mao: {"tira": [poligonos], "poe": [poligonos]} em px da prancha usada (a de fundacao/pranchas)
if aj.exists():
    from skimage.draw import polygon2mask
    for k, val in (("tira", False), ("poe", True)):
        for p in json.loads(aj.read_text()).get(k, []): z = polygon2mask(d.shape, np.array(p, float)[:, ::-1]); z = z if val else z & (d < 9); cheio[z] = val; d[z] = np.maximum(d[z], 8) if val else 0      # tirar so mexe no escuro: nunca corta pele nem roupa clara
(raiz / "pranchas").mkdir(exist_ok=True); orig.save(raiz / "pranchas" / f"{nome}RefAnime.png")
lig = nd.binary_closing(cheio, np.ones((3, 3), bool)); pe = min(x[1].stop for x in q) - 36; lig[pe:] = cheio[pe:]; l, _ = nd.label(lig); l[~cheio] = 0; fig = []        # fecha so acima dos pes: o rotulo fica a poucos px
for _, sy, sx, _h in q:
    r = l[sy, sx]; i = int(np.bincount(r[r > 0]).argmax()); y, x = np.where(l == i); sy, sx = slice(int(y.min()), int(y.max()) + 1), slice(int(x.min()), int(x.max()) + 1); fig.append((sx.start, i, sy, sx))
print("limite de contorno %.1f | escala %.3f | fundo Lab %s" % (LIM, 1 if 270 < h < 320 else esc, bg.round(1).tolist()))
def mascara(i, sy, sx):
    y0, y1, x0, x1 = sy.start - 6, sy.stop + 2, sx.start - 6, sx.stop + 6; y0 = max(y0, 0)
    L, D = l[y0:y1, x0:x1], d[y0:y1, x0:x1]; m = L == i
    for j in np.unique(L[nd.binary_dilation(m, iterations=2)]):          # mechas/pontas soltas coladas na figura
        if j not in (0, i) and 3 <= (l == j).sum() < 600: m |= L == j
    livre = ~m; largo = nd.binary_opening(np.pad(livre, 2, constant_values=True), q2)[2:-2, 2:-2]
    r, n = nd.label(largo); fora = np.zeros_like(m); vaos = []; resto = []; LL = lab[y0:y1, x0:x1, 0]
    borda = set(np.unique(np.r_[r[0], r[-1], r[:, 0], r[:, -1]])) - {0}
    for j in range(1, n + 1):
        c = r == j; a = int(c.sum())
        if j in borda: fora |= c; continue
        if a < 8: continue
        md, ml = np.median(D[c]), np.median(LL[c])    # vao: cor de fundo ou de sombra; dobra escura de roupa e mais clara
        if a >= VAO_MIN and md < min(VAO_MED, .7 * LIM) and (a >= 90 or ml < bg[0] + .3) or a >= 30 and md < min(3.6, .8 * LIM) and ml < bg[0]: fora |= c; vaos.append((c, md))
        elif md < min(3.5, .78 * LIM): resto.append((c, md))
    for c, md in resto:                               # lascas do mesmo vao, separadas pela abertura
        if any((nd.binary_dilation(c, iterations=4) & v).any() for v, _ in vaos): fora |= c; vaos.append((c, md))
    vaos = [[int(c.sum()), round(float(md), 1), int(np.where(c)[1].mean() + x0), int(np.where(c)[0].mean() + y0)] for c, md in vaos]
    m = ~fora; m = nd.gaussian_filter(m.astype(float), .55) > .5         # tira degrau de 1 px sem mover o contorno
    fiapo = m & ~nd.binary_opening(np.pad(m, 1), np.ones((3, 3), bool))[1:-1, 1:-1] & (D < 14); m &= ~fiapo   # grao escuro do fundo grudado na borda
    r, n = nd.label(m); s = nd.sum(m, r, range(1, n + 1)); m = np.isin(r, 1 + np.where(s >= 6)[0])
    a = np.clip((D - 2) / 10, 0, 1); dentro = nd.binary_erosion(m, iterations=1); viz = nd.binary_dilation(m, iterations=1)
    return m, np.where(dentro, 1, np.where(viz, np.where(m, np.maximum(a, .5), np.minimum(a, .49)), 0)), y0, x0, vaos
def grava(img, p):
    tmp = p.with_name("." + p.name + ".tmp"); img.save(tmp, "PNG"); os.replace(tmp, p)
info = {"fundo_lab": bg.round(2).tolist(), "vistas": {}, "colunas": [[int(f[3].start), int(f[3].stop - 1)] for f in fig]}
for v, (_, i, sy, sx) in zip(ordem, fig):
    m, a, oy, ox, vaos = mascara(i, sy, sx)
    ys, xs = np.where(m); y0, y1, xa, xb = oy + ys.min(), oy + ys.max() + 1, ox + xs.min(), ox + xs.max() + 1
    s = (slice(y0 - oy, y1 - oy), slice(xa - ox, xb - ox)); rgb = im[y0:y1, xa:xb]
    grava(Image.fromarray(np.dstack([rgb, m[s] * 255]).astype("uint8")), out / f"{v}.png")
    grava(Image.fromarray((a[s] * 255).round().astype("uint8")), suave / f"{v}.png")
    info["vistas"][v] = {"bbox": [int(xa), int(y0), int(xb), int(y1)], "altura": int(y1 - y0), "largura": int(xb - xa), "vaos": vaos}
p = out / ".info.tmp"; p.write_text(json.dumps(info, indent=1)); os.replace(p, out / "info.json")
print(nome, {v: (x["largura"], x["altura"], x["vaos"]) for v, x in info["vistas"].items()})
