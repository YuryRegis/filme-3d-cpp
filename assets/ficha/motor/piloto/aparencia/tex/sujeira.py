"""SUJEIRA entre chaves: o que a nitidez media nao acusa. uso: sujeira girl <pasta> [guinadas] [rotulo]
Tres medidas por quadro (figura a 600 px), comparadas com o nivel das chaves:
 dente  por mil dos pontos a 1,8 px as fronteiras de peca cuja cor salta contra os vizinhos AO LONGO da borda: contorno picotado, pontas serrilhadas
 preto  pixels quase pretos (L < 13) por mil: fundo da ficha vazando para dentro da figura
 cor    maior desvio (dE) de uma peca visivel contra a cor dela nas chaves vizinhas: botao preto"""
from tex.pinta import *; import renderizar as Rz; from concurrent.futures import ProcessPoolExecutor
H = 600; K = H / 300; GUI = (6, 13, 20, 35, 45, 55, 65, 75, 95, 107, 117, 140, 153, 167)
def bordas_pintadas(L, pc):
    """anda a 1,8 px da ficha para dentro de cada fronteira de peca; dente = fragmento curto (<= 3 px) com salto de L > 7 contra a mediana dos vizinhos imediatos ao longo da borda."""
    n = t = 0; M = np.zeros(L.shape, bool)
    for i in np.unique(pc[pc >= 0]):
        m = pc == i
        if m.sum() < 80: continue
        yy, xx = np.where(m); sl = np.s_[max(0, yy.min() - 2):yy.max() + 3, max(0, xx.min() - 2):xx.max() + 3]; d = nd.distance_transform_edt(np.pad(m[sl], 1))[1:-1, 1:-1]; Ls = L[sl]; y, x = np.where((d > 1.8 * K) & (d <= 1.8 * K + 1.5))
        if len(y) < 12: continue
        T = cKDTree(np.c_[y, x]).query_ball_point(np.c_[y, x], 1.6); v = Ls[y, x]; z = np.array([abs(v[a] - np.median(v[b])) for a, b in enumerate(T)]) > 7; n += z.sum(); t += len(y); M[sl][y[z], x[z]] = True
    l, q = nd.label(nd.binary_dilation(M), np.ones((3, 3)))                  # linha de luz ou de sombra e longa; defeito e fragmento curto
    for i, b in enumerate(nd.find_objects(l), 1):
        if max(z.stop - z.start for z in b) > 3 * K + 2: M[b] &= l[b] != i
    return 1000 * M.sum() / max(t, 1), M
def quadro_medida(q):
    n, y, m, pasta = q; cfg = config(n); lin, a, T = pinta(n, y, H, 2, m, cfg); im = Rz.png(saida(lin, a, 2, cfg, K)); A = np.asarray(im).astype(float) / 255; fig = A[..., 3] > .98; lab = rgb2lab(A[..., :3]); pc = T.peca[::2, ::2][:fig.shape[0], :fig.shape[1]]; cor = {}; pc = np.where(fig, pc, -1); dente, M = bordas_pintadas(lab[..., 0], pc); preto = (lab[..., 0] < 13) & fig; 
    for i, p in enumerate(T.pecas):
        z = (pc == i) & fig
        if z.sum() > 60 * 1: cor[p] = (lab[z].mean(0).tolist(), int(z.sum()))
    if pasta:
        im.save(f"{pasta}/s_{y:06.2f}.png"); o = (A[..., :3] * A[..., 3:] * 255).astype(np.uint8); z = nd.binary_dilation(M, iterations=2) & ~nd.binary_dilation(M, iterations=1); o[z] = (0, 255, 255); Image.fromarray(o).save(f"{pasta}/m_{y:06.2f}.png")
    return y, dict(dente=dente, preto=1000 * preto.sum() / fig.sum(), cor=cor)
def mede(n, pasta=None, gui=GUI, modo="chaves"):
    if pasta: Path(pasta).mkdir(parents=True, exist_ok=True)
    Kv = [abs(k[1]) for k in chaves(n) if not k[3]]; cartas(n); registro(n)
    with ProcessPoolExecutor(2) as ex: R = dict(ex.map(quadro_medida, [(n, float(y), modo, pasta) for y in sorted(set(Kv) | set(gui))]))
    ref = {c: max(R[y][c] for y in Kv) for c in ("dente", "preto")}; med = {c: float(np.mean([R[y][c] for y in Kv])) for c in ref}
    for y in R:
        if y in Kv: R[y]["dcor"], R[y]["qual"] = 0., ""; continue
        a, b = max(k for k in Kv if k < y), min(k for k in Kv if k > y); w = (0., "")
        for p, (c, z) in R[y]["cor"].items():
            ds = [np.linalg.norm(np.array(c) - R[k]["cor"][p][0]) for k in Kv if p in R[k]["cor"] and (k in (a, b))] or [np.linalg.norm(np.array(c) - R[k]["cor"][p][0]) for k in Kv if p in R[k]["cor"]]
            if ds and min(ds) > w[0]: w = (float(min(ds)), p)
        R[y]["dcor"], R[y]["qual"] = w
    print("guinada dente preto  cor"); [print(f"{y:6.1f}{'*' if y in Kv else ' '} {R[y]['dente']:6.2f} {R[y]['preto']:5.2f} {R[y]['dcor']:5.1f} {R[y]['qual']}") for y in sorted(R)]
    E_ = [y for y in R if y not in Kv]; print("CHAVES media/max dente %.2f/%.2f preto %.2f/%.2f | ENTRE media/max dente %.2f/%.2f preto %.2f/%.2f cor max %.1f" % (med["dente"], ref["dente"], med["preto"], ref["preto"], np.mean([R[y]["dente"] for y in E_]), max(R[y]["dente"] for y in E_), np.mean([R[y]["preto"] for y in E_]), max(R[y]["preto"] for y in E_), max(R[y]["dcor"] for y in E_)), flush=True); return R
if __name__ == "__main__": n, p = sys.argv[1:3]; g = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else GUI; R = mede(n, p, g); json.dump({str(k): {a: b for a, b in v.items() if a != "cor"} for k, v in R.items()}, open(f"{p}/sujeira.json", "w"), indent=1)
