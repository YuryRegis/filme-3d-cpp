"""Registro entre chaves vizinhas: fluxo optico medido SOBRE A SUPERFICIE (os dois desenhos levados para a carta do angulo do meio) e casamento das flores."""
from tex.flores import *; import hashlib; from skimage.registration import optical_flow_tvl1
E0 = 600
def marca(nome): r_ = AQ / "tex" / "dados" / f"rosto_{nome}{TAG}.json"; d = Gb.AQ / "saida" / nome; return hashlib.md5((os.environ.get("FORA", "") + rotulos_id(nome) + str((d / "malhas.npz").stat().st_size) + str((d / "malhas.npz").stat().st_mtime_ns) + json.dumps({k: v for k, v in config(nome).get("tex", {}).items() if k in ("tira_px", "rosto_vetor", "estampa", "decalques", "oculos")}, sort_keys=True) + id_oculos(nome).hex() + "".join((AQ / "tex" / f"{x}.py").read_text() for x in ("camadas", "flores", "face")) + (r_.read_text() if r_.exists() else "")).encode()).hexdigest()[:8]
def pares_chave(nome): K = chaves(nome); n = len(K); return [(i, (i + 1) % n) for i in range(n)]
def meio(nome, i, j): K = chaves(nome); a, b = K[i][1] % 360, K[j][1] % 360; return norm180(a + ((b - a) % 360) / 2)
def enq0(): return dict(escala=E0, W=int(.7 * E0), H=int(1.1 * E0), cx=.35 * E0, cy=1.05 * E0, pitch=None)
def fonte(nome, cam, peca, xy, k):
    from tex.pinta import amostra_chave; return amostra_chave(nome, cam, peca, xy, k, 4)
@functools.lru_cache(2)
def registro(nome, Z=4, usa_fluxo=True):
    """por par de chaves: xy do vertice na carta do meio; por peca, grades das cartas a e b (preenchidas) e o fluxo."""
    f = AQ / "tmp" / f"reg_{nome}_{marca(nome)}_{int(usa_fluxo)}.pkl"; import pickle
    if f.exists(): return pickle.load(open(f, "rb"))
    P, V_, *_ = modelo(nome); XY, W = cartas(nome, Z); cam, _ = estampa(nome, Z); R = []; q = enq0(); lim = 9 * E0 / 300
    for i, j in pares_chave(nome):
        y = meio(nome, i, j); g = bruto(nome, y, q["escala"], q["W"], q["H"], q["cx"], q["cy"], None, True, 1.2); m = g["ok"]; pc = g["peca"]; xa, xb = (interp(nome, g, XY[:, k]) for k in (i, j)); wa, wb = (interp(nome, g, W[:, [k]])[:, 0] for k in (i, j)); A, B = np.zeros(m.shape + (3,)), np.zeros(m.shape + (3,)); ca, cb = fonte(nome, cam, pc[m], xa, i), fonte(nome, cam, pc[m], xb, j); ok = (wa > .15) & (wb > .15) & np.isfinite(ca[:, 0]) & np.isfinite(cb[:, 0]); med = lambda c: c
        cb2 = cb.copy()
        for p in np.unique(pc[m]):                                             # tira a diferenca media de tom da peca: o fluxo segue desenho, nao iluminacao
            u = (pc[m] == p) & ok
            if u.sum() > 20: cb2[u] += np.median(ca[u] - cb[u], 0)
        A[m] = np.where(ok[:, None], ca, 0); B[m] = np.where(ok[:, None], cb2, 0); LA, LB = (nd.gaussian_filter(I @ [.3, .59, .11], .8) for I in (A, B)); fl = np.zeros((2,) + m.shape, np.float32)
        if usa_fluxo: fl = optical_flow_tvl1(LA.astype(np.float32), LB.astype(np.float32), attachment=9, tightness=.3, num_warp=12)
        G = {}; okk = np.zeros(m.shape, bool); okk[m] = ok; XA, XB = (np.zeros(m.shape + (2,)) for _ in "ab"); XA[m], XB[m] = xa, xb
        for p in np.unique(pc[m]):
            mp = pc == p; yy, xx = np.where(mp); a = 14; sl = np.s_[max(0, yy.min() - a):yy.max() + a + 1, max(0, xx.min() - a):xx.max() + a + 1]; mm = mp[sl]; ix = nd.distance_transform_edt(~mm, return_distances=False, return_indices=True); u = okk[sl] & nd.binary_erosion(mm, iterations=2); fx = np.zeros(mm.shape + (2,), np.float32)
            if u.sum() > 60:
                w = nd.gaussian_filter(u.astype(float), 3) + 1e-5
                for c, comp in ((0, fl[1][sl]), (1, fl[0][sl])): fx[..., c] = nd.gaussian_filter(np.clip(comp, -lim, lim) * u, 3) / w * np.clip(w * 3, 0, 1)
            G[int(p)] = (sl[1].start, sl[0].start, extrapola(XA[sl], mm), extrapola(XB[sl], mm), fx)
        U = Nu.projeta(vertices(nome, y), y, g["pitch"], q["escala"], q["cx"], q["cy"])[:, :2].astype(np.float32); R.append(dict(par=(i, j), y=y, U=U, G=G))
    t = f.with_suffix(f".{os.getpid()}")                                  # troca atomica: outro processo nunca le o registro pela metade
    with open(t, "wb") as h: pickle.dump(R, h)
    os.replace(t, f); return R
