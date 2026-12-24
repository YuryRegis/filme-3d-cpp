"""Ferramentas comuns: cor, G-buffer (malha real ou simulado), pontos do repouso -> tela, carta (u,v) por peca, tracos."""
import json, sys, numpy as np
from pathlib import Path
from scipy import ndimage as nd
from scipy.spatial import cKDTree
AQ = Path(__file__).resolve().parent; RAIZ = AQ.parents[1]; GEO = AQ.parent / "geometria"
V = ["34frente", "frente", "perfil", "34costas", "costas"]
s2l = lambda c: np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.asarray(c) + .055) / 1.055) ** 2.4)
l2s = lambda c: np.where(np.asarray(c) <= .0031308, np.asarray(c) * 12.92, 1.055 * np.clip(c, 1e-9, None) ** (1 / 2.4) - .055)
hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def junta(a, b): return {k: junta(a[k], b[k]) if k in a and k in b and isinstance(a[k], dict) and isinstance(b[k], dict) else b.get(k, a.get(k)) for k in {**a, **b}}
def config(nome): return junta(json.load(open(AQ / "config" / "estilo.json")), json.load(open(AQ / "config" / f"{nome}.json")))        # estilo comum + o que e do personagem
def oficial(nome): return (GEO / "gbuffer.py").exists() and (GEO / "saida" / nome / "cameras.json").exists()
def camera(nome, vista):
    if not oficial(nome): import gb_prov; return gb_prov.cameras(nome)[vista]
    return json.load(open(GEO / "saida" / nome / "cameras.json"))[vista]
