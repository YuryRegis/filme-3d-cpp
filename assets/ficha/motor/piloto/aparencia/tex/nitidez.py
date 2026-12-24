"""PROVA/PROPOSTA (nao substitui a regua do giro): separa a nitidez em (a) detalhe do miolo e (b) definicao das bordas de oclusao, por pixel de borda; e mede, SO COM A GEOMETRIA, quanta borda
de oclusao existe em cada angulo. uso: nitidez <nome> <saida.json> [passo] [borra=sigma]"""
from tex.pinta import *; import renderizar as Rz; from concurrent.futures import ProcessPoolExecutor
def grad(im): L = rgb2lab(im[..., :3]); return np.sqrt(sum(nd.sobel(L[..., i], j) ** 2 for i in range(3) for j in (0, 1))) / 8
def topo(v): v = np.sort(v)[::-1]; return float(v[:max(1, len(v) // 5)].mean()) if len(v) > 50 else 0.
def oclusao(T, forma):
    """fronteira entre pecas ou degrau de profundidade dentro da mesma peca, na resolucao da imagem final."""
    q = T.peca.shape[0] // forma[0]; f = np.s_[q // 2::q, q // 2::q]; pc = T.peca[f][:forma[0], :forma[1]]; z = np.nan_to_num(np.asarray(T.g["profundidade"], float)[f][:forma[0], :forma[1]], posinf=0, neginf=0); e = np.zeros(pc.shape, bool)
    for a in ((np.s_[1:], np.s_[:-1]), (np.s_[:, 1:], np.s_[:, :-1])): dentro = (pc[a[0]] >= 0) & (pc[a[1]] >= 0); e[a[0]] |= dentro & ((pc[a[0]] != pc[a[1]]) | (abs(z[a[0]] - z[a[1]]) > 6 / 300))
    return e, pc
def um(q):
    n, y, sig = q; cfg = config(n); lin, a, T = pinta(n, norm180(y) if y != 180 else 180., 300, 4, "chaves", cfg); im = np.asarray(Rz.png(saida(lin, a, 4, cfg, 1.)).convert("RGBA")).astype(float) / 255
    if sig: im[..., :3] = nd.gaussian_filter(im[..., :3], (sig, sig, 0))
    d = nd.binary_erosion(im[..., 3] > .9, iterations=4); G = grad(im); e, pc = oclusao(T, G.shape); perto = nd.binary_dilation(e, iterations=3); mx = nd.maximum_filter(G, 5); N = max(1, d.sum() // 5); th = np.sort(G[d])[::-1][N - 1]; po = float(G[d & perto & (G >= th)].sum() / N)
    return dict(y=y, regua=topo(G[d]), miolo=topo(G[d & ~perto]), borda=float(mx[e & d].mean()), oclusao=100 * float((e & d).sum()) / d.sum(), parte_ocl=po)
def razoes(n, R):
    Y = np.array([r["y"] for r in R]); ky = np.array(sorted({float(k[1]) % 360 if k[0] != "costas" else 180. for k in chaves(n)})); q = np.r_[ky - 360, ky, ky + 360]; O = {}
    for c in ("regua", "miolo", "borda", "oclusao"): N = np.array([r[c] for r in R]); at = lambda k: N[int(np.argmin(abs((Y - k + 180) % 360 - 180)))]; O[c] = N / np.interp(Y, q, [at(k) for k in q])
    I = lambda c: np.interp(Y, q, [np.array([r[c] for r in R])[int(np.argmin(abs((Y - k + 180) % 360 - 180)))] for k in q]); O["corrigida"] = np.array([r["regua"] for r in R]) / (I("regua") - I("parte_ocl") * (1 - O["oclusao"])); return Y, O          # referencia com a borda de oclusao que a GEOMETRIA mostra naquele angulo
if __name__ == "__main__":
    n, f = sys.argv[1:3]; ps = int(sys.argv[3]) if len(sys.argv) > 3 else 5; sig = float(sys.argv[4]) if len(sys.argv) > 4 else 0; cartas(n)
    ang = sorted(set(range(0, 360, ps)) | {float(k[1]) % 360 if k[0] != "costas" else 180. for k in chaves(n)})
    with ProcessPoolExecutor(2) as ex: R = list(ex.map(um, [(n, y, sig) for y in ang]))
    json.dump(R, open(f, "w")); Y, O = razoes(n, R)
    for c in O: print(n, "borrado %g" % sig if sig else "", "%-8s min %.3f em %g mediana %.3f abaixo de .9: %s" % (c, O[c].min(), Y[O[c].argmin()], np.median(O[c]), [round(float(y)) for y, x in zip(Y, O[c]) if x < .9]))
    print("correlacao regua x oclusao (so geometria): %.2f" % np.corrcoef(O["regua"], O["oclusao"])[0, 1])