def extrapola(X, m):
    """continua a carta para fora da peca de forma linear local (gradiente do ponto de borda)."""
    ix = nd.distance_transform_edt(~m, return_distances=False, return_indices=True); return X[ix[0], ix[1]].astype(np.float32)
def grade(I, x0, y0, u): return np.stack([nd.map_coordinates(I[..., c], [np.clip(u[:, 1] - y0 - .5, 0, I.shape[0] - 1), np.clip(u[:, 0] - x0 - .5, 0, I.shape[1] - 1)], order=1) for c in range(2)], 1)
def desloca(R, p, u, t):
    """quanto mover a leitura nas cartas a e b, para pontos u (carta do meio) da peca p na fracao t."""
    if p not in R["G"]: return 0., 0.
    x0, y0, XA, XB, fx = R["G"][p]; f = grade(fx, x0, y0, u); t = np.asarray(t).reshape(-1, 1); return grade(XA, x0, y0, u - t * f) - grade(XA, x0, y0, u), grade(XB, x0, y0, u + (1 - t) * f) - grade(XB, x0, y0, u)
# ---------- flores
@functools.lru_cache(2)
def elementos(nome, Z=4):
    """para cada chave, os elementos com posicao no corpo; para cada par de chaves, quem vira quem."""
    P, V_, Fc, pf, D, K, pv = modelo(nome); XY, W = cartas(nome, Z); cam, E = estampa(nome, Z); Ch = chaves(nome); por = []; rest = V_
    for k, (r, y, v, esp) in enumerate(Ch):
        L = []
        for e in E:
            if e["v"] != v or (esp and e.get("fixo")): continue
            p = P.index(troca(e["p"]) if esp else e["p"]); vi = np.where(pv == p)[0]; d = np.linalg.norm(XY[vi, k] - e["c"], axis=1) + (W[vi, k] < .02) * 1e3; o = np.argsort(d)[:4]
            if d[o[0]] > 6 * Z: continue
            w = 1 / (d[o] + .3); w /= w.sum(); L.append(dict(e=e, k=k, p=p, vi=vi[o], w=w, pos=w @ rest[vi[o]], fr=float(w @ W[vi[o], k]), todas=w @ W[vi[o]]))
        por.append(L)
    kf = [k for k, c in enumerate(Ch) if c[0] == "frente"]                       # decalque no lado espelhado: e o da frente, sem espelhar
    for k, (r, y, v, esp) in enumerate(Ch):
        if esp and kf and v != "34costas": por[k] += [dict(x, fr=float(x["w"] @ W[x["vi"], k])) for x in por[kf[0]] if x["e"].get("fixo")]
    M = []
    for i, j in pares_chave(nome):
        a, b = por[i], por[j]; C = np.array([[np.linalg.norm(x["pos"] - z["pos"]) * 300 / 9. + np.linalg.norm(x["e"]["corm"][1:] - z["e"]["corm"][1:]) / 40 + abs(np.log(x["e"]["area"] / z["e"]["area"])) * .25 + (9 if x["p"] != z["p"] or x["e"].get("fixo") or z["e"].get("fixo") else 0) for z in b] for x in a]) if a and b else np.zeros((0, 0)); par = {}
        if C.size:
            for x, z in zip(*linear_sum_assignment(np.minimum(C, 1.9))):
                if C[x, z] < 1.9: par[x] = z
        for x, X_ in enumerate(a):                                              # decalques casam por peca, sempre
            for z, Z_ in enumerate(b):
                if X_["e"].get("fixo") and Z_["e"].get("fixo") and X_["p"] == Z_["p"]: par[x] = z
        M.append(par)
    return por, M
