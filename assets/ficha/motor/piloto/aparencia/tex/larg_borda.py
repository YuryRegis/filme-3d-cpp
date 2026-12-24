"""largura da transicao das bordas (px da imagem) a 960 px: contraste local / inclinacao maxima, nas 5% bordas mais fortes."""
from tex.pinta import *; import renderizar as Rz
P = modelo(sys.argv[1])[0]; c = Gb.cameras(sys.argv[1])["frente"]; H = 960
def larg(L, m):
    L = nd.gaussian_filter(L, .4); g = np.hypot(nd.sobel(L, 0), nd.sobel(L, 1)) / 8; D = nd.maximum_filter(L, 11) - nd.minimum_filter(L, 11); q = m & (D > 15); t = np.percentile(g[q], 90); s = q & (g >= t); return float(np.median(D[s] / g[s]))
a = np.asarray(Rz.png(render(sys.argv[1], 0., H, 2, "chaves"))).astype(float) / 255; L = rgb2lab(a[..., :3])[..., 0]; dentro = nd.binary_erosion(a[..., 3] > .9, iterations=12); h, w = L.shape; yy = np.arange(h)[:, None] * np.ones(w); olhos = dentro & (yy > .165 * h) & (yy < .215 * h); saia = dentro & (yy > .45 * h) & (yy < .68 * h)
f = Image.open(RAIZ / "fundacao/vistas" / sys.argv[1] / "frente.png").convert("RGBA"); s = H / c["escala_px"]; f = np.asarray(f.resize([int(round(x * s)) for x in f.size], Image.BICUBIC)).astype(float) / 255; F = rgb2lab(f[..., :3])[..., 0]; fd = nd.binary_erosion(f[..., 3] > .9, iterations=12); y2 = (np.arange(F.shape[0]) + (h - .05 * H - c["cy"] * s))[:, None] * np.ones(F.shape[1])
print("render  olhos %.1f px  saia %.1f px" % (larg(L, olhos), larg(L, saia))); print("ficha ampliada bicubica  olhos %.1f  saia %.1f" % (larg(F, fd & (y2 > .165 * h) & (y2 < .215 * h)), larg(F, fd & (y2 > .45 * h) & (y2 < .68 * h))))