class Tela:
    """G-buffer + utilitarios. k = px deste buffer por px da ficha (figura de ~300 px)."""
    def __init__(s, g, k, yaw):
        s.__dict__.update(peca=g["peca"], Z=g["profundidade"], N=g["normal"], P=g["pos"], pecas=list(g["pecas"]), k=k, yaw=(yaw + 180) % 360 - 180, g=g)
        s.h, s.w = s.peca.shape; s.fig = s.peca >= 0; s.yy, s.xx = np.mgrid[:s.h, :s.w].astype(np.float32); s._kd = {}; s._af = {}
    def id(s, p): return s.pecas.index(p) if p in s.pecas else -9
    def m(s, *ps): return np.isin(s.peca, [s.id(p) for p in ps])
    def arvore(s, p):
        if p not in s._kd: y, x = np.where(s.m(p)); s._kd[p] = (cKDTree(s.P[y, x]) if len(y) else None, x, y)
        return s._kd[p]
    def projeta(s, p, pts, eps=None):
        """pontos (repouso) da peca p -> xy na tela e visibilidade, pelo proprio G-buffer: vale com deformacao e oclusao."""
        t, x, y = s.arvore(p); pts = np.asarray(pts, float).reshape(-1, 3); eps = eps or 1.6 / (300 * s.k)
        if t is None: return np.zeros((len(pts), 2)), np.zeros(len(pts), bool)
        d, i = t.query(pts, k=min(3, len(x))); d = d.reshape(len(pts), -1); i = i.reshape(len(pts), -1); w = 1 / (d + 1e-6)
        return np.stack([(x[i] * w).sum(1) / w.sum(1), (y[i] * w).sum(1) / w.sum(1)], 1), d[:, 0] < max(eps, .0035)
    def afim(s, p):
        """pos -> xy ajustado nos pixels da peca (rotacao rigida exata; absorve a deformacao media). Serve para ancora escondida."""
        if p not in s._af:
            y, x = np.where(s.m(p)); n = len(y); q = slice(None, None, max(1, n // 4000)); A = np.c_[s.P[y[q], x[q]], np.ones(len(y[q]))]
            s._af[p] = np.linalg.lstsq(A, np.c_[x[q], y[q]], rcond=None)[0]
        return s._af[p]
    def proj_afim(s, p, pts): pts = np.asarray(pts, float).reshape(-1, 3); return np.c_[pts, np.ones(len(pts))] @ s.afim(p)
def limpa(g, r):
    """tira ilhas e serrilha de interpenetracao entre pecas (< ~r px): voto por gaussiana; o pixel trocado herda a superficie do vizinho da peca vencedora."""
    I = g["peca"]; f = I >= 0; buraco = nd.binary_closing(np.pad(f, 9), structure=nd.generate_binary_structure(2, 1), iterations=max(1, int(1.6 * r)))[9:-9, 9:-9] & ~f     # fresta fina entre pecas (< ~1 px): herda o vizinho
    if buraco.any():
        ix = nd.distance_transform_edt(~f, return_distances=False, return_indices=True); g = dict(g)
        for k in ("peca", "profundidade", "normal", "pos"): g[k] = g[k].copy(); g[k][buraco] = g[k][ix[0][buraco], ix[1][buraco]]
        I = g["peca"]
    best = np.full(I.shape, -1., np.float32); J = I.copy()
    for i in np.unique(I):
        y, x = np.where(I == i); a = int(3 * r) + 1; sl = np.s_[max(0, y.min() - a):y.max() + a + 1, max(0, x.min() - a):x.max() + a + 1]; q = nd.gaussian_filter((I[sl] == i).astype(np.float32), r, truncate=3); w = q > best[sl]; best[sl][w] = q[w]; J[sl][w] = i
    J[I < 0] = np.where(best[I < 0] > .75, J[I < 0], -1); J[(I >= 0) & (J < 0)] = I[(I >= 0) & (J < 0)]; o = dict(g); o["peca"] = J; o["profundidade"], o["normal"], o["pos"] = g["profundidade"].copy(), g["normal"].copy(), g["pos"].copy()
    for i in np.unique(J[J != I]):
        if i < 0: continue
        m = (J == i) & (I != i); y, x = np.where(J == i); sl = np.s_[max(0, y.min() - 1):y.max() + 2, max(0, x.min() - 1):x.max() + 2]; ix = nd.distance_transform_edt(I[sl] != i, return_indices=True)[1]; ms = m[sl]
        for k in ("profundidade", "normal", "pos"): o[k][sl][ms] = g[k][sl][ix[0][ms], ix[1][ms]]
    return o
def suaviza_na_peca(F, ids, sig):
    """media gaussiana sem misturar pecas."""
    out = np.zeros_like(F); 
    for i in np.unique(ids[ids >= 0]):
        y, x = np.where(ids == i); a = int(3 * sig) + 1; sl = np.s_[max(0, y.min() - a):y.max() + a, max(0, x.min() - a):x.max() + a]; m = (ids[sl] == i).astype(np.float32); w = nd.gaussian_filter(m, sig, truncate=3) + 1e-6
        for c in range(F.shape[-1]): out[sl][..., c] = np.where(m > 0, nd.gaussian_filter(F[sl][..., c] * m, sig, truncate=3) / w, out[sl][..., c])
    return out
# ---------- carta: (u,v) por peca em unidade A, u continuo pela emenda ----------
def carta(c, P):
    """c = {tipo: cil|esf|plano, c:[x,y,z], r}. cil: u=ang*r, v=y. esf: azimutal equidistante a partir do topo (singular so embaixo)."""
    if "eixo" in c: e = np.array(sorted(c["eixo"])); q = np.stack([P[..., 0] - np.interp(P[..., 1], e[:, 0], e[:, 1]), P[..., 1], P[..., 2] - np.interp(P[..., 1], e[:, 0], e[:, 2])], -1)
    else: q = P - np.array(c["c"])
    if c["tipo"] == "cil": return np.stack([np.arctan2(q[..., 0], q[..., 2]) * c["r"], P[..., 1]], -1)
    if c["tipo"] == "esf":
        r = np.linalg.norm(q, axis=-1) + 1e-9; f = np.arccos(np.clip(q[..., 1] / r, -1, 1)) * c["r"]; a = np.arctan2(q[..., 0], q[..., 2]); return np.stack([f * np.sin(a), f * np.cos(a)], -1)
    return np.stack([q[..., 0], q[..., 1]], -1)
# ---------- tracos ----------
def ponta(n_px, t, L, ini=.55, comp=3.):
    e = np.minimum(t, L - t); return np.clip(ini + (1 - ini) * e / max(comp, 1e-6), 0, 1)
class Tinta:
    """acumula tracos (amostras com raio e alfa) e devolve cobertura por pixel."""
    def __init__(s): s.a = []
    def linha(s, xy, larg, alfa, cor=None, afina=3., k=1., ini=.55, vis=None, peca=-1):
        """xy em px da tela; larg em px da ficha; afina = comprimento da ponta em px da ficha."""
        xy = np.asarray(xy, float)
        if len(xy) < 2: return
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]; n = int(max(2, d[-1] / .35)); t = np.linspace(0, d[-1], n)
        X = np.interp(t, d, xy[:, 0]); Y = np.interp(t, d, xy[:, 1]); f = ponta(0, t / k, d[-1] / k, ini, afina); al = np.full(n, alfa, float) if np.isscalar(alfa) else np.interp(t, d, alfa)
        lg = np.full(n, larg, float) if np.isscalar(larg) else np.interp(t / max(d[-1], 1e-9), np.linspace(0, 1, len(larg)), larg)
        if vis is not None: v = np.interp(t, d, np.asarray(vis, float)); al = al * (v > .5)
        c = np.tile([-1., -1, -1] if cor is None else cor, (n, 1)); s.a.append(np.c_[X, Y, f * lg * k / 2, al, c, np.full(n, peca)])
    def cobre(s, T):
        cob = np.zeros((T.h, T.w), np.float32); cor = np.full((T.h, T.w, 3), -1., np.float32)
        if not s.a: return cob, cor
        A = np.concatenate(s.a); A = A[A[:, 3] > .01]
        if not len(A): return cob, cor
        R = A[:, 2].max() + 1; m = np.zeros((T.h, T.w), bool); xi = np.clip(A[:, 0].round().astype(int), 0, T.w - 1); yi = np.clip(A[:, 1].round().astype(int), 0, T.h - 1); m[yi, xi] = True; m = nd.distance_transform_edt(~m) <= R + 1.5; y, x = np.where(m)
        d, i = cKDTree(A[:, :2]).query(np.c_[x, y], k=min(6, len(A)), distance_upper_bound=R + 1); d = d.reshape(len(x), -1); i = i.reshape(len(x), -1); ok = i < len(A); i = np.where(ok, i, 0)
        c = np.where(ok, np.clip(A[i, 2] - d + .5, 0, 1) * np.clip(A[i, 2] * 2, 0, 1) * A[i, 3], 0); pc = A[i, 7]; c = np.where((pc < 0) | (pc == T.peca[y, x][:, None]), c, 0); j = c.argmax(1); q = np.arange(len(x)); cob[y, x] = c[q, j]; cor[y, x] = A[i[q, j], 4:7]; return cob, cor
